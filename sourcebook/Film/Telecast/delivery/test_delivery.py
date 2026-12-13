"""In-memory failure modes for the release guardrails."""
from pathlib import Path
import sys
import tempfile
import unittest
from unittest.mock import patch

import numpy as np

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
import proofread as qa
import twin


class DeliveryChecks(unittest.TestCase):
    def test_actual_boundaries(self):
        self.assertEqual([twin.left_index(i) for i in range(13)], [0] * 7 + [1] * 6)
        self.assertEqual([twin.left_index(i) for i in range(26766, 26790)], [4460] + [4461] * 23)

    def test_displaced_transition(self):
        # A small change spread over 72 pixels can evade a whole-frame average.
        def fake_luma(path, first, count, source=False):
            block = np.zeros((count, 32, 32), 'i2')
            for i in range(count):
                idx = first + i
                if not source:
                    idx = twin.left_index(6 if idx == 7 else idx)
                block[i, :6, :12] = idx * 16
            return block

        with patch.object(twin, 'luma', side_effect=fake_luma), patch.object(twin, 'log'):
            with self.assertRaisesRegex(ValueError, 'transition'):
                twin.edges(None, 90, tail=False)

    def test_review_spans(self):
        mask = np.array([0] + [1] * 23 + [0] + [1] * 24, dtype=bool)
        self.assertEqual(qa.runs(mask, 24), [[25, 48]])

    def test_reject_nonsequential_and_low_ssim(self):
        with tempfile.TemporaryDirectory(dir=qa.WORK) as tmp, patch.object(twin, 'log'):
            file = Path(tmp) / 'scores.log'
            for row in ('n:2 Y:1 All:1.0', 'n:1 Y:1 All:0.969', ''):
                file.write_text(row, encoding='ascii')
                with self.assertRaises(ValueError):
                    twin.stats(file, 1)

    def test_reject_modified_reel_interior(self):
        records = [dict(file='new.mp4', start=0, end=100)]
        altered = ['same'] * 100
        altered[50] = 'retake'
        with patch.object(qa, 'coded_pictures', side_effect=[['same'] * 100, altered]):
            with self.assertRaisesRegex(ValueError, 'version mismatch'):
                qa.verify_reels(Path('master.mp4'), records, Path('.'))

    def test_reject_mismatched_seam(self):
        records = [dict(file=str(i), start=i * 84, end=i * 84 + 84, seconds=1, sha256='fake')
                   for i in range(2)]
        fakes = [['a'] * 42, ['b'] * 42, ['a'] * 43 + ['b'] * 41]
        with patch.object(qa, 'hashes', side_effect=fakes):
            with self.assertRaisesRegex(ValueError, 'splice mismatch'):
                qa.seams(Path('master.mp4'), records, Path('.'))


if __name__ == '__main__':
    unittest.main()
