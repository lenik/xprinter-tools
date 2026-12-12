# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Human-readable formatting (avoid raw \\r clobbering the terminal)."""

from __future__ import annotations

from typing import Any


def print_tree(data: Any, *, indent: int = 0, label: str | None = None) -> None:
    pad = "  " * indent
    if label is not None:
        if isinstance(data, (dict, list)):
            print(f"{pad}{label}:")
            print_tree(data, indent=indent + 1)
        else:
            print(f"{pad}{label}: {_scalar(data)}")
        return

    if isinstance(data, dict):
        for k, v in data.items():
            print_tree(v, indent=indent, label=str(k))
        return
    if isinstance(data, list):
        for item in data:
            if isinstance(item, (dict, list)):
                print(f"{pad}-")
                print_tree(item, indent=indent + 1)
            else:
                print(f"{pad}- {_scalar(item)}")
        return
    print(f"{pad}{_scalar(data)}")


def _scalar(v: Any) -> str:
    if v is None:
        return "—"
    if isinstance(v, bool):
        return "true" if v else "false"
    return str(v)


def format_status_report(data: dict[str, Any]) -> None:
    """Pretty-print status with usb / tspl sections (decoded, no raw CR)."""
    print(f"model: {_scalar(data.get('model'))}")

    # DPI may be a scalar or {head, tspl} — surface next to model.
    dpi = None
    for section in (data.get("tspl"), data.get("status"), data):
        if isinstance(section, dict) and section.get("dpi") is not None:
            dpi = section.get("dpi")
            break
    if isinstance(dpi, dict):
        head = dpi.get("head")
        tspl_dpi = dpi.get("tspl")
        print(f"dpi: head={_scalar(head)} tspl={_scalar(tspl_dpi)}")
    elif dpi is not None:
        print(f"dpi: {_scalar(dpi)}")

    usb = data.get("usb") or data.get("device")
    if isinstance(usb, dict):
        print("usb:")
        print_tree(usb, indent=1)

    tspl = data.get("tspl")
    if isinstance(tspl, dict) and tspl:
        print("tspl:")
        print_tree(tspl, indent=1)

    warnings = data.get("warnings")
    if warnings:
        print("warnings:")
        for w in warnings:
            print(f"  - {w}")
