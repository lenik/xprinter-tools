# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

"""TSPL BITMAP backend for the labelutils raster pipeline."""

from __future__ import annotations

from typing import TYPE_CHECKING, Optional

from PIL import Image

from . import tspl

if TYPE_CHECKING:
    from labelutils import ImageRenderPlan


class TsplBackend:
    """labelutils ``RasterBackend`` emitting TSPL ``BITMAP`` label jobs."""

    dpi: int = tspl.DPI
    default_post: str = "keep"

    def mm_to_dots(self, mm: float, *, dpi: Optional[int] = None) -> int:
        return tspl.mm_to_dots(mm, dpi or self.dpi)

    def pack_1bit_rows(self, img: Image.Image) -> tuple[bytes, int, int]:
        """Pack '1' image to TSPL BITMAP bytes (MSB left).

        XP-T461E / usblp: a *cleared* bit burns black; a set bit stays white.
        Pillow mode ``1`` uses 0=black, 255=white. Unused padding bits in the last
        byte of each row must be white (set), or a black streak appears on the right.
        """
        if img.mode != "1":
            raise ValueError("pack_1bit_rows expects mode '1'")
        w, h = img.size
        width_bytes = (w + 7) // 8
        px = img.load()
        # 0xFF = all white (no burn), then clear bits for black pixels.
        out = bytearray([0xFF] * (width_bytes * h))
        for y in range(h):
            row = y * width_bytes
            for x in range(w):
                if px[x, y] == 0:
                    out[row + (x >> 3)] &= ~(0x80 >> (x & 7))
        return bytes(out), width_bytes, h

    def build_job(
        self,
        mono: Image.Image,
        geo: tspl.LabelGeometry,
        plan: "ImageRenderPlan",
        *,
        post: tspl.PostAction = "keep",
    ) -> bytes:
        data, width_bytes, height = self.pack_1bit_rows(mono)
        header = tspl.setup_lines(geo, post=post)
        # BITMAP x,y carry the centering offset (CLS = white).
        cmd = (
            f"BITMAP {plan.placed_x_dots},{plan.placed_y_dots},"
            f"{width_bytes},{height},0,"
        ).encode("ascii")
        tail = ("\r\n" + tspl.print_copies(1, plan.copies) + "\r\n").encode("ascii")
        body = tspl.crlf_join(header).encode("ascii")
        return body + cmd + data + tail


BACKEND = TsplBackend()
