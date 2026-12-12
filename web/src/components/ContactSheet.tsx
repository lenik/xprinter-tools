import { useCallback, useState, type SyntheticEvent } from "react";

/** Layout constants matching web/scripts/render_dither_tests.py contact sheet. */
const GAP = 8;
const PAD = 6;
const CAP_H = 40;
const BORDER = 2;

type Cell = {
  id: string;
  label: string;
};

type Props = {
  src: string;
  alt: string;
  /** Panels in sheet order (includes original as first cell). */
  cells: Cell[];
  /** Highlight this cell id (dither id); original is not selectable for preview. */
  selectedId: string | null;
  onSelect: (id: string) => void;
};

type Geom = {
  natW: number;
  natH: number;
  cellW: number;
  cellH: number;
};

function cellBox(i: number, g: Geom) {
  const x = GAP + i * (g.cellW + GAP) - BORDER;
  const y = PAD + CAP_H - BORDER;
  const w = g.cellW + BORDER * 2;
  const h = g.cellH + BORDER * 2;
  return {
    left: `${(x / g.natW) * 100}%`,
    top: `${(y / g.natH) * 100}%`,
    width: `${(w / g.natW) * 100}%`,
    height: `${(h / g.natH) * 100}%`,
  };
}

/** Interactive contact sheet: click a tile to select; draw a frame on the active one. */
export default function ContactSheet({
  src,
  alt,
  cells,
  selectedId,
  onSelect,
}: Props) {
  const [geom, setGeom] = useState<Geom | null>(null);
  const n = cells.length;

  const onLoad = useCallback(
    (e: SyntheticEvent<HTMLImageElement>) => {
      const img = e.currentTarget;
      const natW = img.naturalWidth;
      const natH = img.naturalHeight;
      if (natW <= 0 || n <= 0) return;
      const cellW = (natW - (n + 1) * GAP) / n;
      const cellH = natH - PAD * 2 - CAP_H;
      setGeom({ natW, natH, cellW, cellH });
    },
    [n],
  );

  const selectedIndex = selectedId
    ? cells.findIndex((c) => c.id === selectedId)
    : -1;

  return (
    <div className="relative mb-4 overflow-x-auto rounded-md border border-border">
      <img
        src={src}
        alt={alt}
        onLoad={onLoad}
        draggable={false}
        className="block w-full max-w-none"
      />
      {geom
        ? cells.map((cell, i) => {
            const box = cellBox(i, geom);
            const isOriginal = cell.id === "original";
            const isSelected = i === selectedIndex;
            return (
              <button
                key={cell.id}
                type="button"
                title={cell.label}
                aria-label={
                  isOriginal
                    ? "original (reference)"
                    : `Select ${cell.label} for preview`
                }
                disabled={isOriginal}
                onClick={() => {
                  if (!isOriginal) onSelect(cell.id);
                }}
                className={[
                  "absolute box-border rounded-sm border-2 bg-transparent p-0",
                  isOriginal
                    ? "cursor-default border-transparent"
                    : "cursor-pointer border-transparent hover:border-white/70",
                  isSelected ? "!border-accent shadow-[0_0_0_2px_rgba(9,105,218,0.45)]" : "",
                ].join(" ")}
                style={box}
              />
            );
          })
        : null}
    </div>
  );
}
