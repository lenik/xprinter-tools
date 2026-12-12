import { CodeBlock, H1, H2, InlineCode, Note, P, Table } from "../components/Doc";

export default function SdkPage() {
  return (
    <article>
      <H1>SDK & developer resources</H1>
      <P>
        Model plugins implement a small SPI. The CLI resolves{" "}
        <InlineCode>--model</InlineCode> (or USB auto-detect), then dispatches
        global commands to the plugin.
      </P>

      <H2>Plugin SPI</H2>
      <Table
        headers={["Hook", "Purpose"]}
        rows={[
          ["@register", "Register a ModelPlugin subclass"],
          ["status()", "Contribute StatusItem rows (USB + TSPL probes)"],
          ["media / cutter / print / …", "Command implementations"],
          ["open_device()", "Open usblp with correct permissions path"],
        ]}
      />

      <H2>Status sources</H2>
      <P>
        USB identity and model-specific probes merge into one status map. T461
        contributes allow-listed TSPL <InlineCode>~!T/I/A/F/C</InlineCode> under
        sources <InlineCode>t461/tspl</InlineCode>. Do not sweep unknown{" "}
        <InlineCode>~!X</InlineCode> letters (DUMP MODE / HEXDUMP).
      </P>

      <H2>TSPL coordinates</H2>
      <Note>
        XP-T461E print-head is ~203 dpi, but BITMAP / SIZE coordinates on this
        firmware match the ALLCONFIG 300 dpi scale. The library uses{" "}
        <InlineCode>tspl.DPI = 300</InlineCode> for job geometry and exposes{" "}
        <InlineCode>HEAD_DPI = 203</InlineCode> for documentation.
      </Note>

      <H2>Minimal Python print</H2>
      <CodeBlock>{`from xplib import imageprint, tspl

geo = tspl.LabelGeometry(width_mm=97, height_mm=63, gap_mm=2)
dither, thr, adj, _ = imageprint.resolve_image_render(image_type="portrait")
mono, plan = imageprint.prepare_image(
    "demo/me.jpg", geo,
    dither=dither, threshold=thr, adjust=adj,
    scale="fit", fit="cover", scale_up=True,
)
job = imageprint.build_bitmap_job(mono, geo, plan)
# device.write(job)  # via model plugin open_device()`}</CodeBlock>

      <H2>Resources in-tree</H2>
      <ul className="mb-4 list-disc space-y-1 pl-5 text-[15px]">
        <li>
          <InlineCode>src/xplib/models/</InlineCode> — plugins
        </li>
        <li>
          <InlineCode>src/xplib/tspl.py</InlineCode> — TSPL helpers
        </li>
        <li>
          <InlineCode>man/xprinter.adoc</InlineCode> /{" "}
          <InlineCode>docs/guide.adoc</InlineCode>
        </li>
        <li>
          <InlineCode>tests/</InlineCode> — fit-count matrix, image-type, dither
        </li>
      </ul>
    </article>
  );
}
