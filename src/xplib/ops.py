# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""TSPL operation helpers mapped from the programming manuals."""

from __future__ import annotations

from typing import Optional

from . import tspl
from .device import PrinterDevice


def cmd_feed(device: PrinterDevice, *, mm: Optional[float] = None, dots: Optional[int] = None) -> None:
    device.send_lines([tspl.feed_line(mm=mm, dots=dots)], wait=0.2)


def cmd_backfeed(
    device: PrinterDevice, *, mm: Optional[float] = None, dots: Optional[int] = None
) -> None:
    device.send_lines([tspl.backfeed_line(mm=mm, dots=dots)], wait=0.2)


def cmd_formfeed(device: PrinterDevice) -> None:
    device.send_lines(["FORMFEED"], wait=0.2)


def cmd_home(device: PrinterDevice) -> None:
    device.send_lines(["HOME"], wait=0.2)


def cmd_sound(device: PrinterDevice, level: int = 2, interval: int = 100) -> None:
    device.send_lines([f"SOUND {level},{interval}"], wait=0.2)


def cmd_beep(device: PrinterDevice) -> None:
    device.send_lines(["BEEP"], wait=0.2)


def cmd_selftest(device: PrinterDevice, kind: str = "") -> None:
    # SELFTEST [PATTERN|ETHERNET|…] — bare SELFTEST on many firmwares
    line = "SELFTEST" if not kind else f"SELFTEST {kind.upper()}"
    device.send_lines([line], wait=0.5)


def cmd_set_head(device: PrinterDevice, on: bool) -> None:
    device.send_lines([f"SET HEAD {'ON' if on else 'OFF'}"], wait=0.3)


def cmd_set_reprint(device: PrinterDevice, on: bool) -> None:
    device.send_lines([f"SET REPRINT {'ON' if on else 'OFF'}"], wait=0.3)


def cmd_set_back(device: PrinterDevice, mode: str) -> None:
    m = mode.upper()
    if m not in ("ON", "OFF", "SUPRESS", "SUPPRESS"):
        raise ValueError("SET BACK needs ON|OFF|SUPRESS")
    if m == "SUPPRESS":
        m = "SUPRESS"
    device.send_lines([f"SET BACK {m}"], wait=0.3)


def cmd_partial_cutter(device: PrinterDevice, mode: str) -> None:
    m = mode.upper()
    if m in ("OFF", "BATCH") or m.isdigit():
        device.send_lines([f"SET PARTIAL_CUTTER {m}"], wait=0.3)
    else:
        raise ValueError("PARTIAL_CUTTER needs OFF|BATCH|<n>")


def cmd_speed(device: PrinterDevice, ips: float) -> None:
    device.send_lines([f"SPEED {ips:g}"], wait=0.3)


def cmd_density(device: PrinterDevice, level: int) -> None:
    device.send_lines([f"DENSITY {int(level)}"], wait=0.3)


def cmd_direction(device: PrinterDevice, direction: int, mirror: int = 0) -> None:
    device.send_lines([f"DIRECTION {int(direction)},{int(mirror)}"], wait=0.3)


def cmd_reference(device: PrinterDevice, x: int, y: int) -> None:
    device.send_lines([f"REFERENCE {int(x)},{int(y)}"], wait=0.3)


def cmd_shift(device: PrinterDevice, x: int, y: int) -> None:
    device.send_lines([f"SHIFT {int(x)},{int(y)}"], wait=0.3)


def cmd_codepage(device: PrinterDevice, name: str) -> None:
    device.send_lines([f"CODEPAGE {name}"], wait=0.3)


def cmd_limitfeed(device: PrinterDevice, mm: float) -> None:
    device.send_lines([f"LIMITFEED {mm:g} mm"], wait=0.3)


def cmd_offset(device: PrinterDevice, mm: float) -> None:
    device.send_lines([tspl.offset_line(mm)], wait=0.3)


def cmd_raw(device: PrinterDevice, text: str, *, wait: float = 0.5) -> bytes:
    if not text.endswith("\n"):
        text = text.rstrip("\r") + "\r\n"
    return device.transact(text, wait=wait)
