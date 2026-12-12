# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

from __future__ import annotations

import unittest

from xplib import tspl


class DecodeStatusTests(unittest.TestCase):
    def test_memory_cr_fields(self) -> None:
        raw = b"DRAM:128\rFLASH:2631\r"
        decoded = tspl.decode_status_query("memory", raw)
        self.assertEqual(decoded["dram"], 128)
        self.assertEqual(decoded["flash"], 2631)

    def test_fonts_list(self) -> None:
        raw = b"TSS24.BF2\rTSS16.BF2\r\x1a"
        decoded = tspl.decode_status_query("fonts", raw)
        self.assertEqual(decoded, ["TSS24.BF2", "TSS16.BF2"])

    def test_info_codepage(self) -> None:
        decoded = tspl.decode_status_query("info", b"850,001")
        self.assertEqual(decoded["codepage"], 850)
        self.assertEqual(decoded["country"], 1)

    def test_model_plain(self) -> None:
        self.assertEqual(tspl.decode_status_query("model", b"XP-T461E"), "XP-T461E")


if __name__ == "__main__":
    unittest.main()
