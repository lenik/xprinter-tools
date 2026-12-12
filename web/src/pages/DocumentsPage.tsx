import { CodeBlock, H1, H2, InlineCode, Note, P } from "../components/Doc";

export default function DocumentsPage() {
  return (
    <article>
      <H1>Print documents</H1>
      <P>
        Documents (txt / md / html / pdf / office) are converted to PDF, rasterized,
        then printed with the same BITMAP path as images. Markdown GFM task lists
        (<InlineCode>- [ ]</InlineCode> / <InlineCode>- [x]</InlineCode>) render as
        thermal-friendly checkboxes.
      </P>

      <H2>Single-label fit (default fit-count=1)</H2>
      <P>
        With <InlineCode>--scale fit</InlineCode>, HTML/Markdown is laid out on one
        tall PDF page (no WeasyPrint pagination into fake in-label tiles), cropped to
        ink, rotated onto the paper, then object-fit onto the label. Documents default
        to <InlineCode>contain</InlineCode> when <InlineCode>--fit</InlineCode> is
        omitted.
      </P>
      <CodeBlock>{`xprinter print --scale-up --scale fit demo/todo.md`}</CodeBlock>

      <H2>Multi-label</H2>
      <CodeBlock>{`xprinter print --scale fit-width --fit-count 2 --scale-up report.pdf
xprinter print --scale fit-height --fit-count 3 notes.md`}</CodeBlock>
      <Note>
        Without <InlineCode>--scale-up</InlineCode>, content never enlarges (factor ≤
        1) — useful to keep native document font size.
      </Note>

      <H2>Supported inputs</H2>
      <ul className="mb-4 list-disc space-y-1 pl-5 text-[15px]">
        <li>Text / Markdown / HTML → WeasyPrint PDF</li>
        <li>PDF → PyMuPDF rasters</li>
        <li>Office (doc/docx/odt/rtf) → LibreOffice → PDF</li>
      </ul>
    </article>
  );
}
