"""Run: python -m unittest discover -s tests -v."""
from pathlib import Path
import tempfile
import unittest

from captions import hook_lines, write


class CaptionPartLabels(unittest.TestCase):
    def test_part_label_is_burned_in_for_the_clip_duration(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            _, srt = write(
                [{'start': 0.2, 'end': 0.8, 'text': 'Hello'}],
                'clean',
                path,
                'clip',
                hook='This is a viral moment',
                hook_y=300,
                part_label='Part 1',
                duration=12,
                caption_x=320,
                position=1200,
            )

            ass = (path / 'clip.ass').read_text(encoding='utf-8')
            self.assertIn('0:00:00.00,0:00:12.00', ass)
            self.assertIn('PART 1', ass)
            self.assertIn(r'\pos(320,1200)', ass)
            self.assertIn(r'\an8\pos(540,300)', ass)
            self.assertIn(r'\an2\pos(540,1810)', ass)
            self.assertEqual((path / srt).read_text(encoding='utf-8'), '1\n00:00:00,200 --> 00:00:00,800\nHello\n')

    def test_hook_is_limited_to_two_lines(self):
        self.assertLessEqual(len(hook_lines('A surprising viral moment from the latest match')), 2)

    def test_social_handle_watermark_and_end_card_timing(self):
        with tempfile.TemporaryDirectory() as folder:
            path = Path(folder)
            write([], 'clean', path, 'watermark', social_handle='@Ajay_Clips',
                  social_placement='throughout', duration=12)
            watermark = (path / 'watermark.ass').read_text(encoding='utf-8')
            self.assertIn('0:00:00.00,0:00:12.00', watermark)
            self.assertIn('@Ajay_Clips', watermark)

            write([], 'clean', path, 'end-card', social_handle='@Ajay_Clips',
                  social_placement='end', duration=12)
            end_card = (path / 'end-card.ass').read_text(encoding='utf-8')
            self.assertIn('0:00:09.00,0:00:12.00', end_card)
            self.assertIn('FOLLOW\\N@Ajay_Clips', end_card)


if __name__ == '__main__':
    unittest.main()
