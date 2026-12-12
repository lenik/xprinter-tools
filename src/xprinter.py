#!/usr/bin/python3
# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""xprinter — multi-model Xprinter control CLI."""

from __future__ import annotations

import sys
from pathlib import Path


def _ensure_import_path() -> None:
    """Make `xplib` importable from a source/build tree; else use site-packages.

    Prefer the source tree over a sibling build/xplib copy so a stale
    meson builddir cannot shadow updated code. Packaged installs rely on
    dist-packages (shebang is /usr/bin/python3, not PATH ``env`` python).
    """
    here = Path(__file__).resolve().parent
    candidates = [
        here.parent / "src",  # build/xprinter → ../src
        here,  # src/xprinter.py
    ]
    for c in candidates:
        if (c / "xplib").is_dir():
            sys.path.insert(0, str(c))
            return


_ensure_import_path()

from xplib.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
