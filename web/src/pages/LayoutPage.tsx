import { useMemo, useState } from "react";
import { CodeBlock, H1, H2, InlineCode, Note, P } from "../components/Doc";
import fitMatrix from "../data/fitMatrix.json";

export default function LayoutPage() {
  const [scaleUp, setScaleUp] = useState<"all" | "Y" | "N">("all");
  const [scale, setScale] = useState("all");
  const [onlyFail, setOnlyFail] = useState(false);

  const rows = useMemo(
    () =>
      fitMatrix.rows.filter((r) => {
        if (scaleUp === "Y" && !r.scaleUp) return false;
        if (scaleUp === "N" && r.scaleUp) return false;
        if (scale !== "all" && r.scale !== scale) return false;
        if (onlyFail && r.ok) return false;
        return true;
      }),
    [scaleUp, scale, onlyFail],
  );

  return (
    <article>
      <H1>Scale & layout</H1>
      <P>
        Label paper for the matrix: <InlineCode>{fitMatrix.labelMm} mm</InlineCode>{" "}
        ({fitMatrix.paper}, {fitMatrix.dpi} dpi). mismatches=
        {fitMatrix.mismatches}.
      </P>

      <H2>Rules</H2>
      <ul className="mb-4 list-disc space-y-1 pl-5 text-[15px]">
        <li>
          <InlineCode>fit</InlineCode> — pack into ≤C labels (vertical flow → 1×R)
        </li>
        <li>
          <InlineCode>fit-width</InlineCode> — scale to C·page_width → C×X when
          upscaling
        </li>
        <li>
          <InlineCode>fit-height</InlineCode> — scale to C·page_height → Y×C when
          upscaling
        </li>
        <li>
          Without <InlineCode>--scale-up</InlineCode>, factor ≤ 1 (e.g. 40×30
          fit-width C=2 → <strong>1×1</strong>)
        </li>
        <li>
          With <InlineCode>--scale-up</InlineCode>, same case → width ≈ 2·label,
          height from aspect → <strong>2×3</strong>
        </li>
      </ul>
      <CodeBlock>{`# Tiny landscape doc, no enlarge:
xprinter print --scale fit-width --fit-count 2 small.png
# Force 2 columns wide:
xprinter print --scale fit-width --fit-count 2 --scale-up small.png`}</CodeBlock>

      <H2>Matrix</H2>
      <Note>
        Columns: src_mm, scale, fit, C, scale_up, rotated, scaled_mm, expect,
        actual.
      </Note>

      <div className="mb-3 flex flex-wrap items-center gap-3 text-sm">
        <label className="flex items-center gap-1">
          scale
          <select
            className="rounded border border-border bg-canvas px-2 py-1"
            value={scale}
            onChange={(e) => setScale(e.target.value)}
          >
            <option value="all">all</option>
            <option value="fit">fit</option>
            <option value="fit-width">fit-width</option>
            <option value="fit-height">fit-height</option>
          </select>
        </label>
        <label className="flex items-center gap-1">
          scale_up
          <select
            className="rounded border border-border bg-canvas px-2 py-1"
            value={scaleUp}
            onChange={(e) => setScaleUp(e.target.value as "all" | "Y" | "N")}
          >
            <option value="all">all</option>
            <option value="Y">Y</option>
            <option value="N">N</option>
          </select>
        </label>
        <label className="flex items-center gap-1">
          <input
            type="checkbox"
            checked={onlyFail}
            onChange={(e) => setOnlyFail(e.target.checked)}
          />
          failures only
        </label>
        <span className="ml-auto text-fg-muted">{rows.length} rows</span>
      </div>

      <div className="max-h-[70vh] overflow-auto rounded-md border border-border">
        <table className="w-full border-collapse text-left text-[11px]">
          <thead className="sticky top-0 bg-canvas-subtle">
            <tr>
              {[
                "ok",
                "src_mm",
                "scale",
                "fit",
                "C",
                "up",
                "rot",
                "scaled_mm",
                "expect",
                "actual",
              ].map((h) => (
                <th key={h} className="border-b border-border px-2 py-2 font-semibold">
                  {h}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((r, i) => (
              <tr
                key={`${r.doc}-${r.scale}-${r.fitCount}-${r.scaleUp}-${i}`}
                className={r.ok ? "" : "bg-red-50"}
              >
                <td className="border-b border-border px-2 py-1">
                  {r.ok ? "OK" : "NG"}
                </td>
                <td className="border-b border-border px-2 py-1 whitespace-nowrap">
                  {r.srcMm}
                </td>
                <td className="border-b border-border px-2 py-1">{r.scale}</td>
                <td className="border-b border-border px-2 py-1">{r.fit}</td>
                <td className="border-b border-border px-2 py-1">{r.fitCount}</td>
                <td className="border-b border-border px-2 py-1">
                  {r.scaleUp ? "Y" : "N"}
                </td>
                <td className="border-b border-border px-2 py-1">
                  {r.rotated ? "Y" : "N"}
                </td>
                <td className="border-b border-border px-2 py-1 whitespace-nowrap">
                  {r.scaledMm}
                </td>
                <td className="border-b border-border px-2 py-1">{r.expect}</td>
                <td className="border-b border-border px-2 py-1">{r.actual}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </article>
  );
}
