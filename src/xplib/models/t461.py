# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""XP-T461B / XP-T461E model plugin."""

from __future__ import annotations

import argparse
import sys
import time
from pathlib import Path
from typing import Any, Optional

from .. import allconfig, cache, ops, tspl
from ..device import DeviceInfo, PrinterDevice
from ..plugin import ModelPlugin, StatusItem, register
from .base import GlobalOptions

T461_VID = 0x2D37
T461_PID = 0x1C45
MAX_PRINT_WIDTH_MM = allconfig.PRINT_HEAD_MAX_MM
MEDIA_WIDTH_MIN_MM = 25.4
MEDIA_WIDTH_MAX_MM = allconfig.GUIDE_WIDTH_MAX_MM


@register
class T461Plugin(ModelPlugin):
    name = "t461"
    description = "Xprinter XP-T461B / XP-T461E (TSPL/EZD, 203dpi)"
    supported_commands = frozenset(
        {
            "status",
            "media",
            "cutter",
            "print",
            "offset",
            "feed",
            "config",
            "device",
            "raw",
            "query",
        }
    )

    def _cache_ids(self, info: Optional[DeviceInfo]) -> dict[str, str]:
        return {
            "serial": (info.serial if info else "") or "",
            "vid_pid": (info.vid_pid if info else "") or "",
            "model": self.name,
        }

    def _save_cache(
        self, media: dict[str, Any], info: Optional[DeviceInfo], source: str
    ) -> Optional[str]:
        if not media.get("usable_for_print"):
            # Still cache explicit applied sizes if width/height present
            if media.get("width_mm") is None or media.get("height_mm") is None:
                return None
        ids = self._cache_ids(info)
        path = cache.save_media_cache(media, source=source, **ids)
        cache.save_recent(model=self.name, serial=ids.get("serial") or "")
        return str(path)

    def match_score(self, info: DeviceInfo) -> float:
        score = 0.0
        if info.vid == T461_VID:
            score += 10.0
        if info.pid == T461_PID:
            score += 50.0
        prod = (info.product or "").upper()
        ieee = (info.ieee1284_id or "").upper()
        if "T461" in prod or "T461" in ieee:
            score += 40.0
        if "XPRINTER" in (info.manufacturer or "").upper():
            score += 5.0
        return score

    def contribute_status(
        self,
        g: GlobalOptions,
        info: Optional[DeviceInfo],
        device: PrinterDevice,
    ) -> list[StatusItem]:
        items: list[StatusItem] = [
            StatusItem(
                key="dpi",
                value={
                    "head": tspl.HEAD_DPI,
                    "tspl": tspl.DPI,
                },
                source="t461",
                note="head=physical; tspl=BITMAP/SIZE coordinate dots (ALLCONFIG scale)",
            ),
        ]
        with device:
            for key, cmd in tspl.SAFE_STATUS_QUERIES.items():
                raw = device.transact(cmd, wait=1.2)
                decoded = tspl.decode_status_query(key, raw)
                items.append(
                    StatusItem(
                        key=key,
                        value=decoded,
                        source="t461/tspl",
                        note="" if decoded is not None else "no reply",
                    )
                )
            try:
                cfg = allconfig.read_allconfig(device, wait=4.0)
                media = allconfig.media_from_allconfig(cfg, dpi=tspl.DPI)
                items.append(
                    StatusItem(
                        key="media",
                        value={
                            "Paper Width": media["Paper Width"],
                            "Paper Size": media["Paper Size"],
                            "Gap Size": media["Gap Size"],
                            "Offset": media["Offset"],
                            "width_mm": media["width_mm"],
                            "height_mm": media["height_mm"],
                            "gap_mm": media["gap_mm"],
                            "offset_mm": media["offset_mm"],
                            "usable_for_print": media["usable_for_print"],
                            "warnings": media["warnings"],
                            "sensor_mode": media["sensor_mode"],
                            "print_out": media["print_out"],
                        },
                        source="t461/allconfig",
                    )
                )
            except OSError as e:
                items.append(
                    StatusItem(
                        key="media",
                        value=None,
                        source="t461/allconfig",
                        note=str(e),
                    )
                )
        return items

    def _read_media(self, g: GlobalOptions, info: Optional[DeviceInfo]) -> dict[str, Any]:
        device = self.open_device(g, info)
        with device:
            cfg = allconfig.read_allconfig(device)
        media = allconfig.media_from_allconfig(cfg, dpi=tspl.DPI)
        return {
            "model": self.name,
            "dpi": tspl.DPI,
            "print_head": {
                "max_print_width_mm": MAX_PRINT_WIDTH_MM,
                "source": "datasheet",
            },
            "media_guides": {
                "width_range_mm": [MEDIA_WIDTH_MIN_MM, MEDIA_WIDTH_MAX_MM],
                "source": "datasheet",
                "hint": (
                    "Close side guides onto the single-column stock so "
                    "ALLCONFIG Paper Width ≈ label width (not guide max)."
                ),
            },
            "installed": media,
            "firmware_identity": {
                "product": cfg.get("XP-T461E") or cfg.get("Host Name"),
                "version_line": next(
                    (f"{k}: {v}" for k, v in cfg.items() if "Version" in k),
                    None,
                ),
            },
        }

    def media(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> dict[str, Any]:
        topic = args.topic
        if topic == "detect":
            return self._media_detect(g, args, info)

        if topic == "apply":
            return self._media_apply(g, args, info)

        data = self._read_media(g, info)
        inst = data["installed"]
        if topic == "info":
            return data
        if topic == "geom":
            return {
                "model": self.name,
                "dpi": tspl.DPI,
                "Paper Width": inst.get("Paper Width"),
                "Paper Size": inst.get("Paper Size"),
                "Gap Size": inst.get("Gap Size"),
                "Gap Offset": inst.get("Gap Offset"),
                "Offset": inst.get("Offset"),
                "width_mm": inst.get("width_mm"),
                "height_mm": inst.get("height_mm"),
                "gap_mm": inst.get("gap_mm"),
                "offset_mm": inst.get("offset_mm"),
                "usable_for_print": inst.get("usable_for_print"),
                "warnings": inst.get("warnings"),
                "sensor_mode": inst.get("sensor_mode"),
                "print_out": inst.get("print_out"),
                "note": inst.get("note"),
            }
        if topic == "width":
            return {
                "model": self.name,
                "Paper Width": inst.get("Paper Width"),
                "width_mm": inst.get("width_mm"),
                "print_max_width_mm": MAX_PRINT_WIDTH_MM,
                "guide_max_width": inst.get("guide_max_width"),
                "warnings": inst.get("warnings"),
                "note": inst.get("note"),
            }
        if topic == "height":
            return {
                "model": self.name,
                "Paper Size": inst.get("Paper Size"),
                "Gap Size": inst.get("Gap Size"),
                "height_mm": inst.get("height_mm"),
                "gap_mm": inst.get("gap_mm"),
                "warnings": inst.get("warnings"),
                "note": (
                    "Paper Size is gap-to-gap pitch along feed (300dpi-dot units). "
                    "Landscape single-column: short side along feed."
                ),
            }
        raise ValueError(f"unknown media topic {topic!r}")

    def _media_detect(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> dict[str, Any]:
        """Seed SIZE when known, then GAPDETECT; poll ALLCONFIG (no 25s blind wait)."""
        import time

        device = self.open_device(g, info)
        cached = cache.load_media_cache(**self._cache_ids(info))
        cgeo = cache.cache_geometry(cached) if cached else {}

        with device:
            t0 = time.time()
            print("media detect: reading ALLCONFIG…", file=sys.stderr)
            cfg0 = allconfig.read_allconfig(device, wait=2.5)
            media0 = allconfig.media_from_allconfig(cfg0, dpi=tspl.DPI)

            seed_w = args.width if args.width is not None else media0.get("width_mm")
            seed_h = args.height if args.height is not None else media0.get("height_mm")
            seed_g = args.gap if args.gap is not None else media0.get("gap_mm")
            if seed_w is None:
                seed_w = cgeo.get("width_mm")
            if seed_h is None:
                seed_h = cgeo.get("height_mm")
            if seed_g is None:
                seed_g = cgeo.get("gap_mm")

            seeded = None
            if seed_w and seed_h and seed_g is not None:
                print(
                    f"media detect: seeding SIZE {seed_w:g}x{seed_h:g} gap={seed_g:g}…",
                    file=sys.stderr,
                )
                allconfig.apply_size_gap(
                    device,
                    width_mm=float(seed_w),
                    height_mm=float(seed_h),
                    gap_mm=float(seed_g),
                    gap_offset_mm=float(
                        args.gap_offset
                        if args.gap_offset is not None
                        else (media0.get("gap_offset_mm") or cgeo.get("gap_offset_mm") or 0.0)
                    ),
                    offset_mm=(
                        float(args.offset)
                        if args.offset is not None
                        else media0.get("offset_mm")
                        if media0.get("offset_mm") is not None
                        else cgeo.get("offset_mm")
                    ),
                )
                seeded = {
                    "width_mm": float(seed_w),
                    "height_mm": float(seed_h),
                    "gap_mm": float(seed_g),
                }

            print("media detect: GAPDETECT (feeding)…", file=sys.stderr)
            allconfig.gapdetect(device)
            print("media detect: waiting for printer idle…", file=sys.stderr)
            cfg = allconfig.wait_after_gapdetect(device, timeout=12.0, poll=0.25)
            elapsed = time.time() - t0

        media = allconfig.media_from_allconfig(cfg, dpi=tspl.DPI)
        cache_path = self._save_cache(media, info, source="media detect")
        return {
            "model": self.name,
            "action": "SIZE seed (if known) + GAPDETECT + ALLCONFIG",
            "elapsed_s": round(elapsed, 2),
            "seeded": seeded,
            "cache": cache_path,
            "installed": media,
            "hint": (
                "Live values from printer. Cache updated for next-run defaults "
                "when live width is untrusted. Seed with --width/--height/--gap if needed."
            ),
        }

    def _media_apply(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> dict[str, Any]:
        """Write SIZE/GAP into the printer from explicit args or trusted detect."""
        device = self.open_device(g, info)
        width = args.width
        height = args.height
        gap = args.gap
        gap_offset = args.gap_offset
        offset = args.offset

        with device:
            cfg = allconfig.read_allconfig(device)
            media = allconfig.media_from_allconfig(cfg, dpi=tspl.DPI)

            cached = cache.load_media_cache(**self._cache_ids(info))
            cgeo = cache.cache_geometry(cached) if cached else {}

            if width is None:
                width = media.get("width_mm") or cgeo.get("width_mm")
            if height is None:
                height = media.get("height_mm") or cgeo.get("height_mm")
            if gap is None:
                gap = media.get("gap_mm") if media.get("gap_mm") is not None else cgeo.get("gap_mm")
            if gap_offset is None:
                gap_offset = media.get("gap_offset_mm") or cgeo.get("gap_offset_mm") or 0.0
            if offset is None:
                offset = media.get("offset_mm") if media.get("offset_mm") is not None else cgeo.get("offset_mm")

            if width is None or height is None:
                raise ValueError(
                    "media apply: need width+height from printer, cache, "
                    "or --width/--height (no built-in program defaults)"
                )
            if gap is None:
                raise ValueError(
                    "media apply: gap unknown — run `media detect` or pass --gap"
                )

            allconfig.apply_size_gap(
                device,
                width_mm=float(width),
                height_mm=float(height),
                gap_mm=float(gap),
                gap_offset_mm=float(gap_offset or 0.0),
                offset_mm=float(offset) if offset is not None else None,
            )
            cfg2 = allconfig.read_allconfig(device, wait=2.5)
            media2 = allconfig.media_from_allconfig(cfg2, dpi=tspl.DPI)

        applied = {
            "width_mm": float(width),
            "height_mm": float(height),
            "gap_mm": float(gap),
            "gap_offset_mm": float(gap_offset or 0.0),
            "offset_mm": float(offset) if offset is not None else None,
        }
        # Prefer applied SIZE as cache (ALLCONFIG Paper Width may lag)
        to_cache = dict(media2)
        to_cache.update(applied)
        to_cache["usable_for_print"] = True
        cache_path = self._save_cache(to_cache, info, source="media apply")
        return {
            "model": self.name,
            "action": "SIZE/GAP written to printer",
            "applied": applied,
            "cache": cache_path,
            "installed": media2,
        }

    def cutter(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> int:
        device = self.open_device(g, info)
        state = args.state
        action: tspl.PostAction
        if state == "cut":
            action = "cut"
        elif state == "on":
            action = "on"
        elif state in ("off", "cutter_off"):
            action = "cutter_off"
        elif state == "batch":
            action = "batch"
        elif state in ("tear", "peel", "none"):
            action = state  # type: ignore[assignment]
        else:
            raise ValueError(state)

        lines = tspl.post_action_lines(action)
        with device:
            if lines:
                device.send_lines(lines, wait=0.5)
            cfg = allconfig.read_allconfig(device, wait=3.0)
            media = allconfig.media_from_allconfig(cfg, dpi=tspl.DPI)
        print(f"applied: {', '.join(lines) if lines else '(none)'}")
        print(f"meaning: {tspl.POST_ACTION_HELP.get(action, '')}")
        print(f"printer Print Out: {cfg.get('Print Out', '?')}")
        print(f"printer Tear Mode: {cfg.get('Tear Mode', '?')}")
        print(f"printer Cutter Pieces: {cfg.get('Cutter Pieces', '?')}")
        if media.get("offset_mm") is not None:
            print(f"printer OFFSET: {media['offset_mm']:g} mm (ALLCONFIG Offset={cfg.get('Offset')})")
        return 0

    def _resolve_print_geometry(
        self,
        args: argparse.Namespace,
        media: dict[str, Any],
        info: Optional[DeviceInfo] = None,
    ) -> tspl.LabelGeometry:
        """CLI > live trusted ALLCONFIG > local cache. Never built-in sizes."""
        width = args.width
        height = args.height
        gap = args.gap
        offset = getattr(args, "offset", None)
        source = "cli"

        cached = cache.load_media_cache(**self._cache_ids(info))
        cgeo = cache.cache_geometry(cached) if cached else {}

        if width is None:
            width = media.get("width_mm")
            source = "printer" if width is not None else source
        if height is None:
            height = media.get("height_mm")
            source = "printer" if height is not None else source
        if gap is None:
            gap = media.get("gap_mm")
        if offset is None:
            offset = media.get("offset_mm")

        if width is None and cgeo.get("width_mm") is not None:
            width = cgeo["width_mm"]
            source = "cache"
        if height is None and cgeo.get("height_mm") is not None:
            height = cgeo["height_mm"]
            source = "cache"
        if gap is None and cgeo.get("gap_mm") is not None:
            gap = cgeo["gap_mm"]
        if offset is None and cgeo.get("offset_mm") is not None:
            offset = cgeo["offset_mm"]

        for w in media.get("warnings") or []:
            print(f"media warning: {w}", file=sys.stderr)

        if width is None or height is None:
            raise ValueError(
                "print: no label size from printer or cache (no built-in defaults). "
                "Run `xprinter media detect`, `media apply --width …`, "
                "or pass --width/--height/--gap."
            )
        if gap is None:
            raise ValueError(
                "print: gap unknown — run `media detect` or pass --gap"
            )
        print(f"geometry source: {source}", file=sys.stderr)

        width_f = float(width)
        height_f = float(height)
        if width_f > MAX_PRINT_WIDTH_MM:
            # Do not silently invent a size; only clamp burn width with notice.
            print(
                f"note: width {width_f:g}mm > print-head {MAX_PRINT_WIDTH_MM:g}mm; "
                f"SIZE will use {MAX_PRINT_WIDTH_MM:g}mm",
                file=sys.stderr,
            )
            width_f = MAX_PRINT_WIDTH_MM

        return tspl.LabelGeometry(
            width_mm=width_f,
            height_mm=height_f,
            gap_mm=float(gap),
            offset_mm=float(offset) if offset is not None else None,
        )

    def _test_messages(
        self,
        geo: tspl.LabelGeometry,
        post: tspl.PostAction,
        info: Optional[DeviceInfo],
    ) -> list[str]:
        messages = [
            "XP-T461 TEST",
            f"{geo.width_mm:g}x{geo.height_mm:g}mm gap={geo.gap_mm:g}",
            f"post={post}",
        ]
        if info and info.serial:
            messages.append(f"serial {info.serial}")
        if geo.offset_mm is not None:
            messages.append(f"offset={geo.offset_mm:g}mm")
        return messages

    def print_job(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> int:
        import labelutils

        from ..tspl_backend import BACKEND

        files = list(getattr(args, "files", None) or getattr(args, "images", None) or [])
        copies = max(1, int(getattr(args, "copies", 1) or 1))
        preview = bool(
            getattr(args, "preview", False) or getattr(args, "output", None)
        )

        if not files and not args.test and not preview:
            print(
                "print: pass FILE(s) (image/document), or --test / --preview",
                file=sys.stderr,
            )
            return 2
        if preview and not files and not args.test:
            args.test = True

        if getattr(args, "landscape", False):
            orientation: labelutils.OrientationName = "landscape"
        elif getattr(args, "portrait", False):
            orientation = "portrait"
        else:
            orientation = "auto"

        try:
            font_size_pt = labelutils.parse_length_pt(
                getattr(args, "font_size", None),
                default_unit="pt",
                default=labelutils.DEFAULT_DOC_BODY_FONT_PT,
            )
            assert font_size_pt is not None
            min_font_pt = labelutils.parse_length_pt(
                getattr(args, "min_font_size", None),
                default_unit="pt",
                default=labelutils.DEFAULT_MIN_FONT_PT,
                font_pt=font_size_pt,
            )
            assert min_font_pt is not None
            if min_font_pt <= 0:
                print("print: --min-font-size must be > 0", file=sys.stderr)
                return 2
            margin_text = getattr(args, "margin", None)
            # % margins resolve against --width when given; else after geo.
            margins = labelutils.MarginsMm.parse(
                margin_text,
                ref_mm=getattr(args, "width", None),
                font_pt=font_size_pt,
            )
        except ValueError as e:
            print(f"print: {e}", file=sys.stderr)
            return 2

        try:
            img_scale, img_fit = labelutils.resolve_scale_fit(
                scale=getattr(args, "scale", None),
                fit=getattr(args, "fit", None),
                scale_up=bool(getattr(args, "scale_up", False)),
                default_scale="fit",
            )
            # Docs: when --scale fit without --fit, use contain (full text on the
            # label). cover crops like a zoomed tile unless --fit cover is set.
            doc_fit_cli = getattr(args, "fit", None)
            doc_scale, doc_fit = labelutils.resolve_scale_fit(
                scale=getattr(args, "scale", None),
                fit=doc_fit_cli,
                scale_up=bool(getattr(args, "scale_up", False)),
                default_scale="none",
            )
            if (
                doc_fit_cli is None
                and doc_scale == "fit"
                and doc_fit == "cover"
            ):
                doc_fit = "contain"
            dither, threshold, adjust, image_type = labelutils.resolve_image_render(
                image_type=getattr(args, "image_type", None),
                dither=getattr(args, "dither", None),
                threshold=getattr(args, "threshold", None),
                brightness=getattr(args, "brightness", None),
                contrast=getattr(args, "contrast", None),
                exposure=getattr(args, "exposure", None),
                channel=getattr(args, "channel", None),
            )
            threshold_locked = getattr(args, "threshold", None) is not None
        except ValueError as e:
            print(f"print: {e}", file=sys.stderr)
            return 2

        post: tspl.PostAction = args.post
        media: dict[str, Any] = {}
        cfg2: dict[str, str] = {}
        try:
            fit_count = labelutils.parse_fit_count(
                getattr(args, "fit_count", None), default="min"
            )
        except ValueError as e:
            print(f"print: {e}", file=sys.stderr)
            return 2
        min_fill_arg = getattr(args, "min_fill", None)
        min_fill = (
            float(min_fill_arg)
            if min_fill_arg is not None
            else labelutils.DEFAULT_MIN_FILL
        )
        if not 0.0 < min_fill <= 1.0:
            print("print: --min-fill must be in (0, 1]", file=sys.stderr)
            return 2
        try:
            font_weight = labelutils.parse_font_weight(
                getattr(args, "font_weight", None)
            )
        except ValueError as e:
            print(f"print: --font-weight: {e}", file=sys.stderr)
            return 2
        fonts = labelutils.DocFonts(
            family=getattr(args, "font_family", None) or "",
            sans=getattr(args, "font_sans", None) or "",
            serif=getattr(args, "font_serif", None) or "",
            mono=getattr(args, "font_mono", None) or "",
            body=getattr(args, "font_body", None) or "sans",
            weight=font_weight,
            size_pt=font_size_pt,
            line_height=(
                float(getattr(args, "line_height"))
                if getattr(args, "line_height", None) is not None
                else 1.35
            ),
        ).clamp()

        def _resolve_margins(geo: tspl.LabelGeometry) -> labelutils.MarginsMm:
            """Re-resolve ``%`` margins against the label width (CSS)."""
            if not margin_text or "%" not in str(margin_text):
                return margins
            return labelutils.MarginsMm.parse(
                margin_text,
                ref_mm=geo.width_mm,
                font_pt=fonts.size_pt,
            )

        def _preview_jobs(
            jobs: list[tuple[bytes, labelutils.ImageRenderPlan]],
            *,
            geo: tspl.LabelGeometry,
            post: tspl.PostAction,
        ) -> int:
            print("print --preview (no print)")
            print(f"post: {post}")
            plans: list[labelutils.ImageRenderPlan] = []
            for _job, plan in jobs:
                print("---")
                for line in labelutils.plan_summary(
                    plan, size_label="label", raster_label="bitmap"
                ):
                    print(f"  {line}")
                plans.append(plan)
            written = labelutils.write_preview_pdfs(
                plans,
                output=getattr(args, "output", None),
                backend=BACKEND,
                open_viewer=getattr(args, "output", None) is None,
                temp_prefix="xprinter-preview-",
            )
            if not written:
                print(
                    "preview: no raster pages to export "
                    f"(label {geo.width_mm:g}x{geo.height_mm:g}mm)",
                    file=sys.stderr,
                )
            return 0

        def _geo_from_available() -> tspl.LabelGeometry:
            return self._resolve_print_geometry(args, media, info)

        def _render_jobs(
            geo: tspl.LabelGeometry,
            *,
            orient: labelutils.OrientationName,
        ) -> list[tuple[bytes, labelutils.ImageRenderPlan]]:
            images, docs, unknown = labelutils.classify_inputs(files)
            if unknown:
                raise ValueError(
                    "unsupported file type(s): " + ", ".join(str(u) for u in unknown)
                )
            jobs: list[tuple[bytes, labelutils.ImageRenderPlan]] = []
            page_margins = _resolve_margins(geo)
            # Images: auto rotates to match paper (portrait photo → landscape label).
            # Docs: auto ⇒ portrait layout; rotated onto landscape paper inside labelutils.
            if images:
                jobs.extend(
                    labelutils.render_images(
                        images,
                        geo,
                        orientation=orient,
                        dither=dither,
                        margins=page_margins,
                        threshold=threshold,
                        backend=BACKEND,
                        copies=copies,
                        post=post,
                        scale=img_scale,
                        fit=img_fit,
                        scale_up=bool(getattr(args, "scale_up", False)),
                        fit_count=fit_count,
                        min_fill=min_fill,
                        adjust=adjust,
                        auto_waterline=not threshold_locked,
                    )
                )
            for doc in docs:
                jobs.extend(
                    labelutils.render_document_pages(
                        doc,
                        geo,
                        scale=doc_scale,
                        fit=doc_fit,
                        fit_count=fit_count,
                        min_fill=min_fill,
                        min_font_pt=min_font_pt,
                        fonts=fonts,
                        orientation=orient,
                        dither=dither,
                        margins=page_margins,
                        threshold=threshold,
                        backend=BACKEND,
                        copies=copies,
                        post=post,
                        adjust=adjust,
                    )
                )
            return jobs

        # --preview never requires USB: optional live probe, else cache/CLI.
        if preview:
            media = {}
            if info is not None:
                try:
                    device = self.open_device(g, info)
                    with device:
                        media = allconfig.media_from_allconfig(
                            allconfig.read_allconfig(device, wait=2.0), dpi=tspl.DPI
                        )
                except (OSError, FileNotFoundError) as e:
                    print(
                        f"print --preview: printer unavailable ({e}); using cache/CLI",
                        file=sys.stderr,
                    )
                    media = {}
            try:
                geo = _geo_from_available()
            except ValueError as e:
                print(str(e), file=sys.stderr)
                return 2
            if files:
                try:
                    jobs = _render_jobs(geo, orient=orientation)
                except Exception as e:
                    print(f"print: {e}", file=sys.stderr)
                    return 2
                return _preview_jobs(jobs, geo=geo, post=post)
            messages = self._test_messages(geo, post, info)
            print("print --preview (no print)")
            print(
                f"media: {geo.width_mm:g}x{geo.height_mm:g}mm "
                f"gap={geo.gap_mm:g} offset={geo.offset_mm}"
            )
            print(f"post: {post}")
            print(f"copies: {copies}")
            print(f"orientation: {orientation}")
            print("text:")
            for line in messages:
                print(f"  {line}")
            if args.ruler:
                print("ruler: yes (mm ticks across width)")
            print(
                "preview: built-in test label has no raster PDF "
                "(pass an image/document FILE)",
                file=sys.stderr,
            )
            return 0

        device = self.open_device(g, info)
        with device:
            try:
                # One short probe; if printer is still busy printing, use cache.
                cfg = allconfig.read_allconfig(device, wait=1.2)
                media = allconfig.media_from_allconfig(cfg, dpi=tspl.DPI)
            except OSError as e:
                print(
                    f"print: live ALLCONFIG unavailable ({e}); using cache/CLI",
                    file=sys.stderr,
                )
                media = {}
            try:
                geo = self._resolve_print_geometry(args, media, info)
            except ValueError as e:
                print(str(e), file=sys.stderr)
                return 2

            if files:
                try:
                    jobs = _render_jobs(geo, orient=orientation)
                except Exception as e:
                    print(f"print: {e}", file=sys.stderr)
                    return 2

                print(
                    f"using media: {geo.width_mm:g}x{geo.height_mm:g}mm "
                    f"gap={geo.gap_mm:g} orient={orientation} copies={copies}",
                    file=sys.stderr,
                )
                for job, plan in jobs:
                    # BITMAP has no reply; printer stays busy while printing —
                    # do not wait on a read or require post-print ALLCONFIG.
                    device.drain(0.1)
                    wrote = device.write(job)
                    # Let usblp finish the URB before closing the fd.
                    time.sleep(0.15 if wrote < 4096 else min(1.5, 0.25 + wrote / 200_000))
                    print(
                        f"printed {plan.path} page {plan.page_index}/{plan.page_count} "
                        f"bitmap={plan.placed_w_dots}x{plan.placed_h_dots}dots "
                        f"at ({plan.placed_x_dots},{plan.placed_y_dots}) "
                        f"scale={plan.scale} fit={plan.fit} factor={plan.scale_factor:g} "
                        f"dither={plan.dither}"
                        + (f" type={image_type}" if image_type else "")
                        + (
                            f" tonality={plan.tonality}"
                            f" waterline={plan.waterline}"
                            if plan.tonality
                            else ""
                        )
                        + f" copies={plan.copies} "
                        f"({wrote} bytes)"
                    )
                cfg2 = {}
            else:
                messages = self._test_messages(geo, post, info)
                print(
                    f"using media: width={geo.width_mm:g} height={geo.height_mm:g} "
                    f"gap={geo.gap_mm:g} offset={geo.offset_mm} copies={copies}",
                    file=sys.stderr,
                )
                extras = [f"serial {info.serial}"] if info and info.serial else None
                if args.ruler:
                    job = tspl.build_ruler_label(
                        geo,
                        post=post,
                        title="XP-T461 TEST RULER",
                        extra_lines=extras,
                        copies=copies,
                    )
                else:
                    job = tspl.build_text_label(
                        messages, geo, post=post, copies=copies
                    )
                device.drain(0.1)
                device.write(
                    job if isinstance(job, (bytes, bytearray)) else job.encode("ascii")
                )
                kind = "ruler" if args.ruler else "text"
                print(
                    f"printed test ({kind}) {geo.width_mm:g}x{geo.height_mm:g}mm "
                    f"gap={geo.gap_mm:g} post={post} copies={copies}"
                )
                try:
                    cfg2 = allconfig.read_allconfig_retry(
                        device, timeout=3.0, poll=0.35, each_wait=0.8
                    )
                except OSError:
                    cfg2 = {}

        to_cache = {
            "width_mm": geo.width_mm,
            "height_mm": geo.height_mm,
            "gap_mm": geo.gap_mm,
            "offset_mm": geo.offset_mm,
            "usable_for_print": True,
        }
        self._save_cache(to_cache, info, source="print")
        if cfg2:
            print(f"printer Print Out: {cfg2.get('Print Out', '?')}")
        return 0

    def offset_cmd(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> int:
        device = self.open_device(g, info)
        with device:
            if args.mm is not None:
                ops.cmd_offset(device, float(args.mm))
            cfg = allconfig.read_allconfig(device, wait=2.5)
            media = allconfig.media_from_allconfig(cfg, dpi=tspl.DPI)
        print(f"Offset: {media.get('Offset')}")
        print(f"offset_mm: {media.get('offset_mm')}")
        print("note: positive OFFSET feeds farther past the gap (later cut); negative earlier")
        return 0

    def feed_cmd(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> int:
        device = self.open_device(g, info)
        action = args.action
        with device:
            if action == "forward":
                ops.cmd_feed(device, mm=args.mm, dots=args.dots)
            elif action == "back":
                ops.cmd_backfeed(device, mm=args.mm, dots=args.dots)
            elif action == "form":
                ops.cmd_formfeed(device)
            elif action == "home":
                ops.cmd_home(device)
            else:
                raise ValueError(action)
        print(f"feed {action} done")
        return 0

    def config_cmd(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> int:
        device = self.open_device(g, info)
        topic = args.topic
        with device:
            if topic == "show":
                cfg = allconfig.read_allconfig(device, wait=3.0)
                keys = [
                    "Density",
                    "Speed",
                    "Direction",
                    "Reference X",
                    "Reference Y",
                    "Shift X",
                    "Shift Y",
                    "Code Page",
                    "Country Code",
                    "Limit Feed",
                    "Offset",
                    "Print Out",
                    "Tear Mode",
                    "Cutter Pieces",
                    "Cutter Back",
                ]
                for k in keys:
                    if k in cfg:
                        print(f"{k}: {cfg[k]}")
                return 0
            if topic == "speed":
                ops.cmd_speed(device, float(args.value))
            elif topic == "density":
                ops.cmd_density(device, int(float(args.value)))
            elif topic == "direction":
                ops.cmd_direction(device, int(args.value), int(args.mirror or 0))
            elif topic == "reference":
                ops.cmd_reference(device, int(args.x), int(args.y))
            elif topic == "shift":
                ops.cmd_shift(device, int(args.x), int(args.y))
            elif topic == "codepage":
                ops.cmd_codepage(device, str(args.value))
            elif topic == "limitfeed":
                ops.cmd_limitfeed(device, float(args.value))
            else:
                raise ValueError(topic)
        print(f"config {topic} applied")
        return 0

    def device_cmd(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> int:
        device = self.open_device(g, info)
        action = args.action
        with device:
            if action == "selftest":
                ops.cmd_selftest(device, args.kind or "")
            elif action == "sound":
                ops.cmd_sound(device, int(args.level or 2), int(args.interval or 100))
            elif action == "beep":
                ops.cmd_beep(device)
            elif action == "head":
                ops.cmd_set_head(device, args.state == "on")
            elif action == "reprint":
                ops.cmd_set_reprint(device, args.state == "on")
            elif action == "back":
                ops.cmd_set_back(device, args.state)
            elif action == "partial-cutter":
                ops.cmd_partial_cutter(device, args.state)
            else:
                raise ValueError(action)
        print(f"device {action} done")
        return 0

    def raw_cmd(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> int:
        if args.file:
            text = Path(args.file).read_text(encoding="utf-8", errors="replace")
        elif args.command:
            text = args.command
        else:
            text = sys.stdin.read()
        device = self.open_device(g, info)
        with device:
            reply = ops.cmd_raw(device, text, wait=float(args.wait or 1.0))
        if reply:
            sys.stdout.buffer.write(reply)
            if not reply.endswith(b"\n"):
                sys.stdout.buffer.write(b"\n")
        return 0

    def query_cmd(
        self,
        g: GlobalOptions,
        args: argparse.Namespace,
        info: Optional[DeviceInfo],
    ) -> int:
        device = self.open_device(g, info)
        what = args.what
        with device:
            if what == "allconfig":
                cfg = allconfig.read_allconfig(device, wait=4.0)
                if g.json:
                    import json

                    print(json.dumps(cfg, indent=2, ensure_ascii=False))
                else:
                    for k, v in cfg.items():
                        print(f"{k}: {v}")
                return 0
            if what == "cache":
                data = cache.load_media_cache(**self._cache_ids(info))
                if not data:
                    print("no media cache", file=sys.stderr)
                    return 1
                from ..format import print_tree

                print_tree(data)
                return 0
            raise ValueError(what)
