# Copyright (C) 2026 Lenik <xprinter-tools@bodz.net>
# SPDX-License-Identifier: AGPL-3.0-or-later

from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from xplib import docprint, imageprint, tspl

try:
    import weasyprint  # noqa: F401

    _HAS_WEASYPRINT = True
except ImportError:
    _HAS_WEASYPRINT = False

try:
    import fitz  # noqa: F401  — PyMuPDF

    _HAS_FITZ = True
except ImportError:
    _HAS_FITZ = False

try:
    import markdown  # noqa: F401

    _HAS_MARKDOWN = True
except ImportError:
    _HAS_MARKDOWN = False

# Doc→PDF→raster needs both WeasyPrint and PyMuPDF; either may be absent in CI.
_needs_doc_render = unittest.skipUnless(
    _HAS_WEASYPRINT and _HAS_FITZ,
    "weasyprint/pymupdf not installed",
)
_needs_markdown = unittest.skipUnless(
    _HAS_MARKDOWN, "python-markdown not installed"
)


class DocFontsTests(unittest.TestCase):
    def test_defaults_have_cjk_stacks(self) -> None:
        fonts = docprint.DocFonts()
        self.assertIn("Noto Sans CJK SC", fonts.sans)
        self.assertIn("Noto Serif CJK", fonts.serif)
        self.assertIn("Fira Code", fonts.mono)
        self.assertEqual(fonts.family, "")
        self.assertIn("Segoe UI", fonts.body_stack())

    def test_family_appended_as_fallback(self) -> None:
        fonts = docprint.DocFonts(
            family="Last Resort",
            sans="Foo Sans",
            serif="Foo Serif",
            mono="Foo Mono",
        ).clamp()
        self.assertEqual(fonts.body_stack(), "'Foo Sans', 'Last Resort'")
        self.assertEqual(fonts.serif_stack(), "'Foo Serif', 'Last Resort'")
        self.assertEqual(fonts.mono_stack(), "'Foo Mono', 'Last Resort'")

    def test_html_wrap_uses_stacks(self) -> None:
        html = docprint._html_wrap(
            "<p>x</p><blockquote>q</blockquote>",
            fonts=docprint.DocFonts(
                sans="Foo Sans",
                serif="Foo Serif",
                mono="Foo Mono",
                family="Fallback",
                size_pt=8,
                line_height=1.5,
            ),
        )
        self.assertIn("font-family:'Foo Sans', 'Fallback'", html)
        self.assertIn("font-family:'Foo Mono', 'Fallback'", html)
        self.assertIn("font-family:'Foo Serif', 'Fallback'", html)


class DocPrintTests(unittest.TestCase):
    @_needs_markdown
    def test_markdown_tasklist_checkboxes(self) -> None:
        html = docprint._md_to_html(
            "## T\n- [ ] open\n- [x] done\n- [X] DONE\n",
            "t",
        )
        self.assertEqual(html.count('<li class="task-list-item">'), 3)
        self.assertIn("task-list-indicator", html)
        self.assertEqual(html.count("checked/"), 2)  # input ... checked/>

    def test_classify(self) -> None:
        imgs, docs, unk = docprint.classify_inputs(
            ["a.png", "b.PDF", "c.md", "d.xyz"]
        )
        self.assertEqual([p.suffix.lower() for p in imgs], [".png"])
        self.assertEqual(sorted(p.suffix.lower() for p in docs), [".md", ".pdf"])
        self.assertEqual([p.suffix for p in unk], [".xyz"])

    @_needs_doc_render
    def test_txt_to_jobs_fit_one_page(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=63, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "note.txt"
            path.write_text("Hello xprinter\nLine 2\n" * 5, encoding="utf-8")
            jobs = docprint.render_document_pages(
                path,
                geo,
                scale="fit",
                fit="contain",
                scale_up=True,
                fit_count=1,
                dither="threshold",
                margins=imageprint.MarginsMm(2, 2, 2, 2),
            )
        self.assertEqual(len(jobs), 1)
        job, plan = jobs[0]
        self.assertIn(b"BITMAP ", job)
        self.assertEqual(plan.page_count, 1)
        self.assertEqual(plan.scale, "fit")

    @_needs_doc_render
    def test_md_check_pages(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=63, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "n.md"
            path.write_text("# Title\n\nHello **world**.\n", encoding="utf-8")
            jobs = docprint.render_document_pages(
                path, geo, scale="none", dither="floyd"
            )
        self.assertGreaterEqual(len(jobs), 1)
        self.assertIn(b"PRINT 1,1", jobs[0][0])

    @_needs_doc_render
    def test_md_fit_contain_enlarges(self) -> None:
        geo = tspl.LabelGeometry(width_mm=100, height_mm=63, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "n.md"
            path.write_text("# Hi\n\nshort note\n", encoding="utf-8")
            jobs = docprint.render_document_pages(
                path,
                geo,
                scale="fit",
                fit="contain",
                scale_up=True,
                fit_count=1,
                dither="threshold",
            )
        self.assertEqual(len(jobs), 1)
        _job, plan = jobs[0]
        self.assertEqual(plan.scale, "fit")
        self.assertGreater(plan.scale_factor, 1.0)

    @_needs_doc_render
    def test_md_fit_min_paginates_long_doc(self) -> None:
        """Default fit-count=min: long docs use several pages, not a hairline."""
        geo = tspl.LabelGeometry(width_mm=100, height_mm=63, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "n.md"
            path.write_text("# Hi\n\n" + ("line\n" * 40), encoding="utf-8")
            jobs = docprint.render_document_pages(
                path, geo, scale="fit", fit="contain", dither="threshold"
            )
        self.assertGreaterEqual(len(jobs), 2)
        self.assertEqual(jobs[0][1].page_count, len(jobs))

    @_needs_doc_render
    def test_fit_one_sheet_fills_width_not_tiles(self) -> None:
        """fit-count=1 must be one continuous sheet, not stitched page-columns."""
        geo = tspl.LabelGeometry(width_mm=96.859, height_mm=62.704, gap_mm=1.685)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "todo.md"
            path.write_text(
                "## Team Responsibilities\n\n"
                "### Frontend\n- [ ] a\n- [ ] b\n- [ ] c\n\n"
                "### Backend\n- [ ] d\n- [ ] e\n- [ ] f\n\n"
                "### QA\n- [ ] g\n- [ ] h\n- [ ] i\n",
                encoding="utf-8",
            )
            jobs = docprint.render_document_pages(
                path,
                geo,
                scale="fit",
                fit="contain",
                scale_up=True,
                fit_count=1,
                dither="threshold",
            )
        self.assertEqual(len(jobs), 1)
        _job, plan = jobs[0]
        label_w = tspl.mm_to_dots(geo.width_mm)
        # Single sheet after rotate+contain uses (near) full label width —
        # the old paginate+stitch bug produced a ~half-width portrait strip.
        self.assertGreaterEqual(plan.placed_w_dots, int(label_w * 0.85))
        self.assertEqual(plan.page_count, 1)

    @_needs_doc_render
    def test_fit_width_columns(self) -> None:
        geo = tspl.LabelGeometry(width_mm=50, height_mm=30, gap_mm=2)
        with tempfile.TemporaryDirectory() as td:
            path = Path(td) / "n.md"
            path.write_text("# Wide\n\n" + ("word " * 80) + "\n", encoding="utf-8")
            jobs = docprint.render_document_pages(
                path,
                geo,
                scale="fit-width",
                fit_count=2,
                dither="threshold",
                adjust=imageprint.ImageAdjust(contrast=0.1, channel="v"),
            )
        self.assertGreaterEqual(len(jobs), 2)  # C×X tiles, C=2
        self.assertEqual(jobs[0][1].scale, "fit-width")
        self.assertEqual(len(jobs) % 2, 0)  # columns=2 ⇒ even tile count
        self.assertEqual(jobs[0][1].channel, "v")
        self.assertAlmostEqual(jobs[0][1].contrast, 0.1)


if __name__ == "__main__":
    unittest.main()
