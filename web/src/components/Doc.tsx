import type { ReactNode } from "react";

export function H1({ children }: { children: ReactNode }) {
  return (
    <h1 className="mb-2 border-b border-border pb-2 text-3xl font-semibold tracking-tight">
      {children}
    </h1>
  );
}

export function H2({ children, id }: { children: ReactNode; id?: string }) {
  return (
    <h2 id={id} className="mt-8 mb-3 text-xl font-semibold scroll-mt-4">
      {children}
    </h2>
  );
}

export function H3({ children }: { children: ReactNode }) {
  return <h3 className="mt-6 mb-2 text-base font-semibold">{children}</h3>;
}

export function P({ children }: { children: ReactNode }) {
  return <p className="mb-4 text-[15px] leading-relaxed text-fg">{children}</p>;
}

export function Note({ children }: { children: ReactNode }) {
  return (
    <div className="mb-4 rounded-md border border-border bg-canvas-subtle px-3 py-2 text-sm text-fg-muted">
      {children}
    </div>
  );
}

export function CodeBlock({ children }: { children: string }) {
  return (
    <pre className="mb-4 overflow-x-auto rounded-md border border-border bg-canvas-subtle p-3 font-mono text-xs leading-relaxed text-fg">
      {children}
    </pre>
  );
}

export function InlineCode({ children }: { children: ReactNode }) {
  return (
    <code className="rounded bg-neutral-muted px-1.5 py-0.5 font-mono text-[13px]">
      {children}
    </code>
  );
}

export function Table({
  headers,
  rows,
}: {
  headers: string[];
  rows: ReactNode[][];
}) {
  return (
    <div className="mb-4 overflow-x-auto rounded-md border border-border">
      <table className="w-full border-collapse text-left text-sm">
        <thead className="bg-canvas-subtle">
          <tr>
            {headers.map((h) => (
              <th
                key={h}
                className="border-b border-border px-3 py-2 font-semibold text-fg"
              >
                {h}
              </th>
            ))}
          </tr>
        </thead>
        <tbody>
          {rows.map((row, i) => (
            <tr key={i} className="border-b border-border last:border-0">
              {row.map((cell, j) => (
                <td key={j} className="px-3 py-2 align-top text-fg">
                  {cell}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}
