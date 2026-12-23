from pathlib import Path
import json, subprocess, uuid, threading, shutil
import sys
import time
import os
import yt_dlp
from standalone import attach
from fastapi import FastAPI, UploadFile, File, HTTPException
from fastapi.responses import HTMLResponse, FileResponse
import uvicorn
import math
from layouts import CATALOG, geometry, render_graph, text_positions
from captions import transcribe, large_v3, write as write_captions
from gemini_config import model_name
from gemini_api import request_json
ROOT=Path(__file__).resolve().parent

def load_env_file(path):
 """Load simple KEY=VALUE settings without exposing or printing their values."""
 if not path.exists():
  return
 for raw_line in path.read_text(encoding='utf-8').splitlines():
  line=raw_line.strip()
  if not line or line.startswith('#') or '=' not in line:
   continue
  key,value=line.split('=',1)
  key=key.strip()
  value=value.strip().strip('"').strip("'")
  if key and key not in os.environ:
   os.environ[key]=value

load_env_file(ROOT/'.env')

DATA=Path(os.environ.get('PRITHVI_DATA_DIR',ROOT/'data'));DATA.mkdir(parents=True,exist_ok=True)
app=FastAPI()
state={}
def probe(p):
 r=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)],capture_output=True,text=True,check=True)
 j=json.loads(r.stdout);v=next(x for x in j['streams'] if x['codec_type']=='video')
 return {'w':v['width'],'h':v['height'],'duration':float(j['format']['duration'])}
def upload_stream_info(p):
 r=subprocess.run(['ffprobe','-v','error','-show_streams','-show_format','-of','json',str(p)],capture_output=True,text=True,check=True)
 return json.loads(r.stdout)
def upload_needs_conversion(p):
 j=upload_stream_info(p)
 video=next(x for x in j['streams'] if x['codec_type']=='video')
 audio=[x for x in j['streams'] if x['codec_type']=='audio']
 formats=j.get('format',{}).get('format_name','').split(',')
 return (Path(p).suffix.lower()!='.mp4' or 'mp4' not in formats or
         video.get('codec_name')!='h264' or any(x.get('codec_name')!='aac' for x in audio))
def upload_can_copy_video(p):
 video=next(x for x in upload_stream_info(p)['streams'] if x['codec_type']=='video')
 try:level=int(video.get('level',0))
 except (TypeError,ValueError):level=0
 return video.get('codec_name')=='h264' and video.get('pix_fmt') in ('yuv420p','yuvj420p') and (not level or level<=52)
def convert_upload(job,source,target,duration,save):
 copy_video=upload_can_copy_video(source)
 stage='Converting audio (copying compatible H.264 video)' if copy_video else 'Converting video for browser playback'
 save(job,{'status':'running','stage':stage,'progress':.03,'message':stage})
 command=['ffmpeg','-y','-v','error','-progress','pipe:1','-stats_period','1','-nostats',
          '-i',str(source),'-map','0:v:0','-map','0:a?']
 if copy_video:
  command.extend(['-c:v','copy'])
 else:
  command.extend(['-vf','scale=trunc(iw/2)*2:trunc(ih/2)*2','-c:v','libx264','-preset','fast','-crf','22','-pix_fmt','yuv420p'])
 command.extend(['-c:a','aac','-b:a','160k','-movflags','+faststart',str(target)])
 process=subprocess.Popen(command,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,text=True,encoding='utf-8',errors='replace',bufsize=1)
 tail=[];last_update=0.0
 for raw in process.stdout:
  line=raw.strip()
  if line.startswith('out_time='):
   try:
    hours,minutes,seconds=line.partition('=')[2].split(':')
    elapsed=float(hours)*3600+float(minutes)*60+float(seconds)
   except (ValueError,TypeError):
    continue
   progress=min(.96,max(.03,.03+.92*elapsed/max(duration,1)))
   now=time.monotonic()
   if now-last_update>=2 or progress>=.96:
    save(job,{'status':'running','stage':stage,'progress':progress,'message':f'{stage} · {int(elapsed)} / {int(duration)} seconds'})
    last_update=now
  elif line and not line.startswith(('frame=','fps=','stream_')):
   tail.append(line)
   if len(tail)>20:tail.pop(0)
 code=process.wait()
 if code:
  raise RuntimeError('\n'.join(tail)[-700:] or 'FFmpeg could not convert this video.')
@app.get('/')
def home():return HTMLResponse((ROOT/'index.html').read_text(encoding='utf-8'))
attach(app,DATA,state,probe)
@app.get('/layouts')
def native_layouts(top:float=.32):
 try:return [{'id':key,'name':name,'description':description,**geometry(key,top),**text_positions(key,top)} for key,name,description in CATALOG]
 except ValueError as e:raise HTTPException(400,str(e))

@app.post('/upload')
async def upload(file:UploadFile=File(...)):
 id=uuid.uuid4().hex;p=DATA/(id+'.mp4')
 suffix=Path(file.filename or '').suffix.lower()
 if len(suffix)>12 or not suffix[1:].isalnum():suffix='.upload'
 source=DATA/(id+'.source'+suffix)
 temporary=DATA/(id+'.uploading.mp4')
 save=app.neon['save']
 save(id,{'id':id,'status':'running','stage':'Receiving uploaded file','progress':0,'message':'Receiving uploaded file'})
 try:
  with source.open('wb') as out:
   while b:=await file.read(4*1024*1024):out.write(b)
 except OSError as error:
  source.unlink(missing_ok=True)
  save(id,{'status':'error','error':'Could not save uploaded video: '+str(error)[-300:]})
  raise HTTPException(500,'Could not save the uploaded video.')
 def work():
  try:
   m=probe(source)
   if upload_needs_conversion(source):
    convert_upload(id,source,temporary,m['duration'],save)
    m=probe(temporary)
    temporary.replace(p)
   else:
    source.replace(p)
   save(id,{'id':id,'status':'done','stage':'File ready','progress':1,**m})
  except (subprocess.SubprocessError,StopIteration,KeyError,ValueError,OSError,RuntimeError) as error:
   p.unlink(missing_ok=True);temporary.unlink(missing_ok=True)
   save(id,{'id':id,'status':'error','stage':'Upload failed','error':str(error)[-700:] or 'Choose a playable video file, or try downloading it as MP4.'})
  finally:
   source.unlink(missing_ok=True)
 threading.Thread(target=work,daemon=True).start()
 return {'job':id}
@app.get('/media/{id}')
def media(id:str):
 if not id.isalnum():raise HTTPException(404)
 p=DATA/(id+'.mp4')
 if not p.exists():raise HTTPException(404)
 return FileResponse(p,media_type='video/mp4')
@app.get('/assets/{name}')
def assets(name:str):
 if name not in ('app.js','style.css'):raise HTTPException(404)
 return FileResponse(ROOT/name)
@app.get('/text/{id}/{kind}')
def text_file(id:str,kind:str):
 if not id.isalnum() or kind not in ('srt','ass'):raise HTTPException(404)
 p=DATA/(id+'.'+kind)
 if not p.exists():raise HTTPException(404)
 return FileResponse(p,filename='prithvi-'+id+'.'+kind)

@app.get('/publish/{id}/metadata')
def publish_metadata(id:str):
 if not id.isalnum():raise HTTPException(404)
 request_file=DATA/(id+'.json')
 if not request_file.exists():raise HTTPException(404,'Clip not found')
 clip=json.loads(request_file.read_text(encoding='utf-8'))
 settings=clip.get('settings',{})
 title=str(settings.get('title') or settings.get('hook') or '').strip()[:100]
 post_caption=str(settings.get('post_caption') or '').strip()
 transcript=' '.join(str(w.get('text','')) for w in settings.get('words',[]) if isinstance(w,dict)).strip()
 prompt_text=transcript[:3500] if transcript else post_caption
 if not prompt_text:
  raise HTTPException(400,'No transcript is available. Generate or edit subtitles before creating social metadata.')

 api_key=os.environ.get('GEMINI_API_KEY') or os.environ.get('GOOGLE_API_KEY')
 if not api_key:
  raise HTTPException(503,'Gemini API key is not configured on the server.')

 import urllib.request
 import urllib.error
 prompt=('You are a senior short-form social strategist creating a launch-ready package for a viral vertical clip.\n'
         'Use ONLY the facts in the transcript. Never invent names, events, numbers, opinions or claims.\n'
         'Write naturally in the same primary language as the conversation. Hinglish is allowed when that is how the speech sounds.\n'
         'Optimize for curiosity, first-two-seconds retention, emotional payoff and viewer completion. Do not use clickbait that the clip does not prove.\n'
         'Create these fields:\n'
         'title: 45-70 characters, one specific curiosity hook containing the strongest spoken moment or conflict.\n'
         'description: 2-3 short, native sentences summarizing the actual conversation and payoff. No generic marketing language.\n'
         'hook: 3-8 words that can be shown on screen at the opening of the clip.\n'
         'thumbnail_text: 2-5 high-impact words that summarize the exact emotional or surprising point.\n'
         'category: one short category that matches the content.\n'
         'call_to_action: one natural, relevant CTA based on the topic.\n'
         'first_comment: one concise comment or question that encourages genuine replies and discussion.\n'
         'tags: 10-15 lowercase discoverability hashtags, mixing broad topic tags and specific spoken-topic tags.\n'
         'best_posting_times: a JSON array of 3 short suggestions for the likely audience timezone, only as general advice.\n'
         'Return valid JSON only with exactly these keys: title, description, hook, thumbnail_text, category, call_to_action, first_comment, tags, best_posting_times.\n'
         'Transcript:\n"""\n'+prompt_text+'\n"""')
 model=model_name()
 endpoint=f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
 payload={'contents':[{'role':'user','parts':[{'text':prompt}]}],
          'generationConfig':{'temperature':.25,'topP':.9,'responseMimeType':'application/json'}}
 req=urllib.request.Request(endpoint,data=json.dumps(payload).encode('utf-8'),
  headers={'Content-Type':'application/json','x-goog-api-key':api_key},method='POST')
 try:
  data=request_json(req,timeout=60)
 except urllib.error.HTTPError as exc:
  if exc.code==401:
   raise HTTPException(502,'Gemini rejected the configured API key. Set GEMINI_API_KEY to a valid Google AI Studio API key, not an OAuth access token, then restart the app.')
  detail=exc.read().decode('utf-8','replace')[:500]
  raise HTTPException(502,'Gemini metadata request failed: '+detail)
 except urllib.error.URLError as exc:
  raise HTTPException(502,'Gemini metadata request failed: '+str(exc.reason)[:200])
 except json.JSONDecodeError:
  raise HTTPException(502,'Gemini returned a non-JSON response after retries. The service may be temporarily unavailable; try again shortly.')

 text=''
 candidates=data.get('candidates',[])
 if candidates:
  for part in candidates[0].get('content',{}).get('parts',[]):
   text+=str(part.get('text',''))
 try:
  result=json.loads(text)
 except (json.JSONDecodeError,TypeError):
  raise HTTPException(502,'Gemini returned metadata in an invalid JSON format.')
 ai_title=str(result.get('title') or '').strip()
 ai_description=str(result.get('description') or '').strip()
 ai_tags=result.get('tags',[])
 if not ai_title or not ai_description:
  raise HTTPException(502,'Gemini returned incomplete metadata.')
 ai_hook=str(result.get('hook') or '').strip()
 ai_thumbnail=str(result.get('thumbnail_text') or '').strip()
 ai_category=str(result.get('category') or '').strip()
 ai_cta=str(result.get('call_to_action') or '').strip()
 ai_first_comment=str(result.get('first_comment') or '').strip()
 ai_times=result.get('best_posting_times',[])
 clean_tags=[]
 for tag in ai_tags if isinstance(ai_tags,list) else []:
  value=''.join(ch for ch in str(tag).lower().strip().lstrip('#') if ch.isalnum() or ch==' ')
  value=value.replace(' ','')
  if value and len(value)<=40 and value not in clean_tags:
   clean_tags.append('#'+value)
 return {'id':id,'title':ai_title[:100],'description':ai_description[:2200],
         'tags':clean_tags[:15],'hook':ai_hook[:80],'thumbnail_text':ai_thumbnail[:40],
         'category':ai_category[:60],'call_to_action':ai_cta[:220],
         'first_comment':ai_first_comment[:220],
         'best_posting_times':[str(v)[:40] for v in ai_times[:3]] if isinstance(ai_times,list) else [],
         'caption':((ai_title+'. '+ai_description).strip())[:2200],
         'source_url':settings.get('source_url',''),'generated':True}

@app.get('/library')
def library():
 records=[]
 groups=app.reedit_groups()
 for f in DATA.glob('*.json'):
  if f.name.endswith(('.state.json','.request.json','.words.json')):continue
  try:
   j=json.loads(f.read_text());result=j.get('result',{})
   if result.get('status')=='done' and not j.get('superseded_by') and (DATA/(f.stem+'.mp4')).exists():
    records.append({'id':f.stem,'title':j.get('settings',{}).get('title') or 'Prithvi clip','created':f.stat().st_mtime,'meta':result.get('meta',{}),'settings':j.get('settings',{}),'srt':bool(result.get('srt')) and (DATA/(f.stem+'.srt')).exists(),**app.reedit_metadata(f.stem,j,groups)})
  except (ValueError,OSError):pass
 return sorted(records,key=lambda j:j['created'],reverse=True)

def source_range(b):
 id=str(b.get('id',''))
 if not id.isalnum() or not (DATA/(id+'.mp4')).exists():raise HTTPException(400,'Wait for source download, or upload a video.')
 src=DATA/(id+'.mp4');m=probe(src)
 try:start=float(b.get('start',0));end=float(b.get('end',min(30,m['duration'])))
 except (TypeError,ValueError):raise HTTPException(400,'Invalid time range.')
 if not all(map(math.isfinite,(start,end))) or not 0<=start<end<=m['duration']+.1:raise HTTPException(400,'Check start and end times.')
 if end-start>600:raise HTTPException(400,'Choose a clip shorter than 10 minutes.')
 return id,src,m,start,end

def social_options(b):
 handle=b.get('social_handle','')
 placement=b.get('social_placement','throughout')
 if not isinstance(handle,str) or len(handle.strip())>60:
  raise HTTPException(400,'Enter a social username up to 60 characters.')
 if placement not in ('throughout','end'):
  raise HTTPException(400,'Choose whether to show the username throughout the clip or at the end.')
 return handle.strip(),placement

@app.post('/transcribe')
def caption_job(b:dict):
 id,src,m,start,end=source_range(b);job=uuid.uuid4().hex
 state[job]={'status':'running','message':'Starting local captions'}
 language=b.get('language') or None
 if language not in (None,'hi','en','hinglish'):raise HTTPException(400,'Choose Auto, Hinglish, Hindi or English.')
 def work():
  try:
   result=transcribe(src,start,end,DATA,lambda msg:state[job].update(message=msg),language)
   state[job]={'status':'done',**result,'source_id':id,'start':start,'end':end}
  except Exception as e:state[job]={'status':'error','error':'Caption generation failed: '+str(e)[-500:]}
 threading.Thread(target=work,daemon=True).start();return {'job':job}

@app.post('/export')
def export(b:dict):
 id,src,m,start,end=source_range(b)
 social_handle,social_placement=social_options(b)
 layout=b.get('layout','stack')
 if layout not in {x[0] for x in CATALOG}:raise HTTPException(400,'Choose a valid layout.')
 style=b.get('caption_style','gta')
 if style not in ('gta','bold','clean','hormozi','mrbeast'):raise HTTPException(400,'Choose a valid caption style.')
 try:
  top=float(b.get('top',.32));position=int(b.get('caption_y',1450));position_x=int(b.get('caption_x',540))
  caption_auto=b.get('caption_auto',position==1450)
  if not math.isfinite(top) or not .2<=top<=.5 or not 400<=position<=1750 or not 80<=position_x<=1000 or not isinstance(caption_auto,bool):raise ValueError()
  rects=[]
  for key in ['cam','game']:
   r=b[key];values=[float(r[k]) for k in ('x','y','w','h')]
   if not all(map(math.isfinite,values)) or min(values)<0 or values[2]<.01 or values[3]<.01:raise ValueError()
   x=max(0,min(m['w']-2,int(values[0]*m['w'])));y=max(0,min(m['h']-2,int(values[1]*m['h'])))
   w=max(2,min(m['w']-x,int(values[2]*m['w'])));h=max(2,min(m['h']-y,int(values[3]*m['h'])))
   rects.append((x,y,w,h))
 except (KeyError,ValueError,TypeError,OverflowError):raise HTTPException(400,'Check crop regions, face height and caption position.')
 graph=render_graph(layout,rects,top)
 job=uuid.uuid4().hex;out=DATA/(job+'.mp4');state[job]={'status':'running','message':'Preparing export'}
 def work():
  try:
   words=[]
   if b.get('captions',False):
    if isinstance(b.get('words'),list):
     for word in b['words'][:2000]:
      a=float(word['start']);z=float(word['end']);text=str(word['text'])[:100]
      if math.isfinite(a) and math.isfinite(z) and 0<=a<z<=end-start+.1:words.append({'start':a,'end':z,'text':text})
    else:words=transcribe(src,start,end,DATA,lambda msg:state[job].update(message=msg),b.get('language') or None)['words']
   hook_text=str(b.get('hook','')).strip()
   if b.get('hook_auto') is True or not hook_text:
    from viral_text import spoken_hook
    hook_text=spoken_hook(words,hook_text)
   placement=text_positions(layout,top,position,caption_auto);hook_y=placement['hook_y'];caption_pos=placement['caption_y']
   ass,srt=write_captions(words,style,DATA,job,hook_text,caption_pos,hook_y,
                          str(b.get('part_label','')),end-start,social_handle,social_placement,caption_x=position_x)
   fc=graph+f';[base]ass={ass}[v]'
   state[job].update(message='Rendering vertical clip with '+style+' captions' if words else 'Rendering vertical clip')
   base=['ffmpeg','-y','-v','error','-ss',str(start),'-t',str(end-start),'-i',str(src),'-filter_complex',fc,'-map','[v]','-map','0:a?','-c:a','aac','-b:a','160k','-movflags','+faststart']
   for encoder in [['-c:v','h264_nvenc','-preset','p5','-cq','20'],['-c:v','libx264','-crf','20','-preset','fast']]:
    r=subprocess.run(base+encoder+['-pix_fmt','yuv420p',str(out)],capture_output=True,text=True,cwd=str(DATA))
    if r.returncode==0:break
   if r.returncode:raise RuntimeError(r.stderr[-900:])
   finished={'status':'done','file':job,'meta':probe(out),'encoder':encoder[1],'caption_words':len(words),'srt':f'/text/{job}/srt' if words else None}
   (DATA/(job+'.json')).write_text(json.dumps({'source':id,'settings':{**b,'social_handle':social_handle,'social_placement':social_placement,'words':words,'caption_x':position_x,'caption_y':caption_pos,'caption_auto':caption_auto},'result':finished},indent=2),encoding='utf-8')
   state[job]=finished
  except Exception as e:state[job]={'status':'error','error':str(e)}
 threading.Thread(target=work,daemon=True).start();return {'job':job}
PAD=4.0         # seconds fetched before a section: yt-dlp cuts on a keyframe, export trims exactly
FAST_OVER=600   # seconds: longer videos go audio-first, short ones are downloaded whole
def _yt(opts):
 return yt_dlp.YoutubeDL({'noplaylist':True,'quiet':True,'no_warnings':True,'socket_timeout':20,'retries':3,'fragment_retries':3,'concurrent_fragment_downloads':6,**opts})
def _dur(p):
 r=subprocess.run(['ffprobe','-v','error','-show_entries','format=duration','-of','csv=p=0',str(p)],capture_output=True,text=True,check=True);return float(r.stdout.strip())

def _pcm(path,start=None,length=None):
 import numpy as np
 cmd=['ffmpeg','-v','error']+(['-ss',f'{max(0,start):.2f}'] if start is not None else [])+(['-t',f'{length:.2f}'] if length else [])+['-i',str(path),'-vn','-ac','1','-ar','8000','-f','s16le','pipe:1']
 return np.frombuffer(subprocess.run(cmd,capture_output=True).stdout,dtype=np.int16).astype('float32')
def section_start(audio_file,section_file,expected):
 """Where the downloaded section really begins in the source (it is cut on a keyframe), found by matching its sound to the audio track."""
 import numpy as np
 needle=_pcm(section_file,0,25)
 if len(needle)<8000*5 or float(np.abs(needle).mean())<20:return expected
 a0=max(0,expected-20);hay=_pcm(audio_file,a0,20+20+len(needle)/8000+2)
 if len(hay)<len(needle):return expected
 size=1<<(len(hay)+len(needle)).bit_length()
 corr=np.fft.irfft(np.fft.rfft(hay,size)*np.conj(np.fft.rfft(needle,size)),size)[:len(hay)-len(needle)+1]
 return a0+int(np.argmax(corr))/8000

def axes(f):
 """Four readable 0-100 axes from the scoring features (None = not measured for this clip)."""
 def mean(keys):
  v=[f[k] for k in keys if f.get(k) is not None]
  return round(100*sum(v)/len(v)) if v else None
 return {'energy':mean(('loud','shout')),'action':mean(('motion','flash','strobe')),'words':mean(('words',)),'ai':mean(('llm',)),'chat':mean(('chat',))}

@app.post('/make')
def make(b:dict):
 """One click. Short video: download, smart highlights, export. Long video (PeakCut-style): download AUDIO only, pick moments from
 audio + transcript, then fetch just those video sections. Clips stream into state[job]['clips']."""
 social_handle,social_placement=social_options(b)
 url,src0=app.neon['new_source'](b);save=app.neon['save']
 try:
  count=max(1,int(b.get('count',4)));max_len=float(b.get('max_len',b.get('length',60)));min_len=float(b.get('min_len',30))
  caption_x=int(b.get('caption_x',540));caption_y=int(b.get('caption_y',1450));caption_auto=b.get('caption_auto',caption_y==1450)
 except (TypeError,ValueError):raise HTTPException(400,'Choose a valid clip count and length range.')
 if not math.isfinite(min_len) or not math.isfinite(max_len) or min_len<=0 or max_len<min_len:
  raise HTTPException(400,'Set positive clip lengths with the minimum no greater than the maximum.')
 if not 80<=caption_x<=1000 or not 400<=caption_y<=1750 or not isinstance(caption_auto,bool):
  raise HTTPException(400,'Choose a caption position inside the video frame.')
 manual_hook=str(b.get('hook','')).strip()
 if len(manual_hook)>65:raise HTTPException(400,'Keep the opening hook to 65 characters or fewer.')
 mode='deep' if b.get('mode')=='deep' else 'fast'
 acc=b.get('accurate','accurate');acc='fast' if acc in (False,'fast') else 'best' if acc=='best' else 'accurate'
 layout=b.get('layout','blur');style=b.get('caption_style','gta');language=b.get('language') or None
 from translit import to_hinglish
 top_h=b.get('top');cam=b.get('cam') or {'x':0,'y':0,'w':.25,'h':.3};game=b.get('game') or {'x':.25,'y':0,'w':.75,'h':1}
 job=uuid.uuid4().hex;save(job,{'id':job,'status':'running','stage':'Starting','progress':0,'clips':[],'source':{'url':url}})
 def work():
  began=time.monotonic()
  try:
   from smart import find
   fast=False;title='';yt_words=None;video_lang=''
   if url:
    save(job,{'stage':'Reading video info','progress':.01})
    with _yt({'skip_download':True}) as y:info=y.extract_info(url,download=False)
    if info.get('is_live') or info.get('live_status') in ('is_live','is_upcoming'):
     raise RuntimeError('This stream is live right now. Use the Live clipping panel to clip it while it is on, or wait until it ends and use Make clips on the finished video.')
    video_lang=str(info.get('language') or '')
    fast=float(info.get('duration') or 0)>FAST_OVER and not info.get('is_live') and mode=='fast';title=info.get('title') or ''
    try:
     from captions_yt import from_info
     yt_words=from_info(info);save(job,{'transcript_source':'YouTube captions' if yt_words else 'speech model'})
    except Exception:yt_words=None
   save(job,{'fast_path':fast,'title':title})
   import learn, action
   from concurrent.futures import ThreadPoolExecutor as _TP
   W=learn.load_weights(DATA)
   def lowres_section(u,c):
    """A tiny 144p copy of just this candidate, only for looking at the action (motion, flashes, light strobes)."""
    from yt_dlp.utils import download_range_func
    name='lr_'+uuid.uuid4().hex
    with _yt({'format':'worst[ext=mp4]/bv*[height<=240][ext=mp4]/worst','outtmpl':str(DATA/(name+'.%(ext)s')),'merge_output_format':'mp4',
              'download_ranges':download_range_func(None,[(max(0,c['start']),c['end'])])}) as y:y.download([u])
    f=next(x for x in DATA.glob(name+'.*') if x.suffix not in ('.part','.ytdl'))
    return f,0.0
   def choose(pool_clips,locate):
    """Look at the action in the best candidates, re-rank with the learned weights, keep `count`."""
    K=min(len(pool_clips),count*2)
    top=pool_clips[:K];save(job,{'stage':'Checking action in the best moments','progress':.5})
    def one(c):
     tmp=None
     try:
      f,off=locate(c)
      tmp=f if str(f).startswith(str(DATA)) and Path(f).name.startswith('lr_') else None
      c['_act']=action.analyze(f,off,c['end']-c['start'])
     except Exception as e:c['_act']=None;c['reason']=c.get('reason','')+' (no action check)'
     finally:
      if tmp:Path(tmp).unlink(missing_ok=True)
    with _TP(max_workers=4) as ex:list(ex.map(one,top))
    for key in ('motion','flash','strobe','cuts'):
     vals=[c['_act'][key] for c in top if c.get('_act')]
     if not vals:continue
     lo,hi=min(vals),max(vals)
     for c in top:
      if c.get('_act'):
       v=c['_act'][key];c['features'][key]=round(.5*v+.5*((v-lo)/(hi-lo) if hi>lo else v),3)
    for c in top:
     c['rank']=learn.score(c['features'],W);c['score']=round(c['rank']*100)
     cues=[n for n,k,t in (('shouting','shout',.6),('loud jump','loud',.6),('exclamations','words',.5),('fast motion','motion',.7),('explosion/flash','flash',.5),('police-light flicker','strobe',.5)) if (c['features'].get(k) or 0)>=t]
     c['reason']=(('Cues: '+', '.join(cues)) if cues else 'Steady energy')+(f" · AI {c['llm']:g}/10" if c.get('llm') else '')
     c.pop('_act',None)
    top.sort(key=lambda c:-c['rank'])
    return top[:count]
   sections=None
   if fast:
    def hook(d):
     t=d.get('total_bytes') or d.get('total_bytes_estimate')
     if t and d.get('status')=='downloading':save(job,{'stage':f"Downloading audio {d['downloaded_bytes']/1048576:.0f}/{t/1048576:.0f} MB",'progress':.02+.1*d['downloaded_bytes']/t})
    with _yt({'format':'ba[ext=m4a]/ba/worst','outtmpl':str(DATA/(job+'.audio.%(ext)s')),'progress_hooks':[hook]}) as y:y.download([url])
    p=next(f for f in DATA.glob(job+'.audio.*') if f.suffix not in ('.part','.ytdl'));duration=_dur(p);sid=job
    save(job,{'meta':{'duration':duration},'stage':'Finding moments in audio','progress':.12})
    found,engine=find(p,duration,count,max_len,lambda f,m:save(job,{'stage':m,'progress':.12+.4*f}),language,DATA,min_len,False,yt_words,False,W,False)
    found=choose(found,lambda c:lowres_section(url,c))
    found.sort(key=lambda c:c['start'])
    save(job,{'engine':engine+' (audio-first)','stage':'Fetching only the chosen sections','progress':.58,'candidates':len(found)})
    from concurrent.futures import ThreadPoolExecutor
    from yt_dlp.utils import download_range_func
    def section(i,c):
     name=uuid.uuid4().hex
     with _yt({'format':'bv*[height<=720][vcodec^=avc1]+ba[ext=m4a]/bv*[height<=720]+ba/b[height<=720]/b','merge_output_format':'mp4','outtmpl':str(DATA/(name+'.%(ext)s')),
               'download_ranges':download_range_func(None,[(max(0,c['start']-PAD),c['end']+1)])}) as y:y.download([url])
     return name
    pool=ThreadPoolExecutor(max_workers=3);sections=[pool.submit(section,i,c) for i,c in enumerate(found)]
   else:
    if url:
     save(job,{'stage':'Downloading source','progress':.02});sid,p=app.neon['download'](url,job)
    else:sid,p=src0.stem,src0
    meta=probe(p);duration=meta['duration'];save(job,{'source_id':sid,'meta':meta,'stage':'Finding moments','progress':.1})
    found,engine=find(p,duration,count,max_len,lambda f,m:save(job,{'stage':m,'progress':.1+.5*f}),language,DATA,min_len,True,yt_words,mode=='deep',W,False)
    found=choose(found,lambda c:(p,c['start']))
    found.sort(key=lambda c:c['start'])
    save(job,{'engine':engine,'stage':'Rendering clips','progress':.6,'candidates':len(found)})
   done=[]
   for i,c in enumerate(found):
    if sections:
     sid2=sections[i].result();real=section_start(p,DATA/(sid2+'.mp4'),max(0,c['start']-PAD));start=max(0,c['start']-real);end=min(_dur(DATA/(sid2+'.mp4')),start+c['end']-c['start']);words=c.get('words')
    else:sid2=sid;start=c['start'];end=c['end'];words=c.get('words')
    lang=language or ('hinglish' if (video_lang.startswith('hi') or c.get('language')=='hi') else None)
    hook_text=manual_hook or c.get('hook','')
    if lang=='hinglish':hook_text=' '.join(to_hinglish(w) for w in hook_text.split())
    body={'id':sid2,'start':start,'end':end,'layout':layout,'top':(top_h if isinstance(top_h,(int,float)) and .2<=top_h<=.5 else .32),'caption_x':caption_x,'caption_y':caption_y,'caption_auto':caption_auto,'captions':True,'caption_style':style,'language':language,'part_label':f'Part {i+1}','social_handle':social_handle,'social_placement':social_placement,'hook':hook_text,'hook_auto':not bool(manual_hook),
          'title':c.get('title',''),'post_caption':c.get('title',''),'batch_id':job,'source_url':url,'cam':cam,'game':game,'features':c.get('features'),'weights_used':W}
    if acc!='fast' or lang in ('hinglish','hi') or not c.get('words'):
     save(job,{'stage':f'Accurate captions {i+1}/{len(found)}'})
     body['words']=transcribe(DATA/(sid2+'.mp4'),start,end,DATA,lambda m:None,lang,(large_v3() if acc=='best' else None))['words']
    else:body['words']=c['words']
    ej=export(body)['job']
    while state.get(ej,{}).get('status')=='running':time.sleep(.7)
    r=state[ej]
    done.append({'viral':min(99,c['score']),'axes':axes(c.get('features') or {}),'file':ej,'start':c['start'],'end':c['end'],'title':c.get('title') or 'Clip %d'%(i+1),'hook':c.get('hook',''),'score':c['score'],'reason':c.get('reason',''),
                 'error':r.get('error'),'srt':r.get('srt')})
    save(job,{'clips':list(done),'stage':f'Rendered {i+1}/{len(found)}','progress':.6+.4*(i+1)/len(found)})
   save(job,{'status':'done','stage':'Clips ready','progress':1,'elapsed_seconds':round(time.monotonic()-began,1)})
  except Exception as e:save(job,{'status':'error','error':str(e)[-600:]})
 threading.Thread(target=work,daemon=True).start();return {'job':job}
LIVE={}

def live_render(sess,start,dur,why,chat_feature):
 """Cut the backdated window out of the growing recording, caption it, write a hook, export with the user's layout."""
 import learn,excite
 from translit import to_hinglish
 o=sess.opts;name=uuid.uuid4().hex;out=DATA/(name+'.mp4');T={};_t=time.time()
 def lap(k):
  nonlocal _t;T[k]=round(time.time()-_t,1);_t=time.time()
 for enc in (['-c:v','h264_nvenc','-preset','p4','-cq','21'],['-c:v','libx264','-preset','veryfast','-crf','21']):
  r=subprocess.run(['ffmpeg','-y','-v','error','-ss',f'{start:.2f}','-i',str(sess.rec),'-t',f'{dur:.2f}',*enc,'-c:a','aac','-b:a','160k',str(out)],capture_output=True,text=True)
  if r.returncode==0 and out.exists() and out.stat().st_size>10000:break
 else:raise RuntimeError('Could not cut the clip from the recording: '+r.stderr[-150:])
 real=_dur(out);lap('cut')
 lang=o.get('language') or None
 res=transcribe(out,0,real,DATA,lambda m:None,('hinglish' if lang=='hinglish' else lang),'base')
 words=res['words']
 if res.get('language')=='hi' and lang in (None,'hinglish'):
  words=[dict(w,text=to_hinglish(w['text'])) for w in words]
 text=' '.join(w['text'] for w in words);lap('captions')
 title,hook,llm='Live clip','',None
 try:
  import smart
  m=smart._model()
  if m and len(text.split())>=4:
   sc,t,h=smart._ask(m,text);title,hook,llm=t or title,h,sc/10
 except Exception:pass
 loud=None
 try:
  import numpy as np
  from highlights import _audio
  rms,hf=_audio(out)
  if len(rms)>4:
   base=float(np.median(rms))+1e-4;loud=float(min(1.0,max(0.0,(float(np.percentile(rms,95))/base-1.0)/3.0)))
 except Exception:pass
 feats={'chat':chat_feature,'words':excite.window_score(words,real),'llm':llm,'loud':loud}
 W=learn.load_weights(DATA);viral=min(99,round(100*learn.score(feats,W)))
 body={'id':name,'start':0,'end':real,'layout':o.get('layout','blur'),'captions':True,'caption_style':o.get('caption_style','gta'),'language':None,'hook':hook,'hook_auto':True,
      'social_handle':o.get('social_handle',''),'social_placement':o.get('social_placement','throughout'),
       'title':title,'post_caption':title,'cam':o['cam'],'game':o['game'],'top':o.get('top',.32),'words':words,'features':feats,'weights_used':W}
 lap('score')
 ej=export(body)['job']
 while state.get(ej,{}).get('status')=='running':time.sleep(.3)
 r=state[ej]
 if r.get('error'):raise RuntimeError(r['error'])
 lap('render')
 return {'secs':T,'file':ej,'title':title,'hook':hook,'why':why,'viral':viral,'axes':axes(feats),'at':int(sess.now()),'reason':why,'start':round(start),'end':round(start+real)}

@app.post('/live/start')
def live_start(b:dict):
 import live_session
 social_handle,social_placement=social_options(b)
 try:target=live_session.parse_target(str(b.get('url','')))
 except ValueError as e:raise HTTPException(400,str(e))
 before=max(10,min(60,float(b.get('before',24))));after=max(5,min(40,float(b.get('after',14))))
 for s_ in LIVE.values():
  if s_.state['status'] in ('starting','recording'):raise HTTPException(400,'A live session is already running. Stop it first.')
 sess=live_session.LiveSession(target,DATA,live_render,before,after)
 sess.opts={'layout':b.get('layout','blur'),'caption_style':b.get('caption_style','gta'),'language':b.get('language') or None,
            'social_handle':social_handle,'social_placement':social_placement,
            'cam':b.get('cam') or {'x':0,'y':0,'w':.25,'h':.3},'game':b.get('game') or {'x':.25,'y':0,'w':.75,'h':1},'top':b.get('top') if isinstance(b.get('top'),(int,float)) else .32}
 LIVE[sess.id]=sess;sess.start();return {'live':sess.id}

@app.get('/live-active')
def live_active():
 """The running live session, if any, so the page can re-attach to it after a reload."""
 for s_ in LIVE.values():
  if s_.state['status'] in ('starting','recording'):return {'live':s_.id}
 return {'live':None}

@app.get('/live/{lid}')
def live_state(lid:str):
 if lid not in LIVE:raise HTTPException(404,'Live session not found (the app was restarted).')
 return LIVE[lid].state

@app.post('/live/{lid}/clip-now')
def live_clip_now(lid:str):
 if lid not in LIVE:raise HTTPException(404,'Live session not found.')
 try:LIVE[lid].clip_now(30)
 except RuntimeError as e:raise HTTPException(400,str(e))
 return {'ok':True}

@app.post('/live/{lid}/stop')
def live_stop(lid:str):
 if lid not in LIVE:raise HTTPException(404,'Live session not found.')
 LIVE[lid].stop();return {'ok':True}

@app.get('/donate')
def donate():
 """Optional donate links (donate.json or prithvi_Clipping_DONATE_RAZORPAY / prithvi_Clipping_DONATE_PAYPAL). Only https links are served; nothing is unlocked by donating."""
 cfg={}
 try:cfg=json.loads((ROOT/'donate.json').read_text(encoding='utf-8'))
 except (OSError,ValueError):pass
 out={}
 for k in ('razorpay','paypal'):
  v=str(os.environ.get('prithvi_Clipping_DONATE_'+k.upper()) or cfg.get(k) or '').strip()
  if v.startswith('https://') and len(v)<300 and ' ' not in v:out[k]=v
 return out

@app.post('/feedback')
def feedback(b:dict):
 """A star rating (1-5) for a finished clip. Stored locally; the scoring weights are refitted from the ratings (learn.py)."""
 import learn
 file=str(b.get('file',''))
 try:rating=int(b.get('rating',0))
 except (TypeError,ValueError):rating=0
 if not file.isalnum() or not 1<=rating<=5:raise HTTPException(400,'Choose 1 to 5 stars for a finished clip.')
 f=DATA/(file+'.json')
 if not f.exists():raise HTTPException(404,'Clip not found.')
 m=json.loads(f.read_text(encoding='utf-8')).get('settings',{})
 if not m.get('features'):raise HTTPException(400,'This clip has no scoring data (made before ratings existed).')
 return learn.record(DATA,file,rating,m['features'],{'layout':m.get('layout'),'style':m.get('caption_style')})

@app.get('/feedback/summary')
def feedback_summary():
 import learn
 return learn.refit(DATA)

@app.get('/make/{job}')
def make_status(job:str):
 if job not in state:raise HTTPException(404,'Job unavailable after restart. Please retry.')
 return state[job]
@app.get('/status/{id}')
def status(id:str):return state.get(id,{'status':'error','error':'Server restarted. Paste the link again to retry.'})
from reedit import attach as attach_reedit
attach_reedit(app,DATA,state,probe,export,app.neon['save'])

if __name__=='__main__':uvicorn.run(app,host=os.environ.get('HOST','127.0.0.1'),port=int(os.environ.get('PORT',os.environ.get('prithvi_Clipping_PORT','8770'))))
