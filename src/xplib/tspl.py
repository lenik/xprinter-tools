# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""TSPL/EZD helpers shared by label models."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Iterable, Literal, Optional

# XP-T461E print-head is ~203 dpi, but TSPL coordinates / BITMAP dots on this
# firmware match the same 300 dpi scale as ALLCONFIG (1 mm ≈ 11.81 dots).
# Using 203 left ~32% of the label blank (203/300) with a clipped bitmap edge.
HEAD_DPI = 203
DPI = 300

# Official TSPL2 SET CUTTER takes OFF / BATCH / <pieces>, not ON.
# SET TEAR / SET PEEL are mutually exclusive with cutter in normal use.
PostAction = Literal[
    "keep",
    "none",
    "tear",
    "peel",
    "cut",
    "batch",
    "off",
    "on",
    "cutter_off",
]

POST_ACTION_HELP = {
    "keep": "Do not change printer post-print mode (use whatever ALLCONFIG Print Out is).",
    "none": "Disable cutter, peel and tear (SET CUTTER/PEEL/TEAR OFF).",
    "off": "Same as cutter_off: disable cutter only (SET CUTTER OFF).",
    "cutter_off": "Disable cutter (SET CUTTER OFF). Tear/peel unchanged unless combined in job setup.",
    "on": "Alias of cut: enable cutter every label (SET CUTTER 1).",
    "cut": "Cut after every printed label (SET CUTTER 1; SET TEAR/PEEL OFF).",
    "batch": "Cut once at end of the print job (SET CUTTER BATCH; SET TEAR/PEEL OFF).",
    "tear": "Advance to tear bar; no cut (SET TEAR ON; SET CUTTER OFF; SET PEEL OFF).",
    "peel": "Peel-off mode for peeler (SET PEEL ON; SET CUTTER OFF; SET TEAR OFF).",
}


@dataclass
class LabelGeometry:
    width_mm: float = 0.0
    height_mm: float = 0.0
    gap_mm: float = 0.0
    gap_offset_mm: float = 0.0
    # Peel/cutter stop fine-tune (TSPL OFFSET). Positive = feed farther past gap
    # before cut/tear stop (delays the cut relative to the adhesive trailing edge).
    offset_mm: Optional[float] = None
    density: int = 8
    speed: int = 3
    direction: int = 1
    reference_x: int = 0
    reference_y: int = 0


def mm_to_dots(mm: float, dpi: int = DPI) -> int:
    return int(round(mm * dpi / 25.4))


def offset_line(mm: float) -> str:
    """TSPL OFFSET for peel/cutter stop position (manual: peel-off & cutter modes)."""
    return f"OFFSET {round(float(mm), 3):g} mm"


def feed_line(*, mm: Optional[float] = None, dots: Optional[int] = None) -> str:
    if dots is not None:
        return f"FEED {int(dots)}"
    if mm is None:
        raise ValueError("feed needs --mm or --dots")
    return f"FEED {mm_to_dots(mm)}"


def backfeed_line(*, mm: Optional[float] = None, dots: Optional[int] = None) -> str:
    if dots is not None:
        return f"BACKFEED {int(dots)}"
    if mm is None:
        raise ValueError("backfeed needs --mm or --dots")
    return f"BACKFEED {mm_to_dots(mm)}"


def crlf_join(lines: Iterable[str]) -> str:
    out: list[str] = []
    for line in lines:
        line = line.rstrip("\r\n")
        if line == "":
            continue
        out.append(line + "\r\n")
    return "".join(out)


def post_action_lines(action: PostAction) -> list[str]:
    """TSPL lines for post-print handling (TSPL2 Programming Manual)."""
    if action == "keep":
        return []
    if action in ("none",):
        return ["SET CUTTER OFF", "SET PEEL OFF", "SET TEAR OFF"]
    if action in ("off", "cutter_off"):
        return ["SET CUTTER OFF"]
    if action in ("cut", "on"):
        # Official: SET CUTTER <pieces> — NOT "SET CUTTER ON"
        return ["SET TEAR OFF", "SET PEEL OFF", "SET CUTTER 1"]
    if action == "batch":
        return ["SET TEAR OFF", "SET PEEL OFF", "SET CUTTER BATCH"]
    if action == "tear":
        return ["SET CUTTER OFF", "SET PEEL OFF", "SET TEAR ON"]
    if action == "peel":
        return ["SET CUTTER OFF", "SET TEAR OFF", "SET PEEL ON"]
    raise ValueError(f"unknown post action: {action}")


def setup_lines(geo: LabelGeometry, *, post: PostAction = "keep") -> list[str]:
    if geo.width_mm <= 0 or geo.height_mm <= 0:
        raise ValueError("label width/height must be > 0 (detect media or pass --width/--height)")
    # TSC/Xprinter examples use "SIZE 100 mm,100 mm" (no space after comma).
    w = round(float(geo.width_mm), 2)
    h = round(float(geo.height_mm), 2)
    gap = round(float(geo.gap_mm), 2)
    gap_off = round(float(geo.gap_offset_mm), 2)
    lines = [
        f"SIZE {w:g} mm,{h:g} mm",
        f"GAP {gap:g} mm,{gap_off:g} mm",
    ]
    if geo.offset_mm is not None:
        lines.append(offset_line(geo.offset_mm))
    lines.extend(post_action_lines(post))
    lines.extend(
        [
            f"DIRECTION {geo.direction},0",
            f"REFERENCE {geo.reference_x},{geo.reference_y}",
            f"DENSITY {geo.density}",
            f"SPEED {geo.speed}",
            "CLS",
        ]
    )
    return lines


def text(
    x: int,
    y: int,
    content: str,
    *,
    font: str = "0",
    rotation: int = 0,
    xmul: int = 1,
    ymul: int = 1,
) -> str:
    safe = content.replace('"', "'")
    return f'TEXT {x},{y},"{font}",{rotation},{xmul},{ymul},"{safe}"'


def bar(x: int, y: int, width: int, height: int) -> str:
    return f"BAR {x},{y},{width},{height}"


def print_copies(sets: int = 1, copies: int = 1) -> str:
    return f"PRINT {sets},{copies}"


def build_ruler_label(
    geo: LabelGeometry,
    *,
    post: PostAction = "keep",
    title: str = "WIDTH RULER",
    extra_lines: Optional[list[str]] = None,
    dpi: int = DPI,
    copies: int = 1,
) -> str:
    lines = setup_lines(geo, post=post)
    lines.append(text(20, 20, title, font="0"))
    lines.append(
        text(
            20,
            50,
            f"SIZE {geo.width_mm:g}x{geo.height_mm:g}mm GAP {geo.gap_mm:g} post={post}",
            font="0",
        )
    )
    y = 80
    if extra_lines:
        for msg in extra_lines:
            lines.append(text(20, y, msg, font="0"))
            y += 28

    width_dots = mm_to_dots(geo.width_mm, dpi)
    ruler_y = max(y + 20, 140)
    lines.append(bar(0, ruler_y, width_dots, 2))
    mm = 0
    while mm <= int(geo.width_mm) + 0.1:
        x = mm_to_dots(mm, dpi)
        if x > width_dots:
            break
        tick_h = 40 if mm % 50 == 0 else 25
        lines.append(bar(x, ruler_y + 2, 2, tick_h))
        lines.append(text(x, ruler_y + 50, str(mm), font="0"))
        mm += 10

    lines.append(bar(0, ruler_y + 100, width_dots, 3))
    lines.append(
        text(
            20,
            ruler_y + 120,
            f"edge={geo.width_mm:g}mm / {width_dots}dots @{dpi}dpi",
            font="0",
        )
    )
    lines.append(print_copies(1, max(1, int(copies))))
    return crlf_join(lines)


def build_text_label(
    messages: list[str],
    geo: LabelGeometry,
    *,
    post: PostAction = "keep",
    copies: int = 1,
) -> str:
    lines = setup_lines(geo, post=post)
    y = 30
    for msg in messages:
        lines.append(text(30, y, msg, font="3"))
        y += 50
    lines.append(print_copies(1, max(1, int(copies))))
    return crlf_join(lines)


# ---------------------------------------------------------------------------
# Status probes
#
# IMPORTANT: On XP-T461E, probing unknown ~!X letters put the printer into
# "NOW IN DUMP MODE" and printed HEXDUMP label pages. Only send the allow-list
# below. Never sweep ~!A..~!Z.
# ---------------------------------------------------------------------------

SAFE_STATUS_QUERIES: dict[str, bytes] = {
    "model": b"~!T\r\n",  # XP-T461E
    "info": b"~!I\r\n",  # e.g. 850,001 (codepage/country style)
    "memory": b"~!A\r\n",  # DRAM:/FLASH:
    "fonts": b"~!F\r\n",  # TSS24.BF2 / TSS16.BF2
    "flag_c": b"~!C\r\n",  # observed "1"; meaning uncertain but did not dump
}


def _cr_fields(raw: bytes | str) -> list[str]:
    """Split CR-delimited printer replies; strip NULs / SUB (0x1a)."""
    if isinstance(raw, bytes):
        text = raw.decode("latin1", errors="replace")
    else:
        text = raw
    text = text.replace("\x00", "").replace("\x1a", "")
    parts = [p.strip() for p in text.replace("\n", "\r").split("\r")]
    return [p for p in parts if p]


def decode_status_query(name: str, raw: bytes | str) -> object:
    """Decode one allow-listed ~! reply into a JSON-friendly value.

    Raw replies often use bare ``\\r`` separators. Printing those on a terminal
    makes the cursor jump to column 0 and looks like fields are missing.
    """
    if isinstance(raw, bytes):
        if not raw:
            return None
        text = raw.decode("latin1", errors="replace")
    else:
        text = raw
        if not text:
            return None

    if name == "model":
        return text.strip("\r\n\x1a\x00 ")

    if name == "info":
        # Observed: "850,001" → code page / country-style pair (TSC convention).
        fields = _cr_fields(text)
        primary = fields[0] if fields else text.strip()
        parts = [p.strip() for p in primary.split(",")]
        out: dict = {"raw": primary}
        if len(parts) >= 1 and parts[0].isdigit():
            out["codepage"] = int(parts[0])
        if len(parts) >= 2 and parts[1].isdigit():
            out["country"] = int(parts[1])
        return out

    if name == "memory":
        # Observed: b'DRAM:128\\rFLASH:2631\\r'
        mem: dict[str, object] = {"raw_fields": _cr_fields(text)}
        for field in mem["raw_fields"]:  # type: ignore[union-attr]
            if ":" not in field:
                continue
            k, v = field.split(":", 1)
            k = k.strip().upper()
            v = v.strip()
            if v.isdigit():
                mem[k.lower()] = int(v)
            else:
                mem[k.lower()] = v
        return mem

    if name == "fonts":
        # Observed: b'TSS24.BF2\\rTSS16.BF2\\r\\x1a'
        return _cr_fields(text)

    if name == "flag_c":
        s = text.strip("\r\n\x1a\x00 ")
        if s.isdigit():
            return {"value": int(s), "meaning": "unknown (non-dump probe)"}
        return {"value": s, "meaning": "unknown"}

    return _cr_fields(text) or text.strip()
