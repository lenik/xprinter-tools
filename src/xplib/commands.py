# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""Global commands — implementations come from model plugins (SPI)."""

from __future__ import annotations

import argparse
import json
import sys
import textwrap

from . import tspl
from .device import discover_devices
from .format import format_status_report, print_tree
from .models.base import GlobalOptions, UnsupportedCommand
from .plugin import build_status_report, pick_device_and_model

COMMANDS = (
    "status",
    "list",
    "media",
    "cutter",
    "offset",
    "feed",
    "config",
    "device",
    "print",
    "raw",
    "query",
    "version",
)

_CUTTER_STATES = ["off", "on", "tear", "peel", "none", "cut", "batch", "cutter_off"]
_POST_CHOICES = ["keep", "none", "tear", "peel", "cut", "batch", "off", "on", "cutter_off"]


def _post_help_epilog() -> str:
    lines = ["Post-print / cutter modes (TSPL2 SET CUTTER / TEAR / PEEL):", ""]
    for key in (
        "keep",
        "cut",
        "on",
        "batch",
        "tear",
        "peel",
        "none",
        "off",
        "cutter_off",
    ):
        lines.append(f"  {key:11s}  {tspl.POST_ACTION_HELP[key]}")
    lines.append("")
    lines.append("Note: official TSPL uses SET CUTTER OFF|BATCH|<n>, not SET CUTTER ON.")
    return "\n".join(lines)


def add_command_parsers(sub: argparse._SubParsersAction) -> None:
    p = sub.add_parser("status", help="USB + model status fields (plugin SPI)")
    p.add_argument(
        "-q",
        "--quiet",
        action="store_true",
        help="exit 0 if a model is available, 1 if unavailable (no output)",
    )
    p.set_defaults(command="status")

    p = sub.add_parser(
        "list",
        help="List USB usblp devices",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """\
            Default: one line per device, TAB-separated props
            (lp_path, vid_pid, manufacturer, product, serial, busnum,
            devnum, ieee1284_id, cups_uri).

            Exit 1 when no matching device is found.
            """
        ),
    )
    fmt = p.add_mutually_exclusive_group()
    fmt.add_argument(
        "-j",
        "--json",
        action="store_true",
        dest="list_json",
        help="JSON array of device objects",
    )
    fmt.add_argument(
        "-l",
        "--jsonl",
        "--ndjson",
        action="store_true",
        dest="list_jsonl",
        help="one JSON object per record (JSONL / NDJSON)",
    )
    p.add_argument(
        "-0",
        dest="nul_delim",
        action="store_true",
        help="NUL-delimit records (like find -print0)",
    )
    p.set_defaults(command="list")

    p = sub.add_parser(
        "media",
        help="Detect/apply media (live printer + local cache defaults)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=textwrap.dedent(
            """\
            Topics:
              info|geom|width|height  Read live ALLCONFIG
              detect   GAPDETECT (polls ~5–8s; seeds from live/cache/--flags)
              apply    Write SIZE/GAP/OFFSET (live/cache/--flags)

            Geometry priority for print/apply: CLI > live trusted > cache.
            No built-in hardcoded label sizes.
            """
        ),
    )
    p.add_argument(
        "topic",
        nargs="?",
        default="info",
        choices=["info", "geom", "width", "height", "detect", "apply"],
        metavar="topic",
    )
    p.add_argument("--width", type=float, default=None)
    p.add_argument("--height", type=float, default=None)
    p.add_argument("--gap", type=float, default=None)
    p.add_argument("--gap-offset", type=float, default=None, dest="gap_offset")
    p.add_argument("--offset", type=float, default=None)
    p.set_defaults(command="media")

    p = sub.add_parser(
        "cutter",
        help="SET CUTTER / TEAR / PEEL",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=_post_help_epilog(),
    )
    p.add_argument("state", choices=_CUTTER_STATES, metavar="mode")
    p.set_defaults(command="cutter")

    p = sub.add_parser(
        "offset",
        help="Peel/cutter stop OFFSET (TSPL OFFSET)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog="Positive mm = later cut (more feed past gap). Negative = earlier.",
    )
    p.add_argument(
        "mm",
        nargs="?",
        type=float,
        default=None,
        help="Set OFFSET in mm; omit to read current",
    )
    p.set_defaults(command="offset")

    p = sub.add_parser("feed", help="FEED / BACKFEED / FORMFEED / HOME")
    p.add_argument("action", choices=["forward", "back", "form", "home"])
    p.add_argument("--mm", type=float, default=None)
    p.add_argument("--dots", type=int, default=None)
    p.set_defaults(command="feed")

    p = sub.add_parser("config", help="SPEED DENSITY DIRECTION REFERENCE SHIFT CODEPAGE…")
    p.add_argument(
        "topic",
        choices=["show", "speed", "density", "direction", "reference", "shift", "codepage", "limitfeed"],
    )
    p.add_argument("value", nargs="?", default=None, help="For speed/density/codepage/limitfeed")
    p.add_argument("--mirror", type=int, default=0, help="DIRECTION mirror bit")
    p.add_argument("-x", type=int, default=0, help="REFERENCE/SHIFT x")
    p.add_argument("-y", type=int, default=0, help="REFERENCE/SHIFT y")
    p.set_defaults(command="config")

    p = sub.add_parser("device", help="SELFTEST SOUND BEEP SET HEAD/REPRINT/BACK/PARTIAL_CUTTER")
    p.add_argument(
        "action",
        choices=["selftest", "sound", "beep", "head", "reprint", "back", "partial-cutter"],
    )
    p.add_argument("state", nargs="?", default=None, help="on/off or BACK/PARTIAL mode")
    p.add_argument("--kind", default="", help="SELFTEST kind")
    p.add_argument("--level", type=int, default=2)
    p.add_argument("--interval", type=int, default=100)
    p.set_defaults(command="device")

    p = sub.add_parser(
        "print",
        help="Print images/documents or a test label (TSPL BITMAP)",
        formatter_class=argparse.RawDescriptionHelpFormatter,
        epilog=_post_help_epilog()
        + textwrap.dedent(
            """

            Images / documents:
              xprinter print photo.png --fit contain --brightness 0.1
              xprinter print notes.md --scale fit
              xprinter print poster.png --scale fit-width --fit-count 3
              xprinter print report.pdf --scale fit-height --fit-count 2

            --scale none|fit|fit-width|fit-height
                 images default fit; docs default none
            --fit fill|cover|contain|none
                 object-fit on one label (alone ⇒ --scale fit;
                 default: cover for images, contain for documents)
            --fit-count min|normal|N   (each job = one full label / \"tile\")
                 min (default) → fewest pages with cross-axis fill ≥ --min-fill
                 normal        → full-bleed pagination (more pages, less waste)
                 N             → hard max / tile budget
                 fit           → pack along dominant axis after orientation match
                 fit-width     → scale to C·page_width → C×X labels
                 fit-height    → scale to C·page_height → Y×C labels
            --min-fill R       min cross-axis fill for fit-count=min (default 0.62)
            --min-font-size PT floor for scale-down (default 6); body CSS size
                               after scale must stay ≥ this
            --sans (default) / -T|--serif / -M|--monospace
                 which stack feeds the document body
            --font-sans / --font-serif / --font-mono
                 typeface stacks for sans / serif / code (i18n CJK by default)
            --font-family  extra fallback appended to sans/serif/mono
            --font-size / --font-weight / --line-height
                 (font-size: CSS length, default unit pt;
                  font-weight: light|regular|bold|… or 100..900)
            -m|--margin T[,R[,B[,L]]]      CSS margin (default: labelutils 1 mm)
            --preview [-o PREFIX]  PDF preview (temp+open, or prefix_N.pdf / dir/N.pdf)
            --scale-up         allow contain / fit-width / fit-height to enlarge
            Tone (images + docs): --brightness/--contrast/--exposure/--channel
            --image-type portrait|animal|food|landscape|product|scan|anime
                 picks dither+tone preset; histogram sets binarization waterline;
                 explicit --dither / tone / --threshold override the preset.
            contain/none center the BITMAP on the label when smaller.
            Auto -l/-p matching (and forced -l/-p) uses the label's long edge
            so long documents stay readable instead of a hairline on one page.
            Documents default portrait (rotated onto landscape paper).
            """
        ),
    )
    p.add_argument(
        "files",
        nargs="*",
        metavar="FILE",
        help="Image or document file(s); omit with --test",
    )
    p.add_argument("--test", action="store_true", help="Built-in test label")
    p.add_argument(
        "--preview",
        action="store_true",
        help="PDF preview; do not send to printer (opens viewer if -o omitted)",
    )
    p.add_argument(
        "-o",
        "--output",
        default=None,
        metavar="PREFIX",
        dest="output",
        help="With --preview: write prefix_N.pdf (or dir/N.pdf if PREFIX is a directory)",
    )
    p.add_argument(
        "-n",
        "--copies",
        type=int,
        default=1,
        metavar="NUM",
        help="Copies per label (PRINT 1,NUM)",
    )
    orient = p.add_mutually_exclusive_group()
    orient.add_argument(
        "-l",
        "--landscape",
        action="store_true",
        help="Force landscape content (rotate if needed)",
    )
    orient.add_argument(
        "-p",
        "--portrait",
        action="store_true",
        help="Force portrait content (rotate if needed)",
    )
    p.add_argument(
        "--scale",
        choices=["none", "fit", "fit-width", "fit-height"],
        default=None,
        help="Scale mode (default: fit for images, none for documents)",
    )
    p.add_argument(
        "--fit",
        nargs="?",
        const="cover",
        default=None,
        choices=["fill", "cover", "contain", "none"],
        help="Object-fit on one label (alone ⇒ --scale fit; default cover)",
    )
    p.add_argument(
        "--fit-count",
        default="min",
        metavar="C",
        dest="fit_count",
        help="min (default) | normal | N — page budget after orientation match",
    )
    p.add_argument(
        "--min-fill",
        type=float,
        default=None,
        metavar="R",
        dest="min_fill",
        help="Min cross-axis fill for --fit-count min (default 0.62)",
    )
    p.add_argument(
        "--min-font-size",
        default=None,
        metavar="SIZE",
        dest="min_font_size",
        help="Min effective body font after scale-down (CSS length; default unit pt, default 6)",
    )
    body_face = p.add_mutually_exclusive_group()
    body_face.add_argument(
        "--sans",
        action="store_const",
        const="sans",
        dest="font_body",
        help="Document body uses the sans stack (default)",
    )
    body_face.add_argument(
        "-T",
        "--serif",
        action="store_const",
        const="serif",
        dest="font_body",
        help="Document body uses the serif stack (霞鹜文楷 / Noto Serif CJK…)",
    )
    body_face.add_argument(
        "-M",
        "--monospace",
        action="store_const",
        const="mono",
        dest="font_body",
        help="Document body uses the monospace stack",
    )
    p.set_defaults(font_body="sans")
    p.add_argument(
        "--font-family",
        default=None,
        metavar="CSS",
        dest="font_family",
        help="Extra CSS font-family fallback appended to sans/serif/mono",
    )
    p.add_argument(
        "--font-sans",
        default=None,
        metavar="CSS",
        dest="font_sans",
        help="Sans stack (default: Noto/DejaVu/Liberation + CJK)",
    )
    p.add_argument(
        "--font-serif",
        default=None,
        metavar="CSS",
        dest="font_serif",
        help="Serif stack (default: LXGW WenKai / Noto Serif CJK…)",
    )
    p.add_argument(
        "--font-mono",
        default=None,
        metavar="CSS",
        dest="font_mono",
        help="Mono stack for code/pre (default: PT Mono / Fira Code)",
    )
    p.add_argument(
        "--font-size",
        default=None,
        metavar="SIZE",
        dest="font_size",
        help="Body font-size for md/txt (CSS length; default unit pt, default 11)",
    )
    p.add_argument(
        "--font-weight",
        default=None,
        metavar="WEIGHT",
        dest="font_weight",
        help=(
            "Body font-weight: light|regular|medium|bold|… or 100..900 "
            "(CSS; WeasyPrint/fontconfig pick the face)"
        ),
    )
    p.add_argument(
        "--line-height",
        type=float,
        default=None,
        metavar="N",
        dest="line_height",
        help="CSS line-height for md/txt (default 1.35)",
    )
    p.add_argument(
        "--scale-up",
        action="store_true",
        dest="scale_up",
        help="Allow contain / fit-width / fit-height to enlarge",
    )
    p.add_argument(
        "--image-type",
        dest="image_type",
        default=None,
        metavar="TYPE",
        choices=[
            "portrait",
            "animal",
            "food",
            "landscape",
            "product",
            "scan",
            "anime",
        ],
        help="Subject type → dither/tone preset: portrait|animal|food|"
        "landscape|product|scan|anime",
    )
    p.add_argument(
        "--dither",
        choices=[
            "none",
            "threshold",
            "floyd",
            "ordered",
            "bluenoise",
            "atkinson",
            "jarvis",
            "stucki",
            "ostromoukhov",
            "zhoufang",
            "structure",
        ],
        default=None,
        help="Raster dither (default: floyd, or from --image-type)",
    )
    p.add_argument(
        "--threshold",
        type=int,
        default=None,
        help="Base waterline 0–255 (default 128 or preset); locks auto histogram shift",
    )
    p.add_argument(
        "--brightness",
        type=float,
        default=None,
        metavar="VAL",
        help="Image brightness -1.0..1.0 (default 0 or image-type preset)",
    )
    p.add_argument(
        "--contrast",
        type=float,
        default=None,
        metavar="VAL",
        help="Image contrast -1.0..1.0 (default 0 or image-type preset)",
    )
    p.add_argument(
        "--exposure",
        type=float,
        default=None,
        metavar="VAL",
        help="Image exposure -1.0..1.0 EV-like (default 0 or preset)",
    )
    p.add_argument(
        "--channel",
        choices=["r", "g", "b", "c", "m", "y", "k", "h", "s", "v"],
        default=None,
        help="Image channel before dither (default: v or image-type preset)",
    )
    p.add_argument(
        "-m",
        "--margin",
        default=None,
        metavar="T[,R[,B[,L]]]",
        help=(
            "CSS margin shorthand T[,R[,B[,L]]] (units: mm/cm/in/pt/px/em/%%; "
            "default unit mm). Omit for labelutils default (1 mm)"
        ),
    )
    p.add_argument("--width", type=float, default=None)
    p.add_argument("--height", type=float, default=None)
    p.add_argument("--gap", type=float, default=None)
    p.add_argument("--offset", type=float, default=None)
    p.add_argument("--post", choices=_POST_CHOICES, default="keep")
    p.add_argument("--ruler", action="store_true")
    p.set_defaults(command="print")

    p = sub.add_parser("raw", help="Send raw TSPL (stdin / --file / --command)")
    p.add_argument("-f", "--file", default=None)
    p.add_argument("-c", "--command", default=None)
    p.add_argument("--wait", type=float, default=1.0)
    p.set_defaults(command="raw")

    p = sub.add_parser("query", help="Dump ALLCONFIG or local media cache")
    p.add_argument("what", choices=["allconfig", "cache"])
    p.set_defaults(command="query")

    p = sub.add_parser(
        "version",
        help="Show xprinter and component versions (labelutils, Pillow, …)",
    )
    p.set_defaults(command="version")


def _resolve(g: GlobalOptions) -> tuple:
    return pick_device_and_model(g)


def run_status(g: GlobalOptions, args: argparse.Namespace) -> int:
    if getattr(args, "quiet", False):
        try:
            _resolve(g)
        except LookupError:
            return 1
        return 0

    info, plugin = _resolve(g)
    report = build_status_report(g, info, plugin)
    data = report.as_dict()
    if g.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        format_status_report(data)
    return 0


def _emit_records(records: list[str], *, nul: bool) -> None:
    if nul:
        for rec in records:
            sys.stdout.write(rec)
            sys.stdout.write("\0")
    else:
        for rec in records:
            print(rec)


def run_list(g: GlobalOptions, args: argparse.Namespace) -> int:
    devices = discover_devices(vid=g.vid, pid=g.pid)
    if g.device:
        devices = [d for d in devices if d.lp_path == g.device]

    want_json = bool(getattr(args, "list_json", False) or g.json)
    want_jsonl = bool(getattr(args, "list_jsonl", False))
    nul = bool(getattr(args, "nul_delim", False))

    if want_json and want_jsonl:
        # mutually exclusive in argparse; belt-and-suspenders
        want_jsonl = False

    props = [d.list_props() for d in devices]
    if want_json:
        text = json.dumps(props, indent=2, ensure_ascii=False)
        if nul:
            sys.stdout.write(text)
            sys.stdout.write("\0")
        else:
            print(text)
    elif want_jsonl:
        _emit_records(
            [json.dumps(p, ensure_ascii=False, separators=(",", ":")) for p in props],
            nul=nul,
        )
    else:
        _emit_records([d.tsv_line() for d in devices], nul=nul)

    return 0 if devices else 1


def run_media(g: GlobalOptions, args: argparse.Namespace) -> int:
    info, plugin = _resolve(g)
    data = plugin.media(g, args, info)
    if g.json:
        print(json.dumps(data, indent=2, ensure_ascii=False))
    else:
        print_tree(data)
    return 0


def run_cutter(g: GlobalOptions, args: argparse.Namespace) -> int:
    info, plugin = _resolve(g)
    return plugin.cutter(g, args, info)


def run_print(g: GlobalOptions, args: argparse.Namespace) -> int:
    preview = bool(
        getattr(args, "preview", False) or getattr(args, "output", None)
    )
    try:
        info, plugin = pick_device_and_model(g, offline_ok=preview)
    except LookupError as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    if preview and info is None and not g.model:
        print(
            f"print --preview: no matching USB device; using model {plugin.name!r} "
            "(last-used / cache)",
            file=sys.stderr,
        )
    return plugin.print_job(g, args, info)


def run_offset(g: GlobalOptions, args: argparse.Namespace) -> int:
    info, plugin = _resolve(g)
    return plugin.offset_cmd(g, args, info)


def run_feed(g: GlobalOptions, args: argparse.Namespace) -> int:
    info, plugin = _resolve(g)
    return plugin.feed_cmd(g, args, info)


def run_config(g: GlobalOptions, args: argparse.Namespace) -> int:
    info, plugin = _resolve(g)
    return plugin.config_cmd(g, args, info)


def run_device(g: GlobalOptions, args: argparse.Namespace) -> int:
    info, plugin = _resolve(g)
    return plugin.device_cmd(g, args, info)


def run_raw(g: GlobalOptions, args: argparse.Namespace) -> int:
    info, plugin = _resolve(g)
    return plugin.raw_cmd(g, args, info)


def run_query(g: GlobalOptions, args: argparse.Namespace) -> int:
    info, plugin = _resolve(g)
    return plugin.query_cmd(g, args, info)


def run_version(g: GlobalOptions, args: argparse.Namespace) -> int:
    from .versioninfo import collect_version_info, format_version_text

    info = collect_version_info()
    if g.json:
        print(json.dumps(info, indent=2, ensure_ascii=False))
    else:
        sys.stdout.write(format_version_text(info))
    return 0


def dispatch(g: GlobalOptions, args: argparse.Namespace) -> int:
    cmd = getattr(args, "command", None)
    handlers = {
        "status": run_status,
        "list": run_list,
        "media": run_media,
        "cutter": run_cutter,
        "offset": run_offset,
        "feed": run_feed,
        "config": run_config,
        "device": run_device,
        "print": run_print,
        "raw": run_raw,
        "query": run_query,
        "version": run_version,
    }
    if cmd not in handlers:
        raise KeyError(f"unknown command {cmd!r}")
    return handlers[cmd](g, args)
