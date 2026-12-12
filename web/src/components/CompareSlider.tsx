import {
  useCallback,
  useEffect,
  useId,
  useRef,
  useState,
  type PointerEvent as ReactPointerEvent,
} from "react";

type Props = {
  beforeSrc: string;
  afterSrc: string;
  beforeLabel?: string;
  afterLabel?: string;
  /** 0 = all before (original), 1 = all after (dither). Default 0.5. */
  defaultSplit?: number;
  className?: string;
};

/**
 * Before/after wipe: both images stay fixed and centered in the canvas;
 * only the vertical clip edge moves.
 */
export default function CompareSlider({
  beforeSrc,
  afterSrc,
  beforeLabel = "original",
  afterLabel = "dither",
  defaultSplit = 0.5,
  className = "",
}: Props) {
  const [split, setSplit] = useState(defaultSplit);
  const frameRef = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);
  const labelId = useId();

  const setFromClientX = useCallback((clientX: number) => {
    const el = frameRef.current;
    if (!el) return;
    const rect = el.getBoundingClientRect();
    if (rect.width <= 0) return;
    setSplit(Math.max(0, Math.min(1, (clientX - rect.left) / rect.width)));
  }, []);

  useEffect(() => {
    setSplit(defaultSplit);
  }, [beforeSrc, afterSrc, defaultSplit]);

  useEffect(() => {
    const onMove = (e: PointerEvent) => {
      if (!dragging.current) return;
      setFromClientX(e.clientX);
    };
    const onUp = () => {
      dragging.current = false;
    };
    window.addEventListener("pointermove", onMove);
    window.addEventListener("pointerup", onUp);
    window.addEventListener("pointercancel", onUp);
    return () => {
      window.removeEventListener("pointermove", onMove);
      window.removeEventListener("pointerup", onUp);
      window.removeEventListener("pointercancel", onUp);
    };
  }, [setFromClientX]);

  const onPointerDown = (e: ReactPointerEvent) => {
    dragging.current = true;
    setFromClientX(e.clientX);
  };

  const revealPct = (split * 100).toFixed(3);
  const beforeClip = `inset(0 ${((1 - split) * 100).toFixed(3)}% 0 0)`;

  const layerImg =
    "max-h-full max-w-full object-contain object-center pointer-events-none select-none";

  return (
    <div className={className}>
      <div
        ref={frameRef}
        className="relative aspect-[3/2] w-full max-w-2xl cursor-ew-resize overflow-hidden rounded-md border border-border bg-[#e8e8e8] select-none touch-none"
        onPointerDown={onPointerDown}
        role="img"
        aria-labelledby={labelId}
      >
        {/* After (dither): full canvas, image centered */}
        <div className="absolute inset-0 flex items-center justify-center">
          <img src={afterSrc} alt="" draggable={false} className={layerImg} />
        </div>
        {/* Before (original): same centering; clipPath only changes the wipe */}
        <div
          className="absolute inset-0 flex items-center justify-center"
          style={{ clipPath: beforeClip }}
        >
          <img src={beforeSrc} alt="" draggable={false} className={layerImg} />
        </div>
        <div
          className="pointer-events-none absolute inset-y-0 z-10 w-0.5 bg-accent shadow"
          style={{ left: `${revealPct}%` }}
        >
          <div className="absolute top-1/2 left-1/2 flex h-8 w-8 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-accent bg-canvas text-accent shadow">
            <span className="text-xs font-bold" aria-hidden>
              ‹›
            </span>
          </div>
        </div>
        <span className="pointer-events-none absolute top-2 left-2 z-10 rounded bg-black/55 px-1.5 py-0.5 text-[11px] text-white">
          {beforeLabel}
        </span>
        <span className="pointer-events-none absolute top-2 right-2 z-10 rounded bg-black/55 px-1.5 py-0.5 text-[11px] text-white">
          {afterLabel}
        </span>
      </div>

      <label
        id={labelId}
        className="mt-2 flex max-w-2xl items-center gap-3 text-sm text-fg-muted"
      >
        <span className="w-14 shrink-0">orig</span>
        <input
          type="range"
          min={0}
          max={100}
          value={Math.round(split * 100)}
          onChange={(e) => setSplit(Number(e.target.value) / 100)}
          className="h-2 w-full accent-[var(--color-accent)]"
        />
        <span className="w-20 shrink-0 truncate text-right">{afterLabel}</span>
      </label>
    </div>
  );
}
