# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Import model plugins so they @register themselves."""

from __future__ import annotations

from . import t461 as t461  # noqa: F401
from ..plugin import get_plugin, list_models

__all__ = ["get_plugin", "list_models", "t461"]
