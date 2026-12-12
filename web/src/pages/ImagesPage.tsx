import { CodeBlock, H1, H2, InlineCode, Note, P, Table } from "../components/Doc";
import imagePresets from "../data/imagePresets.json";

export default function ImagesPage() {
  return (
    <article>
      <H1>Print images</H1>
      <P>
        Images are oriented to the paper (auto), scaled with object-fit, tone-adjusted,
        then dithered to 1-bit TSPL BITMAP.{" "}
        <InlineCode>--image-type</InlineCode> selects a dither/tone preset; the
        luminance histogram then sets the binarization waterline.
      </P>

      <H2>Pipeline</H2>
      <ol className="mb-4 list-decimal space-y-1 pl-5 text-[15px]">
        <li>EXIF transpose + optional 90° rotate to match paper</li>
        <li>Scale / fit (cover default)</li>
        <li>Channel extract + brightness / contrast / exposure</li>
        <li>Histogram → tonality (high-key / low-key / mid-key / high-contrast)</li>
        <li>Waterline from tonality + base threshold</li>
        <li>Dither → pack bits (padding bits white)</li>
      </ol>

      <H2>Image-type presets</H2>
      <Table
        headers={["Type", "Dither", "b / c / thr", "Note"]}
        rows={imagePresets.presets.map((p) => [
          <InlineCode key={p.type}>{p.type}</InlineCode>,
          p.dither,
          `${p.brightness} / ${p.contrast} / ${p.threshold}`,
          p.note,
        ])}
      />
      <Note>
        Pass <InlineCode>--threshold</InlineCode> to lock the waterline and skip the
        histogram shift.
      </Note>

      <H2>Example</H2>
      <CodeBlock>{`xprinter print --scale-up --image-type portrait demo/me.jpg
xprinter print --check --image-type landscape demo/refs/landscape.jpg`}</CodeBlock>
    </article>
  );
}
