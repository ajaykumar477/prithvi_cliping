import unittest

from viral_text import spoken_hook


class ViralTextTests(unittest.TestCase):
    def test_prefers_an_exact_ai_quote_from_the_transcript(self):
        words = [
            {'text': 'I', 'start': 0, 'end': .2},
            {'text': 'cannot', 'start': .2, 'end': .5},
            {'text': 'believe', 'start': .5, 'end': .8},
            {'text': 'we', 'start': .8, 'end': 1},
            {'text': 'actually', 'start': 1, 'end': 1.3},
            {'text': 'won', 'start': 1.3, 'end': 1.5},
            {'text': 'that', 'start': 1.5, 'end': 1.7},
            {'text': 'game!', 'start': 1.7, 'end': 2},
        ]

        self.assertEqual(
            spoken_hook(words, 'We actually won that game!'),
            'we actually won that game!',
        )

    def test_invalid_paraphrase_falls_back_to_spoken_words(self):
        words = [
            {'text': 'No', 'start': 0, 'end': .2},
            {'text': 'way,', 'start': .2, 'end': .4},
            {'text': 'we', 'start': .4, 'end': .6},
            {'text': 'actually', 'start': .6, 'end': .9},
            {'text': 'won', 'start': .9, 'end': 1.1},
            {'text': 'that', 'start': 1.1, 'end': 1.3},
            {'text': 'game!', 'start': 1.3, 'end': 1.6},
        ]

        hook = spoken_hook(words, 'We just achieved victory!')
        self.assertEqual(hook, 'No way, we actually won that game!')
        self.assertLessEqual(len(hook), 34)

    def test_returns_empty_when_the_clip_has_no_transcribed_speech(self):
        self.assertEqual(spoken_hook([]), '')


if __name__ == '__main__':
    unittest.main()
