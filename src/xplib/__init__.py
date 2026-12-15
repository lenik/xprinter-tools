# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Xprinter multi-model control library."""

from __future__ import annotations

# Fallback when VERSION / package metadata are unavailable (kept in sync with VERSION).
__version__ = "0.3.0"


def __getattr__(name: str):  # pragma: no cover - thin re-export
    if name == "package_version":
        from .versioninfo import package_version

        return package_version
    raise AttributeError(f"module {__name__!r} has no attribute {name!r}")
