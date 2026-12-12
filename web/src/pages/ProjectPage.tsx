import { Link } from "react-router-dom";
import { CodeBlock, H1, H2, InlineCode, Note, P, Table } from "../components/Doc";
import cli from "../data/cli.json";

export default function ProjectPage() {
  return (
    <article>
      <H1>Project info</H1>
      <P>
        <InlineCode>xprinter-tools</InlineCode> is a CLI and Python library for
        controlling Xprinter thermal label printers (starting with XP-T461E) over
        USB usblp. Commands are global; model plugins implement the SPI.
      </P>

      <Table
        headers={["Field", "Value"]}
        rows={[
          ["Package", <InlineCode key="p">xprinter-tools</InlineCode>],
          ["Version", cli.version],
          ["License", "AGPL-3.0-or-later"],
          ["CLI", <InlineCode key="c">xprinter</InlineCode>],
          [
            "TSPL coordinate DPI",
            `${cli.dpi.tspl} (head ${cli.dpi.head})`,
          ],
          ["Primary model", "t461 (XP-T461E)"],
        ]}
      />

      <H2>Build</H2>
      <CodeBlock>{`meson setup build && ninja -C build
./build/xprinter --help`}</CodeBlock>

      <H2>Dev site</H2>
      <CodeBlock>{`cd web
npm install
npm run dither   # refresh dither contact sheets
npm run gen      # JSON from src/xplib
npm run dev`}</CodeBlock>
      <Note>
        Much of this site is generated from source (
        <InlineCode>imageprint.IMAGE_PRESETS</InlineCode>, fit-count matrix,
        argparse commands, dither fixtures).
      </Note>

      <H2>Browse</H2>
      <ul className="mb-4 list-disc space-y-1 pl-5 text-[15px]">
        <li>
          <Link to="/commands">Commands reference</Link>
        </li>
        <li>
          <Link to="/examples">Example usage</Link>
        </li>
        <li>
          <Link to="/features/dithering">Dithering gallery</Link>
        </li>
        <li>
          <Link to="/python">Python library reference</Link>
        </li>
      </ul>
    </article>
  );
}
