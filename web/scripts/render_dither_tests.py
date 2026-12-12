#!/usr/bin/env python3
# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Render dither grids: every image-type × every dither (+ mark preset)."""

from __future__ import annotations

import json
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image, ImageDraw  # noqa: E402

from xplib import imageprint, tspl  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "public" / "dither"
GEO = tspl.LabelGeometry(width_mm=96.859, height_mm=62.704, gap_mm=1.685)

# Prefer local demo refs; fall back to demo/me.jpg / lenik.png
REF_FILES = {
    "portrait": ["demo/refs/portrait-me.jpg", "demo/me.jpg", "demo/refs/portrait.jpg"],
    "animal": ["demo/refs/animal.jpg"],
    "food": ["demo/refs/food.jpg"],
    "landscape": ["demo/refs/landscape.jpg"],
    "product": ["demo/refs/product.jpg"],
    "scan": ["demo/refs/scan.jpg"],
    "anime": ["demo/refs/anime-lenik.png", "demo/lenik.png", "demo/refs/anime.jpg"],
}

# Skip pure none for gallery density; keep threshold + error-diffusion + ordered.
GALLERY_DITHERS = [
    "threshold",
    "floyd",
    "ordered",
    "atkinson",
    "jarvis",
    "stucki",
]


def resolve_source(itype: str) -> Path:
    for rel in REF_FILES[itype]:
        p = ROOT / rel
        if p.is_file():
            return p
    raise FileNotFoundError(f"no reference image for {itype}")


def render_view(path: Path, *, image_type: str, dither: str):
    d, thr, adj, itype = imageprint.resolve_image_render(
        image_type=image_type, dither=dither
    )
    # Force the requested dither (override preset) while keeping type tone.
    mono, plan = imageprint.prepare_image(
        path,
        GEO,
        dither=dither,  # type: ignore[arg-type]
        threshold=thr,
        adjust=adj,
        scale="fit",
        fit="cover",
        scale_up=True,
    )
    lw = tspl.mm_to_dots(GEO.width_mm)
    lh = tspl.mm_to_dots(GEO.height_mm)
    canvas = Image.new("L", (lw, lh), 255)
    canvas.paste(mono.convert("L"), (plan.placed_x_dots, plan.placed_y_dots))
    view = canvas.transpose(Image.Transpose.ROTATE_270)
    return view, plan, itype


def main() -> int:
    OUT.mkdir(parents=True, exist_ok=True)
    # Clear old panel naming scheme leftovers carefully — keep directory.
    for old in OUT.glob("*.png"):
        old.unlink()

    suites = {}
    for itype in imageprint.IMAGE_TYPE_NAMES:
        src = resolve_source(itype)
        preset = imageprint.IMAGE_PRESETS[itype]
        panels = []
        thumbs = []
        for dither in GALLERY_DITHERS:
            view, plan, _ = render_view(src, image_type=itype, dither=dither)
            is_preset = dither == preset.dither
            fname = f"{itype}__{dither}.png"
            view2 = view.resize(
                (view.size[0] * 2, view.size[1] * 2), Image.Resampling.NEAREST
            )
            view2.save(OUT / fname, optimize=True)
            panel = {
                "id": dither,
                "label": dither,
                "file": f"/dither/{fname}",
                "dither": dither,
                "is_preset": is_preset,
                "brightness": plan.brightness,
                "contrast": plan.contrast,
                "tonality": plan.tonality,
                "waterline": plan.waterline,
                "histo_mean": plan.histo_mean,
                "bitmap": f"{plan.placed_w_dots}x{plan.placed_h_dots}",
            }
            panels.append(panel)
            thumbs.append((dither, view, is_preset, plan))

        # Contact sheet row
        w, h = thumbs[0][1].size
        gap, cap_h, pad = 10, 40, 8
        sheet_w = len(thumbs) * w + (len(thumbs) + 1) * gap
        sheet = Image.new("RGB", (sheet_w, h + pad * 2 + cap_h), (28, 28, 30))
        draw = ImageDraw.Draw(sheet)
        title = f"{itype}  preset={preset.dither}  src={src.name}"
        draw.text((gap, 6), title, fill=(240, 240, 240))
        for i, (dither, im, is_preset, plan) in enumerate(thumbs):
            x = gap + i * (w + gap)
            border = (212, 85, 26) if is_preset else (255, 255, 255)
            sheet.paste(Image.new("RGB", (w + 4, h + 4), border), (x - 2, pad + cap_h - 2))
            sheet.paste(im.convert("RGB"), (x, pad + cap_h))
            tag = f"{dither}{' ★' if is_preset else ''}"
            draw.text((x, pad + 22), tag, fill=(230, 200, 160) if is_preset else (200, 200, 200))
        sheet_name = f"{itype}__sheet.png"
        sheet.save(OUT / sheet_name, optimize=True)

        suites[itype] = {
            "image_type": itype,
            "source": str(src.relative_to(ROOT)),
            "title": f"{itype} — {src.name}",
            "preset_dither": preset.dither,
            "preset_note": preset.note,
            "sheet": f"/dither/{sheet_name}",
            "panels": panels,
        }
        print(f"wrote {itype} preset={preset.dither} panels={len(panels)}")

    (OUT / "manifest.json").write_text(
        json.dumps(suites, indent=2) + "\n", encoding="utf-8"
    )
    print(f"manifest → {OUT / 'manifest.json'}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
