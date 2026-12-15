# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from xplib import imageprint, tspl


class ImagePrintTests(unittest.TestCase):
    def test_default_orientation_from_paper(self) -> None:
        self.assertEqual(imageprint.default_orientation(100, 63), "landscape")
        self.assertEqual(imageprint.default_orientation(50, 80), "portrait")

    def test_resolve_scale_fit(self) -> None:
        self.assertEqual(
            imageprint.resolve_scale_fit(scale=None, fit=None, default_scale="fit"),
            ("fit", "cover"),
        )
        self.assertEqual(
            imageprint.resolve_scale_fit(scale="fit", fit=None, default_scale="fit"),
            ("fit", "cover"),
        )
        self.assertEqual(
            imageprint.resolve_scale_fit(scale=None, fit="cover", default_scale="none"),
            ("fit", "cover"),
        )
        self.assertEqual(
            imageprint.resolve_scale_fit(scale="none", fit=None, default_scale="fit"),
            ("none", "none"),
        )
        self.assertEqual(
            imageprint.resolve_scale_fit(
                scale="fit-width", fit="contain", default_scale="fit"
            ),
            ("fit-width", "contain"),
        )

    def test_pack_bitmap_header_and_bits(self) -> None:
        img = Image.new("1", (8, 2), 255)  # white → bits set (no burn)
        px = img.load()
        px[0, 0] = 0  # black → MSB cleared (burn)
        data, width_bytes, height = imageprint.pack_1bit_rows(img)
        self.assertEqual(width_bytes, 1)
        self.assertEqual(height, 2)
        self.assertEqual(data[0], 0x7F)
        self.assertEqual(data[1], 0xFF)

    def test_fit_fill_stretches_to_label(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=50, gap_mm=2)
        m = imageprint.MarginsMm()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "sq.png"
            Image.new("RGB", (20, 20), (0, 0, 0)).save(path)
            mono, plan = imageprint.prepare_image(
                path, geo, scale="fit", fit="fill", dither="threshold"
            )
        self.assertEqual(plan.fit, "fill")
        print_w = tspl.mm_to_dots(100 - m.left - m.right)
        print_h = tspl.mm_to_dots(50 - m.top - m.bottom)
        self.assertEqual(plan.placed_w_dots, print_w)
        self.assertEqual(plan.placed_h_dots, print_h)
        self.assertEqual(mono.size, (plan.placed_w_dots, plan.placed_h_dots))
        self.assertEqual(plan.placed_x_dots, tspl.mm_to_dots(m.left))
        self.assertEqual(plan.placed_y_dots, tspl.mm_to_dots(m.top))

    def test_fit_contain_centers_bitmap(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=50, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "tiny.png"
            Image.new("RGB", (10, 10), (0, 0, 0)).save(path)
            mono, plan = imageprint.prepare_image(
                path,
                geo,
                scale="fit",
                fit="contain",
                scale_up=False,
                dither="threshold",
            )
        label_w = tspl.mm_to_dots(100)
        label_h = tspl.mm_to_dots(50)
        self.assertEqual(mono.size, (plan.placed_w_dots, plan.placed_h_dots))
        self.assertLess(plan.placed_w_dots, label_w)
        self.assertEqual(plan.placed_x_dots, (label_w - plan.placed_w_dots) // 2)
        self.assertEqual(plan.placed_y_dots, (label_h - plan.placed_h_dots) // 2)

    def test_fit_contain_scale_up_flag(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=50, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "tiny.png"
            Image.new("RGB", (10, 10), (0, 0, 0)).save(path)
            _a, down = imageprint.prepare_image(
                path,
                geo,
                scale="fit",
                fit="contain",
                scale_up=False,
                dither="threshold",
            )
            _b, up = imageprint.prepare_image(
                path,
                geo,
                scale="fit",
                fit="contain",
                scale_up=True,
                dither="threshold",
            )
        self.assertLessEqual(down.scale_factor, 1.0)
        self.assertGreater(up.scale_factor, 1.0)

    def test_fit_cover_fills_box(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=50, gap_mm=2)
        m = imageprint.MarginsMm()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "wide.png"
            Image.new("RGB", (80, 20), (0, 0, 0)).save(path)
            _mono, plan = imageprint.prepare_image(
                path, geo, scale="fit", fit="cover", dither="threshold"
            )
        print_w = tspl.mm_to_dots(100 - m.left - m.right)
        print_h = tspl.mm_to_dots(50 - m.top - m.bottom)
        self.assertEqual(plan.placed_w_dots, print_w)
        self.assertEqual(plan.placed_h_dots, print_h)
        self.assertEqual(plan.placed_x_dots, tspl.mm_to_dots(m.left))
        self.assertEqual(plan.placed_y_dots, tspl.mm_to_dots(m.top))

    def test_channel_and_tone(self) -> None:
        geo = tspl.LabelGeometry(width_mm=40, height_mm=20, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "c.png"
            Image.new("RGB", (16, 8), (200, 40, 40)).save(path)
            _m, plan = imageprint.prepare_image(
                path,
                geo,
                scale="fit",
                fit="fill",
                dither="threshold",
                adjust=imageprint.ImageAdjust(
                    brightness=0.2, contrast=-0.1, exposure=0.0, channel="r"
                ),
            )
        self.assertEqual(plan.channel, "r")
        self.assertAlmostEqual(plan.brightness, 0.2)
        self.assertAlmostEqual(plan.contrast, -0.1)

    def test_build_job_contains_bitmap(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=63, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "t.png"
            Image.new("RGB", (40, 20), (0, 0, 0)).save(path)
            mono, plan = imageprint.prepare_image(
                path, geo, orientation="landscape", dither="threshold", copies=2
            )
            job = imageprint.build_bitmap_job(mono, geo, plan, post="keep")
        self.assertIn(b"BITMAP ", job)
        self.assertIn(b"PRINT 1,2", job)
        self.assertTrue(plan.orientation == "landscape")
        self.assertGreater(plan.placed_w_dots, 0)

    def test_portrait_rotates_wide_image(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=63, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "wide.png"
            Image.new("RGB", (80, 20), (128, 128, 128)).save(path)
            _mono, plan = imageprint.prepare_image(
                path, geo, orientation="portrait", dither="floyd"
            )
        self.assertTrue(plan.rotated)

    def test_auto_rotates_portrait_to_landscape_paper(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=63, gap_mm=2)
        m = imageprint.MarginsMm()
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "tall.png"
            Image.new("RGB", (40, 80), (0, 0, 0)).save(path)
            _mono, plan = imageprint.prepare_image(
                path, geo, orientation="auto", fit="cover", dither="threshold"
            )
        self.assertTrue(plan.rotated)
        self.assertEqual(plan.orientation, "landscape")
        print_w = tspl.mm_to_dots(100 - m.left - m.right)
        print_h = tspl.mm_to_dots(63 - m.top - m.bottom)
        self.assertEqual(plan.placed_w_dots, print_w)
        self.assertEqual(plan.placed_h_dots, print_h)

    def test_pack_pads_unused_bits_white(self) -> None:
        # width 10 → 2 bytes/row; bits 10–15 must stay set (white).
        img = Image.new("1", (10, 1), 255)
        px = img.load()
        px[0, 0] = 0
        data, width_bytes, height = imageprint.pack_1bit_rows(img)
        self.assertEqual(width_bytes, 2)
        self.assertEqual(height, 1)
        self.assertEqual(data[0], 0x7F)  # MSB cleared
        self.assertEqual(data[1], 0xFF)  # padding white, not black streak

    def test_fit_width_tiles_are_cols_times_rows(self) -> None:
        box_w = tspl.mm_to_dots(40)
        box_h = tspl.mm_to_dots(30)
        # Small source → upscale to 2·page_width when allow_upscale
        img = Image.new("RGB", (100, 80), (0, 0, 0))
        tiles, factor, (cols, rows) = imageprint.layout_for_fit_count(
            img, box_w, box_h, scale="fit-width", fit_count=2, allow_upscale=True
        )
        self.assertEqual(cols, 2)
        self.assertEqual(len(tiles), cols * rows)
        self.assertEqual(tiles[0].size, (box_w, box_h))
        self.assertAlmostEqual(factor, (2 * box_w) / 100, places=4)
        self.assertGreater(factor, 1.0)

    def test_fit_width_no_upscale_keeps_native_size(self) -> None:
        box_w = tspl.mm_to_dots(40)
        box_h = tspl.mm_to_dots(30)
        img = Image.new("RGB", (100, 80), (0, 0, 0))
        _tiles, factor, (cols, _rows) = imageprint.layout_for_fit_count(
            img, box_w, box_h, scale="fit-width", fit_count=2, allow_upscale=False
        )
        self.assertLessEqual(factor, 1.0)
        self.assertEqual(factor, 1.0)
        self.assertLessEqual(cols, 2)

    def test_fit_width_no_upscale_still_shrinks(self) -> None:
        box_w = tspl.mm_to_dots(40)
        box_h = tspl.mm_to_dots(30)
        # Wider than 2 pages at native size → must shrink
        img = Image.new("RGB", (box_w * 4, 50), (0, 0, 0))
        _tiles, factor, (cols, _rows) = imageprint.layout_for_fit_count(
            img, box_w, box_h, scale="fit-width", fit_count=2, allow_upscale=False
        )
        self.assertLess(factor, 1.0)
        self.assertEqual(cols, 2)

    def test_fit_height_tiles(self) -> None:
        box_w = tspl.mm_to_dots(40)
        box_h = tspl.mm_to_dots(30)
        img = Image.new("RGB", (80, 50), (0, 0, 0))
        tiles, factor, (cols, rows) = imageprint.layout_for_fit_count(
            img, box_w, box_h, scale="fit-height", fit_count=2, allow_upscale=True
        )
        self.assertEqual(rows, 2)
        self.assertEqual(len(tiles), cols * rows)
        self.assertAlmostEqual(factor, (2 * box_h) / 50, places=4)


if __name__ == "__main__":
    unittest.main()
