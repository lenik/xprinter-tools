#!/usr/bin/env python3
# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Generate web/src/data/*.json from xplib (photo presets, fit-count matrix, CLI)."""

from __future__ import annotations

import json
import math
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(ROOT / "src"))

from PIL import Image  # noqa: E402

from xplib import imageprint, tspl  # noqa: E402
from xplib.commands import COMMANDS, add_command_parsers  # noqa: E402

OUT = Path(__file__).resolve().parents[1] / "src" / "data"
OUT.mkdir(parents=True, exist_ok=True)

LABEL_W_MM = 96.859
LABEL_H_MM = 62.704
DPI = tspl.DPI


def dots_to_mm(dots: int) -> float:
    return round(dots * 25.4 / DPI, 3)


def gen_image_presets() -> dict:
    rows = []
    for name in imageprint.IMAGE_TYPE_NAMES:
        p = imageprint.IMAGE_PRESETS[name]
        aliases = [k for k, v in imageprint.IMAGE_TYPE_ALIASES.items() if v == name]
        rows.append(
            {
                "type": name,
                "aliases": aliases,
                "dither": p.dither,
                "brightness": p.brightness,
                "contrast": p.contrast,
                "exposure": p.exposure,
                "channel": p.channel,
                "threshold": p.threshold,
                "note": p.note,
            }
        )
    return {
        "ditherAlgorithms": list(imageprint.DITHER_NAMES),
        "presets": rows,
    }


def expected_layout(sw, sh, box_w, box_h, *, scale, fit_count, allow_upscale):
    c = max(1, int(fit_count))
    if scale == "fit":
        tall = sh * box_w >= sw * box_h
        if tall:
            target_h = box_h * c
            factor = min(box_w / sw, target_h / sh)
            if not allow_upscale:
                factor = min(factor, 1.0)
            dw = max(1, int(round(sw * factor)))
            dh = max(1, int(round(sh * factor)))
            rows = min(c, max(1, math.ceil(dh / box_h)))
            return 1, rows, factor, dw, dh
        target_w = box_w * c
        factor = min(target_w / sw, box_h / sh)
        if not allow_upscale:
            factor = min(factor, 1.0)
        dw = max(1, int(round(sw * factor)))
        dh = max(1, int(round(sh * factor)))
        cols = min(c, max(1, math.ceil(dw / box_w)))
        rows = max(1, math.ceil(dh / box_h))
        return cols, rows, factor, dw, dh
    if scale == "fit-width":
        target_w = c * box_w
        factor = target_w / sw
        if not allow_upscale:
            factor = min(factor, 1.0)
            dw = max(1, int(round(sw * factor)))
            dh = max(1, int(round(sh * factor)))
            cols = min(c, max(1, math.ceil(dw / box_w)))
            rows = max(1, math.ceil(dh / box_h))
            return cols, rows, factor, dw, dh
        dw = max(1, int(round(sw * factor)))
        dh = max(1, int(round(sh * factor)))
        rows = max(1, math.ceil(dh / box_h))
        return c, rows, factor, dw, dh
    if scale == "fit-height":
        target_h = c * box_h
        factor = target_h / sh
        if not allow_upscale:
            factor = min(factor, 1.0)
            dw = max(1, int(round(sw * factor)))
            dh = max(1, int(round(sh * factor)))
            rows = min(c, max(1, math.ceil(dh / box_h)))
            cols = max(1, math.ceil(dw / box_w))
            return cols, rows, factor, dw, dh
        dw = max(1, int(round(sw * factor)))
        dh = max(1, int(round(sh * factor)))
        cols = max(1, math.ceil(dw / box_w))
        return cols, c, factor, dw, dh
    raise ValueError(scale)


def gen_fit_matrix() -> dict:
    box_w = tspl.mm_to_dots(LABEL_W_MM, DPI)
    box_h = tspl.mm_to_dots(LABEL_H_MM, DPI)
    paper = imageprint.default_orientation(LABEL_W_MM, LABEL_H_MM)
    docs = [
        ("tiny", 40.0, 30.0),
        ("tinyP", 30.0, 40.0),
        ("label", LABEL_W_MM, LABEL_H_MM),
        ("tall2", LABEL_W_MM, LABEL_H_MM * 2.2),
        ("wide2", LABEL_W_MM * 2.2, LABEL_H_MM),
        ("poster", LABEL_W_MM * 3.1, LABEL_H_MM * 2.4),
        ("strip", LABEL_W_MM * 0.5, LABEL_H_MM * 4.5),
    ]
    rows = []
    mismatches = 0
    for name, w_mm, h_mm in docs:
        for scale in ("fit", "fit-width", "fit-height"):
            for c in (1, 2, 3):
                for scale_up in (True, False):
                    sw0 = max(1, tspl.mm_to_dots(w_mm, DPI))
                    sh0 = max(1, tspl.mm_to_dots(h_mm, DPI))
                    img = Image.new("RGB", (sw0, sh0), (0, 0, 0))
                    img, rotated = imageprint.maybe_rotate_for_orientation(
                        img, paper
                    )
                    sw, sh = img.size
                    tiles, factor, (cols, rws) = imageprint.layout_for_fit_count(
                        img,
                        box_w,
                        box_h,
                        scale=scale,  # type: ignore[arg-type]
                        fit_count=c,
                        allow_upscale=scale_up,
                    )
                    exp_c, exp_r, exp_f, dw, dh = expected_layout(
                        sw,
                        sh,
                        box_w,
                        box_h,
                        scale=scale,
                        fit_count=c,
                        allow_upscale=scale_up,
                    )
                    ok = (cols, rws) == (exp_c, exp_r) and len(tiles) == exp_c * exp_r
                    if not ok:
                        mismatches += 1
                    rows.append(
                        {
                            "doc": name,
                            "srcMm": f"{w_mm:g}x{h_mm:g}",
                            "scale": scale,
                            "fit": "cover",
                            "fitCount": c,
                            "scaleUp": scale_up,
                            "rotated": rotated,
                            "scaledMm": f"{dots_to_mm(dw):g}x{dots_to_mm(dh):g}",
                            "expect": f"{exp_c}x{exp_r}",
                            "actual": f"{cols}x{rws}",
                            "tiles": len(tiles),
                            "factor": round(factor, 4),
                            "ok": ok,
                        }
                    )
    return {
        "labelMm": f"{LABEL_W_MM:g}x{LABEL_H_MM:g}",
        "paper": paper,
        "dpi": DPI,
        "mismatches": mismatches,
        "rows": rows,
    }


def gen_cli_summary() -> dict:
    import argparse

    parser = argparse.ArgumentParser(prog="xprinter")
    sub = parser.add_subparsers(dest="command")
    add_command_parsers(sub)
    commands = []
    for action in parser._subparsers._group_actions:  # noqa: SLF001
        for name, sp in action.choices.items():
            help_txt = (
                sp.description
                or getattr(sp, "help", None)
                or ""
            )
            commands.append({"name": name, "help": str(help_txt).strip()})
    return {
        "prog": "xprinter",
        "commandNames": list(COMMANDS),
        "commands": sorted(commands, key=lambda c: c["name"]),
        "version": (ROOT / "VERSION").read_text(encoding="utf-8").strip(),
        "dpi": {"head": tspl.HEAD_DPI, "tspl": tspl.DPI},
    }


def main() -> int:
    dither_manifest = Path(__file__).resolve().parents[1] / "public" / "dither" / "manifest.json"
    payloads = {
        "imagePresets.json": gen_image_presets(),
        "fitMatrix.json": gen_fit_matrix(),
        "cli.json": gen_cli_summary(),
    }
    if dither_manifest.is_file():
        payloads["ditherTests.json"] = json.loads(
            dither_manifest.read_text(encoding="utf-8")
        )
    for name, data in payloads.items():
        path = OUT / name
        path.write_text(json.dumps(data, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
        print(f"wrote {path.relative_to(ROOT)}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
