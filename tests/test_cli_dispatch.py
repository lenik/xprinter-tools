# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

from __future__ import annotations

import io
import json
import unittest
from contextlib import redirect_stderr, redirect_stdout
from unittest import mock

from xplib import allconfig, tspl
from xplib.cli import main
from xplib.device import DeviceInfo
from xplib.plugin import get_plugin, list_models, pick_device_and_model
from xplib.models.base import GlobalOptions


def _fake_t461_device() -> DeviceInfo:
    return DeviceInfo(
        lp_path="/dev/usb/lp0",
        sysfs="/sys/fake",
        vid=0x2D37,
        pid=0x1C45,
        manufacturer="Xprinter",
        product="XP-T461E",
        serial="TEST",
        ieee1284_id="MFG:Xprinter;CMD:EZD;MDL:XP-T461E;CLS:PRINTER;",
        busnum=1,
        devnum=1,
    )


# 300dpi-dot scaled: 100mm≈1181, 63mm≈744, 2mm≈23.6
_FAKE_ALLCONFIG = {
    "Paper Width": "1181",
    "Paper Size": "744.0",
    "Gap Size": "23.6",
    "Gap Offset": "0.0",
    "Sensor Mode": "GAP",
    "Print Out": "CUTTER",
    "Tear Mode": "OFF",
    "Cutter Pieces": "1",
    "Offset": "0",
}


class CliDispatchTests(unittest.TestCase):
    def test_models_registered_via_spi(self) -> None:
        self.assertIn("t461", list_models())
        self.assertNotIn("generic", list_models())

    def test_top_help(self) -> None:
        buf = io.StringIO()
        with redirect_stdout(buf):
            rc = main(["--help"])
        self.assertEqual(rc, 0)
        out = buf.getvalue()
        self.assertIn("--model", out)
        self.assertIn("auto-detect", out)
        self.assertIn("status", out)

    def test_media_help_not_swallowed(self) -> None:
        err = io.StringIO()
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = main(["media", "-h"])
        self.assertEqual(rc, 0)
        text = out.getvalue() + err.getvalue()
        self.assertTrue(
            "info" in text.lower() or "topic" in text.lower(),
            msg=text,
        )
        self.assertIn("detect", text.lower())
        self.assertNotIn("unsupported", text)

    def test_cutter_help_explains_modes(self) -> None:
        err = io.StringIO()
        out = io.StringIO()
        with redirect_stdout(out), redirect_stderr(err):
            rc = main(["cutter", "-h"])
        self.assertEqual(rc, 0)
        text = out.getvalue() + err.getvalue()
        self.assertIn("SET CUTTER", text)
        self.assertIn("BATCH", text)
        self.assertIn("every label", text.lower())

    def test_auto_detect_picks_t461(self) -> None:
        g = GlobalOptions()
        with mock.patch(
            "xplib.plugin.discover_devices", return_value=[_fake_t461_device()]
        ), mock.patch("xplib.cache.save_recent"):
            info, plugin = pick_device_and_model(g)
        self.assertEqual(plugin.name, "t461")
        self.assertEqual(info.product, "XP-T461E")

    def test_preview_offline_uses_last_model_when_usb_unmatched(self) -> None:
        """Aclas (or other) USB online must not block --preview for t461 cache."""
        foreign = DeviceInfo(
            lp_path="/dev/usb/lp0",
            sysfs="/sys/fake",
            vid=0x0483,
            pid=0x5840,
            manufacturer="Aclas",
            product="Aclas-Printer",
            serial="",
            ieee1284_id="",
            busnum=1,
            devnum=2,
        )
        g = GlobalOptions()
        with mock.patch(
            "xplib.plugin.discover_devices", return_value=[foreign]
        ), mock.patch(
            "xplib.cache.load_last_model", return_value="t461"
        ), mock.patch("xplib.cache.save_recent"), mock.patch(
            "xplib.cache.load_latest_recent", return_value=None
        ):
            with self.assertRaises(LookupError):
                pick_device_and_model(g)
            info, plugin = pick_device_and_model(g, offline_ok=True)
        self.assertIsNone(info)
        self.assertEqual(plugin.name, "t461")

    def test_status_quiet_available(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        with mock.patch(
            "xplib.plugin.discover_devices", return_value=[_fake_t461_device()]
        ):
            with redirect_stdout(out), redirect_stderr(err):
                rc = main(["status", "-q"])
        self.assertEqual(rc, 0)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")

    def test_status_quiet_unavailable(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        with mock.patch("xplib.plugin.discover_devices", return_value=[]):
            with redirect_stdout(out), redirect_stderr(err):
                rc = main(["status", "-q"])
        self.assertEqual(rc, 1)
        self.assertEqual(out.getvalue(), "")
        self.assertEqual(err.getvalue(), "")

    def test_list_tsv(self) -> None:
        out = io.StringIO()
        with mock.patch(
            "xplib.commands.discover_devices", return_value=[_fake_t461_device()]
        ):
            with redirect_stdout(out):
                rc = main(["list"])
        self.assertEqual(rc, 0)
        line = out.getvalue().rstrip("\n")
        cols = line.split("\t")
        self.assertEqual(cols[0], "/dev/usb/lp0")
        self.assertEqual(cols[1], "2d37:1c45")
        self.assertEqual(cols[2], "Xprinter")
        self.assertEqual(cols[3], "XP-T461E")
        self.assertEqual(cols[4], "TEST")

    def test_list_json(self) -> None:
        out = io.StringIO()
        with mock.patch(
            "xplib.commands.discover_devices", return_value=[_fake_t461_device()]
        ):
            with redirect_stdout(out):
                rc = main(["list", "-j"])
        self.assertEqual(rc, 0)
        data = json.loads(out.getvalue())
        self.assertEqual(len(data), 1)
        self.assertEqual(data[0]["lp_path"], "/dev/usb/lp0")
        self.assertEqual(data[0]["vid_pid"], "2d37:1c45")

    def test_list_jsonl_and_nul(self) -> None:
        out = io.StringIO()
        with mock.patch(
            "xplib.commands.discover_devices",
            return_value=[_fake_t461_device(), _fake_t461_device()],
        ):
            with redirect_stdout(out):
                rc = main(["list", "--jsonl", "-0"])
        self.assertEqual(rc, 0)
        parts = out.getvalue().split("\0")
        self.assertEqual(parts[-1], "")
        objs = [json.loads(p) for p in parts[:-1]]
        self.assertEqual(len(objs), 2)
        self.assertEqual(objs[0]["product"], "XP-T461E")

    def test_list_unavailable(self) -> None:
        out = io.StringIO()
        with mock.patch("xplib.commands.discover_devices", return_value=[]):
            with redirect_stdout(out):
                rc = main(["list", "-j"])
        self.assertEqual(rc, 1)
        self.assertEqual(out.getvalue().strip(), "[]")

    def test_positional_model_rejected(self) -> None:
        err = io.StringIO()
        with redirect_stderr(err):
            rc = main(["t461", "status"])
        self.assertEqual(rc, 2)
        self.assertIn("--model", err.getvalue())

    def test_media_width_from_allconfig(self) -> None:
        out = io.StringIO()
        plugin = get_plugin("t461")
        with mock.patch(
            "xplib.commands.pick_device_and_model",
            return_value=(_fake_t461_device(), plugin),
        ), mock.patch(
            "xplib.models.t461.allconfig.read_allconfig",
            return_value=_FAKE_ALLCONFIG,
        ), mock.patch.object(
            plugin, "open_device", return_value=mock.MagicMock()
        ):
            with redirect_stdout(out):
                rc = main(["media", "width"])
        self.assertEqual(rc, 0)
        text = out.getvalue()
        self.assertRegex(text, r"99\.9")
        self.assertIn("width_mm", text)
        self.assertIn("print_max_width_mm", text)
        self.assertIn("(raw 1181)", text)

    def test_dots300_units_match_label(self) -> None:
        media = allconfig.media_from_allconfig(
            {
                "Paper Width": "1180",
                "Paper Size": "750.0",
                "Gap Size": "23.6",
                "Offset": "17",
            }
        )
        self.assertAlmostEqual(media["paper_width_mm"], 99.9, places=1)
        self.assertAlmostEqual(media["height_mm"], 63.5, places=1)
        self.assertAlmostEqual(media["gap_mm"], 2.0, places=1)
        self.assertAlmostEqual(media["offset_mm"], 1.439, places=2)
        self.assertTrue(media["usable_for_print"])
        self.assertIn("63.5mm (raw 750.0)", media["Paper Size"])
        self.assertNotIn("raw", media)  # no nested raw dump

    def test_guide_max_width_not_usable(self) -> None:
        # 118mm at 300dpi dots ≈ 1394
        media = allconfig.media_from_allconfig(
            {
                "Paper Width": "1394",
                "Paper Size": "750.0",
                "Gap Size": "23.6",
                "Offset": "0",
            }
        )
        self.assertTrue(media["guide_max_width"])
        self.assertIsNone(media["width_mm"])
        self.assertFalse(media["usable_for_print"])

    def test_print_refuses_untrusted_media(self) -> None:
        err = io.StringIO()
        plugin = get_plugin("t461")
        fake_dev = mock.MagicMock()
        fake_dev.__enter__ = mock.Mock(return_value=fake_dev)
        fake_dev.__exit__ = mock.Mock(return_value=False)
        with mock.patch(
            "xplib.commands.pick_device_and_model",
            return_value=(_fake_t461_device(), plugin),
        ), mock.patch.object(plugin, "open_device", return_value=fake_dev), mock.patch(
            "xplib.models.t461.allconfig.read_allconfig",
            return_value={
                "Paper Width": "1394",
                "Paper Size": "750.0",
                "Gap Size": "23.6",
                "Offset": "0",
            },
        ):
            with redirect_stderr(err):
                rc = main(["print", "--test"])
        self.assertEqual(rc, 2)
        self.assertIn("no label size", err.getvalue())

    def test_print_preview_no_send(self) -> None:
        out = io.StringIO()
        err = io.StringIO()
        plugin = get_plugin("t461")
        fake_dev = mock.MagicMock()
        fake_dev.__enter__ = mock.Mock(return_value=fake_dev)
        fake_dev.__exit__ = mock.Mock(return_value=False)
        with mock.patch(
            "xplib.commands.pick_device_and_model",
            return_value=(_fake_t461_device(), plugin),
        ), mock.patch.object(plugin, "open_device", return_value=fake_dev), mock.patch(
            "xplib.models.t461.allconfig.read_allconfig",
            return_value=_FAKE_ALLCONFIG,
        ):
            with redirect_stdout(out), redirect_stderr(err):
                rc = main(["print", "--preview"])
        self.assertEqual(rc, 0)
        text = out.getvalue()
        self.assertIn("no print", text)
        self.assertIn("XP-T461 TEST", text)
        fake_dev.transact.assert_not_called()
        fake_dev.write.assert_not_called()

    def test_print_requires_test_flag(self) -> None:
        err = io.StringIO()
        with mock.patch(
            "xplib.commands.pick_device_and_model",
            return_value=(_fake_t461_device(), get_plugin("t461")),
        ):
            with redirect_stderr(err):
                rc = main(["print"])
        self.assertEqual(rc, 2)
        self.assertTrue(
            "--test" in err.getvalue() or "--preview" in err.getvalue(),
            msg=err.getvalue(),
        )

    def test_post_action_cut_uses_pieces_not_on(self) -> None:
        lines = tspl.post_action_lines("cut")
        self.assertIn("SET CUTTER 1", lines)
        self.assertNotIn("SET CUTTER ON", lines)

    def test_post_action_keep_is_empty(self) -> None:
        self.assertEqual(tspl.post_action_lines("keep"), [])

    def test_safe_queries_no_dump_letter(self) -> None:
        for name, cmd in tspl.SAFE_STATUS_QUERIES.items():
            self.assertNotEqual(cmd.strip(), b"~!D")
            self.assertNotIn(b"DUMP", cmd.upper())


if __name__ == "__main__":
    unittest.main()
