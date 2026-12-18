"""Smart highlight refinement: shortlist by motion/audio, read each candidate's
transcript locally, let local Ollama score and title it. Falls back to the
activity score when Ollama is unavailable."""
import json, math, urllib.request
from highlights import rank
import excite, learn
import numpy as np
from captions import transcribe
from gemini_config import model_name
from viral_text import spoken_hook

SCOUT_MODEL='base'     # deep mode overrides with a stronger model
_=0   # fast reading of candidates; final captions use a better model
OLLAMA='http://127.0.0.1:11434'
PROMPT=('You pick viral short-form clips (Reels/Shorts) from gaming streams, podcasts and vlogs. First decide the content type '
        '(entertainment, gaming reaction, knowledge, opinion, story). Then score the candidate clip.\n'
        'HIGH score: strong emotion (laughter, shock, rage, hype), a surprise or punchline, a quotable line, a clear beginning-to-payoff, '
        'real reactions, a hot take, a funny fail.\n'
        'LOW score: intros/outros, "like and subscribe", sponsor reads, reading chat messages, small talk, silence, half-finished thoughts.\n'
        'Use ONLY words from the transcript; never invent facts.\n'
        'Transcript of a candidate clip:\n"""{t}"""\n'
        'The hook must be an exact, contiguous quote from the transcript; do not paraphrase or add words.\n'
        'Reply ONLY with JSON: {{"score":1-10,"title":"max 7 words, punchy, English, no quotes","hook":"max 6 exact spoken words, shown on screen in the first 3 seconds"}}')

def _model():
    try:
        tags=json.load(urllib.request.urlopen(OLLAMA+'/api/tags',timeout=3))['models']
        names=[m['name'] for m in tags]
        for pref in ('llama3.2','qwen','gemma','llama'):
            for n in names:
                if pref in n:return n
        return names[0] if names else None
    except Exception:return None

def _ask(model,text):
    body=json.dumps({'model':model,'prompt':PROMPT.format(t=text[:1500]),'stream':False,'format':'json','options':{'temperature':.3}}).encode()
    req=urllib.request.Request(OLLAMA+'/api/generate',body,{'Content-Type':'application/json'})
    out=json.loads(json.load(urllib.request.urlopen(req,timeout=90))['response'])
    return max(1,min(10,float(out.get('score',5)))),str(out.get('title',''))[:70],str(out.get('hook',''))[:50]

def _gemini_rank(clips, words=None, deep=False):
    """Score all shortlisted moments together so Gemini compares the full field instead of ranking one clip at a time."""
    key=__import__('os').environ.get('GEMINI_API_KEY') or __import__('os').environ.get('GOOGLE_API_KEY')
    if not key:
        return None
    candidates=[]
    for i,c in enumerate(clips):
        text=str(c.get('transcript','')).strip()
        if len(text.split())<4:
            continue
        context=text
        if deep and words:
            from captions_yt import window
            before=' '.join(w['text'] for w in window(words,max(0,c['start']-15),c['start']))
            after=' '.join(w['text'] for w in window(words,c['end'],c['end']+15))
            context=('[before] '+before+' [clip] '+text+' [after] '+after).strip()
        candidates.append({'index':i,'start':round(c['start'],2),'duration':round(c['end']-c['start'],2),
                           'transcript':context[:2400],'audio_score':round(c['score'],1)})
    if not candidates:
        return None
    prompt=('You are evaluating short-form video clips for Reels, Shorts and TikTok.\n'
            'Compare every candidate below. Do not add facts or invent context.\n'
            'Choose the moments with a clear beginning, emotion, surprise, strong opinion, punchline, payoff, quotable line or useful insight.\n'
            'Reject introductions, sponsor reads, filler, silence, unfinished thoughts and repeated moments.\n'
            'Prefer a complete standalone moment that starts naturally and ends on a clear payoff.\n'
            'For each candidate return index, score from 1-10, title of max 7 words in the same primary language, '
            'and hook of max 6 consecutive words quoted exactly from the clip speech. Do not paraphrase or add words.\n'
            'Return JSON with a "clips" array only.\n'
            'Candidates:\n'+json.dumps(candidates,ensure_ascii=False))
    model=model_name()
    endpoint=f'https://generativelanguage.googleapis.com/v1beta/models/{model}:generateContent'
    payload={'contents':[{'role':'user','parts':[{'text':prompt}]}],
             'generationConfig':{'temperature':.20,'topP':.9,'responseMimeType':'application/json'}}
    req=urllib.request.Request(endpoint,
                               data=json.dumps(payload).encode('utf-8'),
                               headers={'Content-Type':'application/json','x-goog-api-key':key},
                               method='POST')
    try:
        with urllib.request.urlopen(req,timeout=90) as response:
            data=json.loads(response.read().decode('utf-8'))
        text=''
        for part in data.get('candidates',[{}])[0].get('content',{}).get('parts',[]):
            text+=str(part.get('text',''))
        result=json.loads(text)
        items=result.get('clips',[]) if isinstance(result,dict) else result
        scored={}
        for item in items if isinstance(items,list) else []:
            try:
                i=int(item['index'])
                score=max(1,min(10,float(item.get('score',5))))
                scored[i]=(score,str(item.get('title','')).strip()[:70],str(item.get('hook','')).strip()[:50])
            except (KeyError,TypeError,ValueError):
                continue
        return scored
    except Exception:
        return None

def snap(c,words,min_len,max_len):
    """Start where speech starts, end on a sentence end inside [min_len, max_len]. Word times are shifted with the start."""
    if not words:return
    lead=words[0]['start']
    if lead>2.5:
        shifted=c['start']+lead-.4
        if c['end']-shifted>=min_len:
            c['start']=round(shifted,2)
            for w in words:w['start']=round(w['start']-lead+.4,3);w['end']=round(w['end']-lead+.4,3)
    limit=min(c['end']-c['start'],max_len)
    if limit<min_len:return
    ends=[w['end'] for w in words if w['end']<=min(limit,max_len)]
    good=[w['end'] for w in words if w['end']<=min(limit,max_len) and w['text'].rstrip()[-1:] in '.?!…।' and w['end']>=min_len]
    pick=good[-1] if good else (ends[-1] if ends and ends[-1]>=min_len else None)
    target=pick+.3 if pick else limit
    c['end']=round(c['start']+min(limit,max_len,max(min_len,target)),2)

def find(src,duration,count,length,report,language=None,data=None,min_len=None,motion=True,words=None,deep=False,weights=None,select=True):
    """Return up to `count` clips, best first, without leaving the requested length range."""
    max_len=float(length)
    min_len=float(min_len if min_len is not None else max_len*.5)
    if not math.isfinite(max_len) or not math.isfinite(min_len) or min_len<=0 or max_len<min_len:
        raise ValueError('Clip lengths must be finite and positive; minimum cannot exceed maximum.')
    if duration<min_len:
        raise ValueError('Source is shorter than the minimum clip length.')
    pool=(count*4+2) if deep else (count*2+1 if count<6 else count+4)
    if not words:pool=count+2 if not deep else min(pool,count*2+2)      # no free transcript: every candidate costs a speech-model pass, so read fewer
    clips=[];extra=excite.seconds_signal(words,duration) if words else None
    weights=weights or dict(learn.DEFAULT)
    length=min(max_len,duration)
    while True:
        clips=rank(src,duration,pool,length,lambda s:report(.0+.3*s/max(duration,1),f'Scanning movement + audio: {int(s)}/{int(duration)}s'),motion,extra)
        if len(clips)>=min(pool,count) or duration<length*count*.6 and length<=15:break
        shorter=max(min_len,length*.7)
        if shorter>=length:break
        length=shorter
    model=_model();engine='motion-audio'
    for i,c in enumerate(clips):
        report(.3+.65*i/len(clips),f'Reading moment {i+1}/{len(clips)}')
        try:
            if words:      # YouTube transcript already in hand: no speech model needed
                from captions_yt import window
                r={'words':window(words,c['start'],c['end']),'language':'yt'}
            else:r=transcribe(src,c['start'],c['end'],data,lambda m:None,language,'small' if deep else SCOUT_MODEL)
            text=' '.join(w['text'] for w in r['words'])
            c['transcript']=text;c['language']=r.get('language');c['words']=r['words'];snap(c,c['words'],min_len,max_len)
            c.setdefault('features',{})['words']=excite.window_score(c['words'],c['end']-c['start'])
            if len(text.split())<4:c['reason']='Mostly gameplay audio';c['llm']=2;c['features']['llm']=.2;continue
        except Exception as e:
            c['reason']+=f' (skipped reading: {str(e)[:60]})'
    gemini_scores=_gemini_rank(clips,words,deep)
    if gemini_scores is not None:
        engine='motion-audio+gemini'
        for i,c in enumerate(clips):
            if i not in gemini_scores:
                continue
            s,t,h=gemini_scores[i]
            c.update(llm=s,title=t or c['title'],hook=h,reason=f'Gemini {s:g}/10 · whole-field ranking')
            c['features']['llm']=s/10
    elif model:
        engine='motion-audio+'+model
        for i,c in enumerate(clips):
            text=str(c.get('transcript','')).strip()
            if len(text.split())<4:
                continue
            try:
                ctx=text
                if deep and words:
                    from captions_yt import window
                    ctx='[before] '+' '.join(w['text'] for w in window(words,max(0,c['start']-15),c['start']))+' [CLIP] '+text+' [after] '+' '.join(w['text'] for w in window(words,c['end'],c['end']+15))
                s,t,h=_ask(model,ctx)
                c.update(llm=s,title=t or c['title'],hook=h,reason=f'AI {s:g}/10 · {model}')
                c['features']['llm']=s/10
            except Exception:
                pass
    for c in clips:
        c['hook'] = spoken_hook(c.get('words', []), c.get('hook', ''))
        c.setdefault('features',{}).setdefault('words',None)
        c['rank']=learn.score(c['features'],weights)
        c['score']=round(c['rank']*100)
    clips=[c for c in clips if min_len<=c['end']-c['start']<=max_len]
    if not clips:
        raise ValueError(f'No clips fit the requested {min_len:g}-{max_len:g} second range.')
    clips=sorted(clips,key=lambda c:-c['rank'])
    if select:clips=clips[:count]
    return clips,engine
