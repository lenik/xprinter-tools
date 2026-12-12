import { NavLink, Outlet } from "react-router-dom";
import cli from "../data/cli.json";

type NavItem = { to: string; label: string; end?: boolean };
type NavGroup = { title?: string; items: NavItem[] };

const NAV: NavGroup[] = [
  {
    items: [
      { to: "/", label: "Project info", end: true },
      { to: "/commands", label: "Commands reference" },
      { to: "/examples", label: "Example usage" },
      { to: "/sdk", label: "SDK & developer resources" },
    ],
  },
  {
    title: "Extended features",
    items: [
      { to: "/features", label: "Overview", end: true },
      { to: "/features/models", label: "Models support" },
      { to: "/features/images", label: "Print images" },
      { to: "/features/documents", label: "Print documents" },
      { to: "/features/dithering", label: "Dithering" },
      { to: "/features/layout", label: "Scale & layout" },
    ],
  },
  {
    items: [
      { to: "/python", label: "Python library reference" },
      { to: "/faq", label: "FAQ" },
    ],
  },
];

function linkClass({ isActive }: { isActive: boolean }) {
  return [
    "block rounded-md px-2 py-1.5 text-sm no-underline hover:no-underline",
    isActive
      ? "bg-neutral-muted font-semibold text-fg"
      : "text-fg-muted hover:bg-canvas-subtle hover:text-fg",
  ].join(" ");
}

export default function Layout() {
  return (
    <div className="min-h-screen bg-canvas text-fg">
      <header className="border-b border-border bg-canvas">
        <div className="mx-auto flex max-w-7xl items-center gap-4 px-4 py-3">
          <NavLink to="/" className="flex items-center gap-2 !no-underline">
            <span className="rounded bg-fg px-1.5 py-0.5 font-mono text-xs font-semibold text-canvas">
              XP
            </span>
            <span className="text-base font-semibold text-fg">xprinter-tools</span>
          </NavLink>
          <span className="rounded-full border border-border px-2 py-0.5 font-mono text-xs text-fg-muted">
            v{cli.version}
          </span>
          <span className="ml-auto hidden text-sm text-fg-muted sm:inline">
            Developer docs
          </span>
        </div>
      </header>

      <div className="mx-auto grid max-w-7xl gap-8 px-4 py-6 md:grid-cols-[240px_minmax(0,1fr)]">
        <aside className="md:sticky md:top-4 md:self-start">
          <nav className="space-y-5">
            {NAV.map((group, i) => (
              <div key={i}>
                {group.title ? (
                  <p className="mb-1 px-2 text-xs font-semibold uppercase tracking-wide text-fg-muted">
                    {group.title}
                  </p>
                ) : null}
                <ul className="space-y-0.5">
                  {group.items.map((item) => (
                    <li key={item.to}>
                      <NavLink to={item.to} end={item.end} className={linkClass}>
                        {item.label}
                      </NavLink>
                    </li>
                  ))}
                </ul>
              </div>
            ))}
          </nav>
        </aside>

        <main className="min-w-0 pb-16">
          <Outlet />
        </main>
      </div>

      <footer className="border-t border-border bg-canvas-subtle">
        <div className="mx-auto flex max-w-7xl flex-wrap justify-between gap-2 px-4 py-4 text-xs text-fg-muted">
          <span>
            Generated from <code className="rounded bg-neutral-muted px-1">src/xplib</code>
          </span>
          <span>AGPL-3.0-or-later</span>
        </div>
      </footer>
    </div>
  );
}
