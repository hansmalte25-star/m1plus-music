#!/usr/bin/env python3
"""Host tests for the two native advanced battery faces."""
import sys
import unittest
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parents[1] / "tools"))
import advanced_battery_art as A


class BatteryArt(unittest.TestCase):
    def test_thresholds(self):
        for p in range(101):
            self.assertEqual(A.dots(p), 0 if p == 0 else 1 if p <= 33 else 2 if p <= 66 else 3)
            self.assertEqual(A.fill_width(p), 29 * p / 100)
        for p in (1, 34, 67):
            self.assertGreater(sum(A._dot_mask(A.dots(p)).get_flattened_data()),
                               sum(A._dot_mask(A.dots(p - 1)).get_flattened_data()))

    def test_native_all_states(self):
        art = A.assets()
        self.assertEqual(sorted(art), A.asset_names())
        for style in (1, 2):
            for charging in (False, True):
                for p in range(101):
                    with self.subTest(style=style, charging=charging, pct=p):
                        im = A.render(style, p, charging)
                        self.assertEqual((im.size, im.mode), ((28, 14), "RGBA"))
                        self.assertEqual(im.tobytes(), art[A.asset_name(style, p, charging)].tobytes())
                        alpha = im.getchannel("A")
                        self.assertEqual(alpha.getextrema(), (0, 255))
                        self.assertTrue(any(0 < a < 255 for a in alpha.get_flattened_data()))
                        rgb = A.CHARGE if charging else A.LOW if p < 20 else A.NORMAL
                        self.assertIn(rgb + (255,), set(im.get_flattened_data()))
                        if charging and style == 2:
                            self.assertIn((255, 255, 255, 255), set(im.get_flattened_data()))

    def test_monotonic_fill(self):
        prev = A._fill_mask(0)
        self.assertEqual(prev.getbbox(), None)
        for p in range(1, 101):
            now = A._fill_mask(p)
            self.assertTrue(all(b >= a for a, b in zip(prev.get_flattened_data(), now.get_flattened_data())), p)
            self.assertGreater(sum(now.get_flattened_data()), sum(prev.get_flattened_data()), p)
            prev = now
        self.assertEqual(prev.getbbox(), (3, 3, 22, 11))

    def test_native_geometry(self):
        from PIL import ImageChops
        self.assertEqual(A._dot_mask(3).getbbox(), (1, 0, 27, 14))
        self.assertEqual(A._fill_rim().getbbox(), (0, 1, 27, 13))
        for i, bounds in enumerate(((5, 4, 9, 10), (10, 4, 13, 10), (15, 4, 18, 10))):
            self.assertEqual(ImageChops.subtract(A._dot_mask(i + 1), A._dot_mask(i)).getbbox(), bounds)
        area = lambda p: sum(A._fill_mask(p).get_flattened_data()) / 255
        full = area(100)
        for p in range(101):
            self.assertLess(abs(area(p) - full * p / 100), 0.6, p)

    def test_colors(self):
        for p in range(101):
            self.assertEqual(A.color(p, False), A.LOW if p < 20 else A.NORMAL)
            self.assertEqual(A.color(p, True), A.CHARGE)

    def test_invalid(self):
        for p in (-1, 101, None, "86", 86.0, True):
            with self.assertRaises(ValueError):
                A.render(1, p)
        for s in (-1, 0, 3):
            with self.assertRaises(ValueError):
                A.render(s, 86)

    def test_preview(self):
        art = A.assets()
        self.assertEqual(art[A.preview_name(0)].tobytes(), A.legacy_preview(86).tobytes())
        for s in (1, 2):
            self.assertEqual(art[A.preview_name(s)].tobytes(), A.render(s, 86).tobytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
