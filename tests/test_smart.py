import unittest
from unittest.mock import patch

import smart

class SmartClipLengths(unittest.TestCase):
    def test_candidate_shrinking_never_goes_below_minimum(self):
        attempted_lengths=[]

        def rank(_src,_duration,_count,length,_report,_motion,_extra):
            attempted_lengths.append(length)
            count=1 if length>45 else 2
            return [
                {'start':i*50,'end':i*50+length,'title':'Moment','score':50,'reason':'','features':{}}
                for i in range(count)
            ]

        with patch('smart.rank',side_effect=rank), patch('smart.transcribe',return_value={'words':[]}), \
             patch('smart._model',return_value=None), patch('smart._gemini_rank',return_value=None), \
             patch('smart.learn.score',return_value=.5):
            clips,_=smart.find('source.mp4',200,2,60,lambda *_:None,min_len=45,motion=False)

        self.assertEqual(attempted_lengths,[60,45])
        self.assertEqual([clip['end']-clip['start'] for clip in clips],[45,45])
        self.assertTrue(all(45<=clip['end']-clip['start']<=60 for clip in clips))

    def test_accepts_clip_ranges_above_previous_caps(self):
        candidates=[
            {'start':i*30,'end':i*30+250,'title':'Moment','score':50,'reason':'','features':{}}
            for i in range(3)
        ]
        with patch('smart.rank',return_value=candidates), \
             patch('smart.transcribe',return_value={'words':[]}), \
             patch('smart._model',return_value=None), \
             patch('smart._gemini_rank',return_value=None), \
             patch('smart.learn.score',return_value=.5):
            clips,_=smart.find('source.mp4',400,1,300,lambda *_:None,min_len=200,motion=False)

        self.assertEqual(clips[0]['end']-clips[0]['start'],250)

    def test_speech_lead_does_not_shorten_clip_below_minimum(self):
        clip={'start':0,'end':60}
        words=[{'start':40,'end':41,'text':'speech'}]

        smart.snap(clip,words,30,60)

        self.assertGreaterEqual(clip['end']-clip['start'],30)
        self.assertLessEqual(clip['end']-clip['start'],60)

    def test_rejects_minimum_longer_than_maximum(self):
        with self.assertRaisesRegex(ValueError,'cannot exceed'):
            smart.find('source.mp4',200,1,30,lambda *_:None,min_len=45)

    def test_rejects_source_shorter_than_minimum(self):
        with self.assertRaisesRegex(ValueError,'shorter than the minimum'):
            smart.find('source.mp4',20,1,60,lambda *_:None,min_len=30)

if __name__=='__main__':unittest.main()
