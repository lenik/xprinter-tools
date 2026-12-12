import { useMemo, useState } from "react";
import { H1, H2, InlineCode, Note, P } from "../components/Doc";
import ditherTests from "../data/ditherTests.json";
import { assetUrl } from "../lib/asset";


type Panel = {
  id: string;
  label: string;
  file: string;
  dither: string;
  is_preset: boolean;
  brightness: number;
  contrast: number;
  tonality: string | null;
  waterline: number;
  histo_mean: number;
  bitmap: string;
};

type Suite = {
  image_type: string;
  source: string;
  title: string;
  preset_dither: string;
  preset_note: string;
  sheet: string;
  panels: Panel[];
};

const suites = ditherTests as Record<string, Suite>;

export default function DitherPage() {
  const keys = Object.keys(suites);
  const [active, setActive] = useState(keys[0] ?? "");
  const suite = suites[active];
  const [selected, setSelected] = useState<string | null>(null);

  const panel = useMemo(() => {
    if (!suite) return null;
    if (selected) return suite.panels.find((p) => p.id === selected) ?? null;
    return suite.panels.find((p) => p.is_preset) ?? suite.panels[0];
  }, [suite, selected]);

  if (!suite) {
    return (
      <article>
        <H1>Dithering</H1>
        <P>
          No fixtures yet. Run <InlineCode>npm run dither</InlineCode>.
        </P>
      </article>
    );
  }

  return (
    <article>
      <H1>Dithering</H1>
      <P>
        Contact sheets for every <InlineCode>--image-type</InlineCode> × algorithm.
        The preset choice is marked ★. Histogram tonality is recorded per panel.
      </P>
      <Note>
        Algorithms: threshold, floyd, ordered, atkinson, jarvis, stucki. Refresh with{" "}
        <InlineCode>npm run dither && npm run gen</InlineCode>.
      </Note>

      <div className="mb-4 flex flex-wrap gap-1">
        {keys.map((k) => (
          <button
            key={k}
            type="button"
            onClick={() => {
              setActive(k);
              setSelected(null);
            }}
            className={[
              "rounded-md border px-2.5 py-1 text-sm",
              active === k
                ? "border-accent bg-accent text-white"
                : "border-border bg-canvas text-fg hover:bg-canvas-subtle",
            ].join(" ")}
          >
            {k}
            <span className="ml-1 opacity-70">/{suites[k].preset_dither}</span>
          </button>
        ))}
      </div>

      <H2>
        {suite.title}{" "}
        <span className="text-sm font-normal text-fg-muted">({suite.source})</span>
      </H2>
      <P>
        Preset: <strong>{suite.preset_dither}</strong> — {suite.preset_note}
      </P>
      <a
        href={assetUrl(suite.sheet)}
        target="_blank"
        rel="noreferrer"
        className="mb-4 block"
      >
        <img
          src={assetUrl(suite.sheet)}
          alt={suite.title}
          className="w-full rounded-md border border-border"
        />
      </a>

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3">
        {suite.panels.map((p) => (
          <button
            key={p.id}
            type="button"
            onClick={() => setSelected(p.id)}
            className={[
              "overflow-hidden rounded-md border bg-canvas text-left",
              p.is_preset ? "border-accent" : "border-border",
              selected === p.id ? "ring-2 ring-accent" : "",
            ].join(" ")}
          >
            <img src={assetUrl(p.file)} alt={p.label} className="w-full bg-white" />

            <div className="space-y-0.5 p-2 text-xs">
              <div className="font-semibold">
                {p.label}
                {p.is_preset ? " ★ preset" : ""}
              </div>
              <div className="text-fg-muted">
                {p.tonality ?? "—"} · waterline={p.waterline} · mean={p.histo_mean}
              </div>
            </div>
          </button>
        ))}
      </div>

      {panel ? (
        <div className="mt-4 rounded-md border border-border bg-canvas-subtle p-3 font-mono text-xs">
          <div>
            selected={panel.label}
            {panel.is_preset ? " (preset)" : ""}
          </div>
          <div>
            tonality={panel.tonality} mean={panel.histo_mean} waterline=
            {panel.waterline}
          </div>
          <div>
            b={panel.brightness} c={panel.contrast} bitmap={panel.bitmap}
          </div>
        </div>
      ) : null}
    </article>
  );
}
