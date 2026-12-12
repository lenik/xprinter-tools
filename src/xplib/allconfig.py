# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Parse TSPL ALLCONFIG dump (XP-T461E field units)."""

from __future__ import annotations

from typing import Any, Optional

from .device import PrinterDevice

# XP-T461E ALLCONFIG units (calibrated on device):
# - Paper Size / Gap Size / Gap Offset / Black Mark / Offset are stored as
#   ~300 dpi dots: mm = raw * 25.4 / 300.
#   Examples: Paper Size 750 → 63.5 mm; Gap 23.6 → 2.0 mm; Offset 17 → 1.44 mm.
# - Paper Width uses the same scale when large (1180 → 100.0 mm). Values < 200
#   after some SIZE jobs are already whole millimetres.
#
# Older assumption "tenths of a mm" made Paper Size 750 → 75 mm (looked like
# ~two pitches) and Paper Width 1180 → 118 mm (guide max) — both wrong.

DOTS_PER_MM_300 = 300.0 / 25.4  # ≈ 11.811
GUIDE_WIDTH_MAX_MM = 118.0
PRINT_HEAD_MAX_MM = 104.0


def parse_allconfig(text: str) -> dict[str, str]:
    cfg: dict[str, str] = {}
    for line in text.replace("\r", "\n").splitlines():
        if ":" not in line:
            continue
        key, val = line.split(":", 1)
        key = key.strip()
        if key:
            cfg[key] = val.strip()
    return cfg


def _f(cfg: dict[str, str], key: str) -> Optional[float]:
    raw = cfg.get(key)
    if raw is None or raw == "":
        return None
    try:
        return float(raw)
    except ValueError:
        return None


def dots300_to_mm(value: Optional[float]) -> Optional[float]:
    if value is None:
        return None
    return round(float(value) * 25.4 / 300.0, 3)


def mm_to_dots300(mm: float) -> float:
    return round(float(mm) * DOTS_PER_MM_300, 1)


def paper_width_to_mm(value: Optional[float]) -> Optional[float]:
    """Paper Width: 300dpi dots if >= 200, else already mm."""
    if value is None:
        return None
    if value >= 200:
        return dots300_to_mm(value)
    return round(float(value), 3)


def fmt_mm_raw(mm: Optional[float], raw: Optional[str]) -> str:
    """Human line: ``63.5mm (raw 750.0)``."""
    if mm is None and raw is None:
        return "—"
    if mm is None:
        return f"(raw {raw})"
    shown = f"{mm:.2f}".rstrip("0").rstrip(".")
    if raw is None or raw == "":
        return f"{shown}mm"
    return f"{shown}mm (raw {raw})"


def is_guide_max_width(
    width_mm: Optional[float], *, guide_max_mm: float = GUIDE_WIDTH_MAX_MM
) -> bool:
    if width_mm is None:
        return False
    return width_mm >= (guide_max_mm - 0.6)


def media_from_allconfig(
    cfg: dict[str, str],
    *,
    dpi: int = 300,
    guide_max_mm: float = GUIDE_WIDTH_MAX_MM,
    print_head_max_mm: float = PRINT_HEAD_MAX_MM,
) -> dict[str, Any]:
    """Derive media geometry from ALLCONFIG — no hardcoded label sizes."""
    paper_size_raw = _f(cfg, "Paper Size")
    gap_size_raw = _f(cfg, "Gap Size")
    gap_offset_raw = _f(cfg, "Gap Offset")
    paper_width_raw = _f(cfg, "Paper Width")
    offset_raw = _f(cfg, "Offset")

    height_mm = dots300_to_mm(paper_size_raw)
    gap_mm = dots300_to_mm(gap_size_raw)
    gap_offset_mm = dots300_to_mm(gap_offset_raw)
    width_mm = paper_width_to_mm(paper_width_raw)
    offset_mm = dots300_to_mm(offset_raw)

    warnings: list[str] = []
    guide_max = is_guide_max_width(width_mm, guide_max_mm=guide_max_mm)

    label_width_mm: Optional[float] = None
    if width_mm is None:
        warnings.append("Paper Width missing from ALLCONFIG")
    elif guide_max:
        warnings.append(
            f"Paper Width {width_mm:g} mm ≈ guide max ({guide_max_mm:g} mm) — "
            "not the label face. Close side guides onto the stock."
        )
    else:
        label_width_mm = width_mm
        if width_mm > print_head_max_mm:
            warnings.append(
                f"label width {width_mm:g} mm exceeds print-head max "
                f"{print_head_max_mm:g} mm"
            )

    label_height_mm = height_mm
    if height_mm is None or height_mm <= 0:
        warnings.append("Paper Size missing/invalid — run `media detect`")
        label_height_mm = None

    usable = label_width_mm is not None and label_height_mm is not None

    return {
        "sensor_mode": cfg.get("Sensor Mode"),
        "print_out": cfg.get("Print Out"),
        "tear_mode": cfg.get("Tear Mode"),
        "cutter_pieces": cfg.get("Cutter Pieces"),
        "density": cfg.get("Density"),
        "direction": cfg.get("Direction"),
        # Display-oriented fields (mm with raw in the same string)
        "Paper Size": fmt_mm_raw(height_mm, cfg.get("Paper Size")),
        "Gap Size": fmt_mm_raw(gap_mm, cfg.get("Gap Size")),
        "Gap Offset": fmt_mm_raw(gap_offset_mm, cfg.get("Gap Offset")),
        "Paper Width": fmt_mm_raw(width_mm, cfg.get("Paper Width")),
        "Offset": fmt_mm_raw(offset_mm, cfg.get("Offset")),
        "Black Mark Size": fmt_mm_raw(
            dots300_to_mm(_f(cfg, "Black Mark Size")),
            cfg.get("Black Mark Size"),
        ),
        "width_mm": label_width_mm,
        "paper_width_mm": width_mm,
        "height_mm": label_height_mm,
        "gap_mm": gap_mm,
        "gap_offset_mm": gap_offset_mm,
        "offset_mm": offset_mm,
        "guide_max_width": guide_max,
        "usable_for_print": usable,
        "warnings": warnings,
        "dpi": dpi,
        # "note": (
        #     "ALLCONFIG lengths are 300dpi-dot scaled (mm = raw×25.4/300). "
        #     "No program defaults. Close guides for width; `media detect` refreshes "
        #     "height/gap. Landscape: width across head, height along feed."
        # ),
    }


def read_allconfig(device: PrinterDevice, *, wait: float = 4.0) -> dict[str, str]:
    raw = device.transact("ALLCONFIG\r\n", wait=wait)
    text = raw.decode("latin1", errors="replace")
    if not text.strip():
        raise OSError("ALLCONFIG returned empty (is the printer online?)")
    return parse_allconfig(text)


def read_allconfig_retry(
    device: PrinterDevice,
    *,
    timeout: float = 15.0,
    poll: float = 0.4,
    each_wait: float = 1.0,
) -> dict[str, str]:
    """Poll ALLCONFIG until the printer answers (e.g. after a large BITMAP job)."""
    import time

    deadline = time.time() + timeout
    last_err: Optional[Exception] = None
    while time.time() < deadline:
        try:
            device.drain(0.05)
            device.write("ALLCONFIG\r\n")
            raw = device.read(timeout=each_wait)
            text = raw.decode("latin1", errors="replace")
            if "Paper Size" in text or (text.strip() and ":" in text):
                return parse_allconfig(text)
            last_err = OSError("ALLCONFIG returned empty")
        except OSError as e:
            last_err = e
        time.sleep(poll)
    if last_err:
        raise OSError(f"ALLCONFIG still empty after {timeout:g}s: {last_err}") from last_err
    raise OSError(f"ALLCONFIG still empty after {timeout:g}s")


def gapdetect(device: PrinterDevice, *, wait: float = 0.2) -> bytes:
    """Start TSPL GAPDETECT (feeds labels; usually no reply bytes).

    Do not block for the whole feed — poll ``read_allconfig`` / ``wait_after_gapdetect``.
    """
    device.drain(0.1)
    device.write("GAPDETECT\r\n")
    return device.read(timeout=wait)


def wait_after_gapdetect(
    device: PrinterDevice,
    *,
    timeout: float = 12.0,
    poll: float = 0.3,
    allconfig_wait: float = 0.9,
) -> dict[str, str]:
    """Poll ALLCONFIG until Paper Size is readable after GAPDETECT motion."""
    import time

    deadline = time.time() + timeout
    last_err: Optional[Exception] = None
    while time.time() < deadline:
        time.sleep(poll)
        try:
            device.drain(0.05)
            device.write("ALLCONFIG\r\n")
            raw = device.read(timeout=allconfig_wait)
            text = raw.decode("latin1", errors="replace")
            if "Paper Size" in text:
                return parse_allconfig(text)
        except OSError as e:
            last_err = e
            continue
    if last_err:
        raise OSError(f"GAPDETECT finished but ALLCONFIG failed: {last_err}") from last_err
    raise OSError(
        f"GAPDETECT: no ALLCONFIG within {timeout:g}s "
        "(printer still moving or offline?)"
    )


def apply_size_gap(
    device: PrinterDevice,
    *,
    width_mm: float,
    height_mm: float,
    gap_mm: float = 0.0,
    gap_offset_mm: float = 0.0,
    offset_mm: Optional[float] = None,
    wait: float = 0.5,
) -> bytes:
    """Write SIZE/GAP[/OFFSET] into printer memory (explicit values only)."""
    if width_mm <= 0 or height_mm <= 0:
        raise ValueError("width_mm and height_mm must be > 0")
    w = round(float(width_mm), 2)
    h = round(float(height_mm), 2)
    g = round(float(gap_mm), 2)
    go = round(float(gap_offset_mm), 2)
    lines = [
        f"SIZE {w:g} mm,{h:g} mm",
        f"GAP {g:g} mm,{go:g} mm",
    ]
    if offset_mm is not None:
        lines.append(f"OFFSET {round(float(offset_mm), 3):g} mm")
    return device.send_lines(lines, wait=wait)
