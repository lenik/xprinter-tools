import { CodeBlock, H1, H2, InlineCode, P } from "../components/Doc";

export default function FaqPage() {
  return (
    <article>
      <H1>FAQ</H1>

      <H2>Prints only use the left part of the label</H2>
      <P>
        Job coordinates must use 300 dpi (ALLCONFIG scale), not 203. Current{" "}
        <InlineCode>tspl.DPI</InlineCode> is 300. Rebuild/reinstall if you still
        see ~68% width fills.
      </P>

      <H2>Black streak on the right of the bitmap</H2>
      <P>
        Unused bits in the last byte of each BITMAP row must be white (set). The
        packer fills rows with <InlineCode>0xFF</InlineCode> then clears black
        pixels.
      </P>

      <H2>Portrait photo prints without rotation</H2>
      <P>
        <InlineCode>orientation=auto</InlineCode> rotates content to match paper.
        Use <InlineCode>-l</InlineCode> / <InlineCode>-p</InlineCode> to force.
      </P>

      <H2>Document looks like tiles inside one label</H2>
      <P>
        That was WeasyPrint paginating to label-sized pages, then stitching.{" "}
        <InlineCode>--scale fit</InlineCode> with fit-count=1 now uses one tall PDF
        page. Re-run with a current build.
      </P>

      <H2>Empty TSPL status / DUMP MODE</H2>
      <P>
        After HEXDUMP/DUMP MODE the printer may stop answering usblp reads.
        Power-cycle it. Do not probe unknown <InlineCode>~!X</InlineCode> letters.
      </P>

      <H2>Media width shows ~118 mm</H2>
      <P>
        That is usually guide-max / print-head max, not the label face. Close the
        side guides onto the stock and re-run <InlineCode>media detect</InlineCode>.
      </P>

      <H2>How do I refresh the dither gallery?</H2>
      <CodeBlock>{`cd web
npm run dither
npm run gen`}</CodeBlock>
    </article>
  );
}
