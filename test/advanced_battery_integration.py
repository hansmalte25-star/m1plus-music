#!/usr/bin/env python3
"""Host integration tests: real AWTK serialization, packaged faces and layout metrics.
Not an emulator test; does not execute the stock AWTK or MIPS payload.
"""
import sys
import tempfile
import unittest
from pathlib import Path
from PIL import Image

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "tools"))
import advanced_battery_art as A
import awtk_ui as W
import mod_icons as M
import pod_pages as P
import pod_settings as S
import pod_ui as U
import palette
import statusbar as B
from awtk_text import Ttf, awtk_width


def box(w):
    return w.x, w.y, w.w, w.h


class BatteryIntegration(unittest.TestCase):
    def test_picker(self):
        page = P.BATSTYLE_PAGE
        self.assertEqual(P.PAGE_ORDER[P.page_index(page.key)], page.key)
        self.assertEqual([r.label for r in page.rows], list(A.LABELS))
        self.assertEqual([r.arg for r in page.rows], [0, 1, 2])
        self.assertTrue(all(P.row_kind(r) == "check" for r in page.rows))
        self.assertEqual(P.SETTING_FILES[-1], "battery-style")
        data = W.serialize(U.build_page(page))
        tree = W.parse(data)
        self.assertEqual(W.serialize(tree), data)
        self.assertTrue(tree.find("btn_return"))
        font = Ttf(ROOT / "assets/fonts/Inter-m1plus.ttf")
        for i, row in enumerate(page.rows):
            w = tree.find(f"pod_row{i}")
            label, pct, image, check = w.children
            self.assertEqual(w.type, "list_item")
            self.assertNotEqual(w.get("sensitive"), "false")
            self.assertEqual(box(w), (0, 10 + i * (S.BATSTYLE_ROW_H + S.GAP_H), S.LIST_W, S.BATSTYLE_ROW_H))
            self.assertEqual(box(label), S.BATSTYLE_LABEL_BOX)
            self.assertEqual(label.get("tr_text"), row.label)
            self.assertLessEqual(awtk_width(font, row.label, 19) + 4, label.w)
            self.assertEqual(box(pct), S.BATSTYLE_PCT_BOX)
            self.assertEqual(pct.get("text"), "86%")
            self.assertEqual(box(image), S.BATSTYLE_PREVIEW_BOX)
            self.assertEqual(image.get("image"), A.preview_name(i))
            self.assertEqual(box(check), S.accessory("check", S.BATSTYLE_ROW_H))
            self.assertEqual(check.get("visible"), "false")
            self.assertTrue(all(c.get("sensitive") == "false" for c in w.children))
            self.assertLessEqual(label.x + label.w, check.x)
            self.assertLessEqual(pct.x + pct.w, image.x)
        appearance = W.parse(W.serialize(U.build_page(P.APPEARANCE_PAGE)))
        self.assertEqual(appearance.find("pod_value5").get("tr_text"), "Solid")

    def test_install(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            (root / M.IMG).mkdir(parents=True)
            M.add_advanced_battery_icons(root)
            rels = M.added_rels()
            self.assertEqual(sorted(p.stem for p in (root / M.IMG).glob("*.png")), A.asset_names())
            for name, image in A.assets().items():
                file = root / M.IMG / (name + ".png")
                with Image.open(file) as im:
                    self.assertEqual(im.tobytes(), image.tobytes())
                self.assertEqual(rels.count(str(file.relative_to(root / "rootfs"))), 1)

    def test_status_widgets(self):
        for suffix in ("", "_dd", "_lk"):
            root = W.Widget("view", 0, 0, 320, 30, [("name", "bar")])
            root.children = [W.Widget("progress_bar", 283, 9, 24, 12, [("name", "pgbar_battery")]),
                             W.Widget("image", 282, 8, 28, 14, [("name", "img_battery")])]
            B.battery_parts(root, suffix)
            root = W.parse(W.serialize(root))
            image = root.find("pod_ab" + suffix)
            label = root.find("pod_ab_pct" + suffix)
            self.assertEqual(box(image), (282, 8, 28, 14))
            self.assertEqual(box(label), (247, 6, 35, 18))
            self.assertEqual(image.get("visible"), "false")
            self.assertEqual(label.get("visible"), "false")
            self.assertEqual(image.get("sensitive"), "false")
            self.assertEqual(label.get("sensitive"), "false")
            self.assertTrue(root.find("img_battery"))

    def test_host_layout_metrics(self):
        font = Ttf(ROOT / "assets/fonts/Inter-m1plus.ttf")
        self.assertLessEqual(max(awtk_width(font, f"{p}%", 12) for p in range(101)) + 4, 35)
        for h in range(1, 13):
            for m in range(60):
                for a in ("AM", "PM"):
                    width = awtk_width(font, f"{h}:{m:02d} {a}", 13)
                    self.assertLessEqual(143 + (width + 1) // 2 + 3 + 69, 242)
        for h in range(24):
            for m in range(60):
                width = awtk_width(font, f"{h:02d}:{m:02d}", 13)
                self.assertLessEqual(140 + (width + 1) // 2 + 3 + 83, 242)

    def test_palette_preserves_faces(self):
        for name, im in A.assets().items():
            for accent in palette.ACCENTS:
                for bg in ("black", "tinted"):
                    self.assertEqual(palette.render_image(name, im, bg, accent).tobytes(), im.tobytes())


if __name__ == "__main__":
    unittest.main(verbosity=2)
