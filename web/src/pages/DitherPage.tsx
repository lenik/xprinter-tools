import { useMemo, useState } from "react";
import CompareSlider from "../components/CompareSlider";
import ContactSheet from "../components/ContactSheet";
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
  /** Demo selection — does not change presets / backend. null → suite preset. */
  const [demoId, setDemoId] = useState<string | null>(null);

  const original = suite?.panels.find((p) => p.id === "original");
  const ditherPanels = useMemo(
    () => suite?.panels.filter((p) => p.id !== "original") ?? [],
    [suite],
  );

  const chosen = useMemo(() => {
    if (!suite) return null;
    if (demoId) {
      return ditherPanels.find((p) => p.id === demoId) ?? null;
    }
    return ditherPanels.find((p) => p.is_preset) ?? ditherPanels[0] ?? null;
  }, [suite, demoId, ditherPanels]);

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
        The library preset is marked ★. Preview selection below is demo-only.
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
              setDemoId(null);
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
        Library preset: <strong>{suite.preset_dither}</strong> — {suite.preset_note}
      </P>

      {original && chosen ? (
        <div className="mb-6">
          <div className="mb-2 flex flex-wrap items-baseline gap-2">
            <span className="text-sm font-semibold">Compare</span>
            <span className="text-sm text-fg-muted">
              <InlineCode>{chosen.label}</InlineCode> (left) ↔ original (right)
              {chosen.is_preset ? " · ★ preset" : " · demo pick"}
            </span>
          </div>
          <CompareSlider
            beforeSrc={assetUrl(original.file)}
            afterSrc={assetUrl(chosen.file)}
            beforeLabel="original"
            afterLabel={chosen.label}
            defaultSplit={0.5}
          />
          <div className="mt-2 max-w-2xl rounded-md border border-border bg-canvas-subtle p-3 font-mono text-xs">
            <div>
              preview={chosen.label}
              {chosen.is_preset ? " (preset)" : " (demo)"}
            </div>
            <div>
              tonality={chosen.tonality} mean={chosen.histo_mean} waterline=
              {chosen.waterline}
            </div>
            <div>
              b={chosen.brightness} c={chosen.contrast} bitmap={chosen.bitmap}
            </div>
          </div>
        </div>
      ) : null}

      <H2>Contact sheet</H2>
      <P>
        Click a tile on the sheet or a card below to preview it (blue frame; presets
        unchanged).
      </P>
      <ContactSheet
        src={assetUrl(suite.sheet)}
        alt={suite.title}
        cells={suite.panels.map((p) => ({ id: p.id, label: p.label }))}
        selectedId={chosen?.id ?? null}
        onSelect={setDemoId}
      />

      <div className="grid gap-3 sm:grid-cols-2 lg:grid-cols-3 xl:grid-cols-4">
        {ditherPanels.map((p) => {
          const isActive = chosen?.id === p.id;
          return (
            <button
              key={p.id}
              type="button"
              onClick={() => setDemoId(p.id)}
              className={[
                "overflow-hidden rounded-md border bg-canvas text-left transition-shadow",
                isActive
                  ? "border-accent ring-2 ring-accent"
                  : p.is_preset
                    ? "border-accent/60"
                    : "border-border hover:border-fg-muted",
              ].join(" ")}
            >
              <img
                src={assetUrl(p.file)}
                alt={p.label}
                className="mx-auto block max-h-56 w-auto bg-[#f0f0f0] object-contain"
              />
              <div className="space-y-0.5 p-2 text-xs">
                <div className="font-semibold">
                  {p.label}
                  {p.is_preset ? " ★" : ""}
                  {isActive ? " · preview" : ""}
                </div>
                <div className="text-fg-muted">
                  {p.tonality ?? "—"} · wl={p.waterline}
                </div>
              </div>
            </button>
          );
        })}
      </div>
    </article>
  );
}
