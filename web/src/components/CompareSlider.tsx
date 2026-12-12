import {
  useCallback,
  useEffect,
  useId,
  useLayoutEffect,
  useRef,
  useState,
  type PointerEvent as ReactPointerEvent,
  type SyntheticEvent,
} from "react";

type Props = {
  /** Continuous-tone / original (shown on the right). */
  beforeSrc: string;
  /** Dither / effect (shown on the left; grows when dragging right). */
  afterSrc: string;
  beforeLabel?: string;
  afterLabel?: string;
  /** 0 = all original, 1 = all effect. Default 0.5. */
  defaultSplit?: number;
  className?: string;
};

type Box = { left: number; top: number; width: number; height: number };

function containBox(
  frameW: number,
  frameH: number,
  imgW: number,
  imgH: number,
): Box {
  if (frameW <= 0 || frameH <= 0 || imgW <= 0 || imgH <= 0) {
    return { left: 0, top: 0, width: frameW, height: frameH };
  }
  const fr = frameW / frameH;
  const ir = imgW / imgH;
  let width: number;
  let height: number;
  if (ir > fr) {
    width = frameW;
    height = frameW / ir;
  } else {
    height = frameH;
    width = frameH * ir;
  }
  return {
    left: (frameW - width) / 2,
    top: (frameH - height) / 2,
    width,
    height,
  };
}

/**
 * Left = effect, right = original. Dragging right fills with the effect.
 * Wipe handle stays inside the image bounds (not the letterbox).
 */
export default function CompareSlider({
  beforeSrc,
  afterSrc,
  beforeLabel = "original",
  afterLabel = "effect",
  defaultSplit = 0.5,
  className = "",
}: Props) {
  const [split, setSplit] = useState(defaultSplit);
  const [box, setBox] = useState<Box | null>(null);
  const [frameW, setFrameW] = useState(0);
  const [natural, setNatural] = useState({ w: 0, h: 0 });
  const frameRef = useRef<HTMLDivElement>(null);
  const dragging = useRef(false);
  const labelId = useId();

  const measure = useCallback(() => {
    const el = frameRef.current;
    if (!el || natural.w <= 0) return;
    const r = el.getBoundingClientRect();
    setFrameW(r.width);
    setBox(containBox(r.width, r.height, natural.w, natural.h));
  }, [natural.w, natural.h]);

  useLayoutEffect(() => {
    measure();
  }, [measure, beforeSrc, afterSrc]);

  useEffect(() => {
    const el = frameRef.current;
    if (!el) return;
    const ro = new ResizeObserver(() => measure());
    ro.observe(el);
    return () => ro.disconnect();
  }, [measure]);

  const setFromClientX = useCallback(
    (clientX: number) => {
      const el = frameRef.current;
      if (!el || !box || box.width <= 0) return;
      const rect = el.getBoundingClientRect();
      const x = clientX - rect.left - box.left;
      setSplit(Math.max(0, Math.min(1, x / box.width)));
    },
    [box],
  );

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

  const onImgLoad = (e: SyntheticEvent<HTMLImageElement>) => {
    const img = e.currentTarget;
    if (img.naturalWidth > 0) {
      setNatural({ w: img.naturalWidth, h: img.naturalHeight });
    }
  };

  const effectClip = `inset(0 ${((1 - split) * 100).toFixed(3)}% 0 0)`;
  const handleLeft = box ? box.left + split * box.width : undefined;
  const sidePad = box && frameW > 0 ? box.left : 0;

  return (
    <div className={className}>
      <div
        ref={frameRef}
        className="relative aspect-[3/2] w-full max-w-2xl cursor-ew-resize overflow-hidden rounded-md border border-border bg-[#e8e8e8] select-none touch-none"
        onPointerDown={onPointerDown}
        role="img"
        aria-labelledby={labelId}
      >
        {/* Probe natural size */}
        <img
          src={afterSrc}
          alt=""
          onLoad={onImgLoad}
          className="pointer-events-none absolute h-0 w-0 opacity-0"
        />

        {box ? (
          <div
            className="absolute overflow-hidden"
            style={{
              left: box.left,
              top: box.top,
              width: box.width,
              height: box.height,
            }}
          >
            <img
              src={beforeSrc}
              alt=""
              draggable={false}
              className="pointer-events-none absolute inset-0 h-full w-full select-none"
            />
            <div
              className="pointer-events-none absolute inset-0"
              style={{ clipPath: effectClip }}
            >
              <img
                src={afterSrc}
                alt=""
                draggable={false}
                className="absolute inset-0 h-full w-full select-none"
              />
            </div>
            <span className="pointer-events-none absolute top-2 left-2 z-10 rounded bg-black/55 px-1.5 py-0.5 text-[11px] text-white">
              {afterLabel}
            </span>
            <span className="pointer-events-none absolute top-2 right-2 z-10 rounded bg-black/55 px-1.5 py-0.5 text-[11px] text-white">
              {beforeLabel}
            </span>
          </div>
        ) : null}

        {handleLeft != null && box ? (
          <div
            className="pointer-events-none absolute z-10 w-0.5 bg-accent shadow"
            style={{
              left: handleLeft,
              top: box.top,
              height: box.height,
            }}
          >
            <div className="absolute top-1/2 left-1/2 flex h-8 w-8 -translate-x-1/2 -translate-y-1/2 items-center justify-center rounded-full border-2 border-accent bg-canvas text-accent shadow">
              <span className="text-xs font-bold" aria-hidden>
                ‹›
              </span>
            </div>
          </div>
        ) : null}
      </div>

      <label
        id={labelId}
        className="mt-2 flex max-w-2xl items-center gap-3 text-sm text-fg-muted"
        style={{ paddingLeft: sidePad, paddingRight: sidePad }}
      >
        <span className="w-16 shrink-0 truncate">{afterLabel}</span>
        <input
          type="range"
          min={0}
          max={100}
          value={Math.round(split * 100)}
          onChange={(e) => setSplit(Number(e.target.value) / 100)}
          className="h-2 w-full accent-[var(--color-accent)]"
        />
        <span className="w-14 shrink-0 text-right">{beforeLabel}</span>
      </label>
    </div>
  );
}
