import { useMemo, useState } from "react";
import { H1, H2, InlineCode, Note, P, Table } from "../components/Doc";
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
  original?: string;
  sheet: string;
  panels: Panel[];
};

const suites = ditherTests as Record<string, Suite>;

const ALGO_NOTES: { name: string; kind: string; best: string }[] = [
  { name: "bluenoise", kind: "ordered", best: "realtime / GIF / even grain" },
  { name: "ostromoukhov", kind: "error diffusion", best: "gradients, food, landscape" },
  { name: "zhoufang", kind: "error diffusion", best: "portraits, fur, E-ink tone" },
  { name: "structure", kind: "structure-aware", best: "text, anime lines, product edges" },
];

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

  const original = suite?.panels.find((p) => p.id === "original");
  const ditherPanels = suite?.panels.filter((p) => p.id !== "original") ?? [];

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
        Contact sheets for every <InlineCode>--image-type</InlineCode> × algorithm,
        with the continuous-tone original shown first. Preset choice is marked ★.
      </P>
      <Note>
        Classic: threshold, floyd, ordered, atkinson, jarvis, stucki. Modern: bluenoise,
        ostromoukhov, zhoufang, structure. Refresh with{" "}
        <InlineCode>npm run dither && npm run gen</InlineCode>.
      </Note>

      <Table
        headers={["Algorithm", "Class", "Best for"]}
        rows={ALGO_NOTES.map((a) => [
          <InlineCode key={a.name}>{a.name}</InlineCode>,
          a.kind,
          a.best,
        ])}
      />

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

      {original ? (
        <div className="mb-4">
          <div className="mb-1 text-sm font-semibold">Original</div>
          <a
            href={assetUrl(original.file)}
            target="_blank"
            rel="noreferrer"
            className="block max-w-md"
          >
            <img
              src={assetUrl(original.file)}
              alt={`${suite.image_type} original`}
              className="w-full rounded-md border border-accent bg-white"
            />
          </a>
        </div>
      ) : null}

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
        {ditherPanels.map((p) => (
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

      {panel && panel.id !== "original" ? (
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
