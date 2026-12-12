import { Link } from "react-router-dom";
import { H1, P } from "../components/Doc";

const FEATURES = [
  {
    to: "/features/models",
    title: "Models support",
    body: "Plugin registry, USB auto-detect, XP-T461E (t461).",
  },
  {
    to: "/features/images",
    title: "Print images",
    body: "--image-type presets, histogram waterline, orientation, tone.",
  },
  {
    to: "/features/documents",
    title: "Print documents",
    body: "Markdown/HTML/PDF/Office → single-sheet PDF → BITMAP.",
  },
  {
    to: "/features/dithering",
    title: "Dithering",
    body: "Contact sheets for every image-type × algorithm; preset marked ★.",
  },
  {
    to: "/features/layout",
    title: "Scale & layout",
    body: "fit / fit-width / fit-height, fit-count grid, scale-up rules.",
  },
];

export default function FeaturesPage() {
  return (
    <article>
      <H1>Extended features</H1>
      <P>Deep dives into printing, dithering, and layout behaviour.</P>
      <div className="grid gap-3 sm:grid-cols-2">
        {FEATURES.map((f) => (
          <Link
            key={f.to}
            to={f.to}
            className="block rounded-md border border-border bg-canvas p-4 !no-underline hover:border-accent"
          >
            <div className="font-semibold text-fg">{f.title}</div>
            <div className="mt-1 text-sm text-fg-muted">{f.body}</div>
          </Link>
        ))}
      </div>
    </article>
  );
}
