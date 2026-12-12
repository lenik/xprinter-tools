import { CodeBlock, H1, H2, InlineCode, P, Table } from "../components/Doc";

export default function PythonPage() {
  return (
    <article>
      <H1>Python library reference</H1>
      <P>
        Import path: <InlineCode>xplib</InlineCode> (from{" "}
        <InlineCode>src/</InlineCode> or the installed package).
      </P>

      <H2>Modules</H2>
      <Table
        headers={["Module", "Role"]}
        rows={[
          [<InlineCode key="1">xplib.tspl</InlineCode>, "LabelGeometry, SIZE/GAP/BITMAP helpers, DPI"],
          [<InlineCode key="2">xplib.imageprint</InlineCode>, "Scale, dither, histogram waterline, BITMAP jobs"],
          [<InlineCode key="3">xplib.docprint</InlineCode>, "Documents → PDF → rasters → jobs"],
          [<InlineCode key="4">xplib.allconfig</InlineCode>, "Parse ALLCONFIG; media_from_allconfig"],
          [<InlineCode key="5">xplib.device</InlineCode>, "usblp open/write"],
          [<InlineCode key="6">xplib.commands</InlineCode>, "Argparse command tree"],
          [<InlineCode key="7">xplib.models.t461</InlineCode>, "XP-T461E plugin"],
          [<InlineCode key="8">xplib.cli</InlineCode>, "Entry point / dispatch"],
        ]}
      />

      <H2>imageprint (selected API)</H2>
      <Table
        headers={["Symbol", "Purpose"]}
        rows={[
          ["resolve_image_render(...)", "Merge --image-type preset + CLI overrides"],
          ["analyze_histogram / waterline_from_tone", "Tonality → binarization waterline"],
          ["prepare_image / place_raster", "Full raster pipeline → mono + plan"],
          ["layout_for_fit_count", "fit / fit-width / fit-height tile grid"],
          ["build_bitmap_job", "TSPL bytes"],
          ["IMAGE_PRESETS / DITHER_NAMES", "Preset table and algorithm list"],
        ]}
      />

      <H2>Example</H2>
      <CodeBlock>{`from xplib import imageprint, tspl, docprint

geo = tspl.LabelGeometry(width_mm=96.9, height_mm=62.7, gap_mm=1.7)
jobs = docprint.render_document_pages(
    "demo/todo.md", geo,
    scale="fit", fit="contain", scale_up=True,
)
job, plan = jobs[0]
print(plan.tonality, plan.waterline, plan.dither)`}</CodeBlock>
    </article>
  );
}
