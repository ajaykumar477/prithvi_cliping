import asyncio
from io import BytesIO, StringIO
import json
from pathlib import Path
import tempfile
import threading
import unittest
from types import SimpleNamespace
from unittest.mock import patch
from starlette.datastructures import UploadFile

from app import app as studio, upload_needs_conversion
from app import upload_can_copy_video

class VideoUploads(unittest.TestCase):
    def setUp(self):
        self.temp=tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.data=Path(self.temp.name)
        self.upload=next(route.endpoint for route in studio.routes if route.path=='/upload')

    def test_non_mp4_containers_and_codecs_need_conversion(self):
        webm_info={'format':{'format_name':'matroska,webm'},'streams':[{'codec_type':'video','codec_name':'vp9'}]}
        mp4_info={'format':{'format_name':'mov,mp4,m4a'},'streams':[
            {'codec_type':'video','codec_name':'h264'},{'codec_type':'audio','codec_name':'aac'}]}
        with patch('app.subprocess.run',return_value=SimpleNamespace(stdout=json.dumps(webm_info))):
            self.assertTrue(upload_needs_conversion(Path('clip.webm')))
        with patch('app.subprocess.run',return_value=SimpleNamespace(stdout=json.dumps(mp4_info))):
            self.assertFalse(upload_needs_conversion(Path('clip.mp4')))

    def test_uploaded_webm_is_converted_to_a_browser_playable_mp4(self):
        metadata={'w':1280,'h':720,'duration':12}
        updates=[]
        finished=threading.Event()

        def save(job,fields):
            updates.append(dict(fields))
            if fields.get('status') in ('done','error'):
                finished.set()

        def run(command, **kwargs):
            Path(command[-1]).write_bytes(b'converted mp4')
            return SimpleNamespace(
                stdout=StringIO('out_time=00:00:06.000\nout_time=00:00:12.000\nprogress=end\n'),
                wait=lambda:0,
            )

        with patch('app.DATA',self.data), patch('app.probe',return_value=metadata), \
             patch('app.upload_needs_conversion',return_value=True), \
             patch('app.upload_can_copy_video',return_value=True), \
             patch('app.subprocess.Popen',side_effect=run) as ffmpeg, \
             patch.dict(studio.neon,{'save':save}):
            result=asyncio.run(self.upload(UploadFile(filename='downloaded.webm',file=BytesIO(b'webm data'))))
            self.assertTrue(finished.wait(5),'Upload conversion worker did not finish.')

        self.assertEqual(updates[-1]['status'],'done')
        self.assertEqual((self.data/(result['job']+'.mp4')).read_bytes(),b'converted mp4')
        self.assertFalse(list(self.data.glob('*.source.webm')))
        self.assertEqual(ffmpeg.call_args.args[0][0],'ffmpeg')
        self.assertIn('copy',ffmpeg.call_args.args[0])
        self.assertTrue(any(update.get('stage','').startswith('Converting') for update in updates))
        self.assertTrue(any(0<update.get('progress',0)<1 for update in updates))

    def test_h264_yuv420p_can_be_copied_into_mp4(self):
        info={'streams':[{'codec_type':'video','codec_name':'h264','pix_fmt':'yuv420p','level':40}]}
        with patch('app.upload_stream_info',return_value=info):
            self.assertTrue(upload_can_copy_video(Path('source.mkv')))

    def test_unsupported_video_format_is_reencoded(self):
        info={'streams':[{'codec_type':'video','codec_name':'hevc','pix_fmt':'yuv420p','level':40}]}
        with patch('app.upload_stream_info',return_value=info):
            self.assertFalse(upload_can_copy_video(Path('source.mkv')))

if __name__=='__main__':unittest.main()
