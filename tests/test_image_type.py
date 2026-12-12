# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from PIL import Image

from xplib import imageprint, tspl


class ImageTypeTests(unittest.TestCase):
    def test_aliases(self) -> None:
        self.assertEqual(imageprint.normalize_image_type("portrait"), "portrait")
        self.assertEqual(imageprint.normalize_image_type("PET"), "animal")
        self.assertEqual(imageprint.normalize_image_type("SCAN"), "scan")

    def test_reject_non_english(self) -> None:
        with self.assertRaises(ValueError):
            imageprint.normalize_image_type("人像")

    def test_preset_overrides(self) -> None:
        d, thr, adj, it = imageprint.resolve_image_render(image_type="portrait")
        self.assertEqual(it, "portrait")
        self.assertEqual(d, "zhoufang")
        self.assertGreater(adj.brightness, 0.0)
        d2, _, _, _ = imageprint.resolve_image_render(
            image_type="portrait", dither="floyd"
        )
        self.assertEqual(d2, "floyd")

    def test_anime_default_structure(self) -> None:
        d, _, adj, it = imageprint.resolve_image_render(image_type="anime")
        self.assertEqual(it, "anime")
        self.assertEqual(d, "structure")
        self.assertGreater(adj.contrast, 0.0)

    def test_scan_structure(self) -> None:
        d, thr, _, _ = imageprint.resolve_image_render(image_type="scan")
        self.assertEqual(d, "structure")
        self.assertGreaterEqual(thr, 128)

    def test_histogram_high_key_raises_waterline(self) -> None:
        bright = Image.new("L", (64, 64), 220)
        tone = imageprint.waterline_from_tone(
            imageprint.analyze_histogram(bright), base_threshold=128
        )
        self.assertEqual(tone.tonality, "high-key")
        self.assertGreater(tone.waterline, 128)

    def test_histogram_low_key_lowers_waterline(self) -> None:
        dark = Image.new("L", (64, 64), 40)
        tone = imageprint.waterline_from_tone(
            imageprint.analyze_histogram(dark), base_threshold=128
        )
        self.assertEqual(tone.tonality, "low-key")
        self.assertLess(tone.waterline, 128)

    def test_prepare_records_tonality(self) -> None:
        geo = tspl.LabelGeometry(width_mm=60, height_mm=40, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "p.png"
            Image.new("RGB", (40, 50), (200, 190, 180)).save(path)
            d, thr, adj, _ = imageprint.resolve_image_render(image_type="portrait")
            _mono, plan = imageprint.prepare_image(
                path,
                geo,
                dither=d,
                threshold=thr,
                adjust=adj,
                scale="fit",
                fit="cover",
            )
        self.assertEqual(plan.dither, "zhoufang")
        self.assertIsNotNone(plan.tonality)
        self.assertGreater(plan.waterline, 0)


class ScaleFitTests(unittest.TestCase):
    def test_no_scale_down_choice(self) -> None:
        self.assertNotIn("scale-down", imageprint.FIT_MODES)
        with self.assertRaises(ValueError):
            imageprint.resolve_scale_fit(
                scale=None, fit="scale-down", default_scale="fit"
            )

    def test_contain_without_scale_up_does_not_enlarge(self) -> None:
        dw, dh, factor, _ = imageprint.compute_fit_placement(
            10, 10, 100, 50, fit="contain", allow_upscale=False
        )
        self.assertEqual((dw, dh), (10, 10))
        self.assertLessEqual(factor, 1.0)

    def test_contain_with_scale_up_enlarges(self) -> None:
        dw, dh, factor, _ = imageprint.compute_fit_placement(
            10, 10, 100, 50, fit="contain", allow_upscale=True
        )
        self.assertEqual((dw, dh), (50, 50))
        self.assertGreater(factor, 1.0)


if __name__ == "__main__":
    unittest.main()
