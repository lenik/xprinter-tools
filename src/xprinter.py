#!/usr/bin/python3
# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""xprinter — multi-model Xprinter control CLI."""

from __future__ import annotations

import sys
from pathlib import Path


def _ensure_import_path() -> None:
    """Make `xplib` (and workspace `labelutils`) importable from source/build.

    Prefer the source tree over a sibling build/xplib copy so a stale
    meson builddir cannot shadow updated code. When running from
    ``build/xprinter`` or ``src/xprinter.py``, also prefer
    ``../labelutils/src`` over a packaged python3-labelutils.
    Packaged installs rely on dist-packages (shebang is /usr/bin/python3).
    """
    here = Path(__file__).resolve().parent
    candidates = [
        here.parent / "src",  # build/xprinter → ../src
        here,  # src/xprinter.py
    ]
    src_dir: Path | None = None
    for c in candidates:
        if (c / "xplib").is_dir():
            src_dir = c
            break
    if src_dir is None:
        return

    # Workspace checkout: <workspace>/xprinter-tools/src + <workspace>/labelutils/src
    label_src = (src_dir.parent.parent / "labelutils" / "src").resolve()
    if (label_src / "labelutils").is_dir():
        sys.path.insert(0, str(label_src))
    sys.path.insert(0, str(src_dir))


_ensure_import_path()

from xplib.cli import main  # noqa: E402


if __name__ == "__main__":
    raise SystemExit(main())
