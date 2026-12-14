# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Local media/settings cache (XDG). Live printer wins when readable."""

from __future__ import annotations

import json
import os
import time
from pathlib import Path
from typing import Any, Optional


def cache_dir() -> Path:
    xdg = os.environ.get("XDG_CACHE_HOME")
    if xdg:
        root = Path(xdg)
    else:
        root = Path.home() / ".cache"
    d = root / "xprinter-tools"
    d.mkdir(parents=True, exist_ok=True)
    return d


def media_cache_path(*, serial: str = "", vid_pid: str = "", model: str = "") -> Path:
    key = serial or vid_pid or model or "default"
    safe = "".join(c if c.isalnum() or c in "-_." else "_" for c in key)
    return cache_dir() / f"media-{safe}.json"


def _read_media_json(path: Path) -> Optional[dict[str, Any]]:
    try:
        data = json.loads(path.read_text(encoding="utf-8"))
    except (OSError, json.JSONDecodeError):
        return None
    return data if isinstance(data, dict) else None


def load_media_cache(
    *, serial: str = "", vid_pid: str = "", model: str = ""
) -> Optional[dict[str, Any]]:
    path = media_cache_path(serial=serial, vid_pid=vid_pid, model=model)
    data = _read_media_json(path) if path.is_file() else None
    if data is not None:
        return data
    # Offline / --preview: serial unknown — use newest cache for this model.
    want = (model or "").strip().lower()
    if not want or serial or vid_pid:
        return None
    newest: Optional[dict[str, Any]] = None
    newest_at = ""
    for media_path in cache_dir().glob("media-*.json"):
        row = _read_media_json(media_path)
        if not row:
            continue
        if str(row.get("model") or "").strip().lower() != want:
            continue
        saved = str(row.get("saved_at") or "")
        mtime = f"{media_path.stat().st_mtime_ns:020d}"
        key = saved or mtime
        if key >= newest_at:
            newest_at = key
            newest = row
    return newest


def save_media_cache(
    media: dict[str, Any],
    *,
    serial: str = "",
    vid_pid: str = "",
    model: str = "",
    source: str = "",
) -> Path:
    """Persist trusted geometry for next-run defaults (not a substitute for live)."""
    payload = {
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "source": source,
        "serial": serial,
        "vid_pid": vid_pid,
        "model": model,
        "width_mm": media.get("width_mm"),
        "height_mm": media.get("height_mm"),
        "gap_mm": media.get("gap_mm"),
        "gap_offset_mm": media.get("gap_offset_mm"),
        "offset_mm": media.get("offset_mm"),
        "Paper Width": media.get("Paper Width"),
        "Paper Size": media.get("Paper Size"),
        "Gap Size": media.get("Gap Size"),
        "Offset": media.get("Offset"),
    }
    path = media_cache_path(serial=serial, vid_pid=vid_pid, model=model)
    path.write_text(json.dumps(payload, indent=2, ensure_ascii=False) + "\n", encoding="utf-8")
    return path


def cache_geometry(cache: dict[str, Any]) -> dict[str, Optional[float]]:
    def f(key: str) -> Optional[float]:
        v = cache.get(key)
        if v is None or v == "":
            return None
        try:
            return float(v)
        except (TypeError, ValueError):
            return None

    return {
        "width_mm": f("width_mm"),
        "height_mm": f("height_mm"),
        "gap_mm": f("gap_mm"),
        "gap_offset_mm": f("gap_offset_mm"),
        "offset_mm": f("offset_mm"),
    }


def last_model_path() -> Path:
    return cache_dir() / "last-model.json"


def save_last_model(model: str) -> Path:
    """Remember the model plugin last used successfully (for --preview offline)."""
    name = (model or "").strip().lower()
    path = last_model_path()
    if not name:
        return path
    payload = {
        "saved_at": time.strftime("%Y-%m-%dT%H:%M:%S%z"),
        "model": name,
    }
    path.write_text(json.dumps(payload, indent=2) + "\n", encoding="utf-8")
    return path


def load_last_model() -> Optional[str]:
    """Return last used model name, or newest media-*.json ``model`` field."""
    path = last_model_path()
    if path.is_file():
        try:
            data = json.loads(path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            data = None
        if isinstance(data, dict):
            name = str(data.get("model") or "").strip().lower()
            if name:
                return name

    newest_model: Optional[str] = None
    newest_at = ""
    for media_path in cache_dir().glob("media-*.json"):
        try:
            data = json.loads(media_path.read_text(encoding="utf-8"))
        except (OSError, json.JSONDecodeError):
            continue
        if not isinstance(data, dict):
            continue
        name = str(data.get("model") or "").strip().lower()
        if not name:
            continue
        saved = str(data.get("saved_at") or "")
        mtime = f"{media_path.stat().st_mtime_ns:020d}"
        key = saved or mtime
        if key >= newest_at:
            newest_at = key
            newest_model = name
    return newest_model
