# xprinter-tools

```text
xprinter [global options] <command> [options] args...
```

- Commands: `status`, `list`, `media`, `cutter`, `print`, …
- Model via **`--model` / `-m`**, or **USB auto-detect** when omitted
- Models are **plugins** (`@register`) that contribute status fields and command implementations

## Examples

```bash
xprinter status                 # auto-detect XP-T461E → t461 plugin
xprinter status -q              # exit 0/1: model available?
xprinter list                   # TAB-separated USB devices
xprinter list -j                # JSON array
xprinter media -h
xprinter media width            # print-head max 104mm (datasheet), not sensed roll
xprinter cutter off
xprinter print --test --width 104
xprinter --model t461 status
```

## Status SPI

USB identity fields and model-specific probes are merged into one `status`
map. T461 contributes allow-listed TSPL `~!T/I/A/F/C` items under sources
`t461/tspl`. Do not sweep unknown `~!X` letters (DUMP MODE / HEXDUMP).

If TSPL fields are empty, the printer is not answering usblp reads (often
after DUMP MODE) — power-cycle it.

## Media / 104 mm

`104.0` is the **print-head maximum printable width** from the XP-T461
datasheet, not an auto-detected roll width. Firmware does not report the
loaded stock size; use `print --test --ruler` to measure.

## Build

```bash
meson setup build && ninja -C build
./build/xprinter --help
```

## Dev site

React + Tailwind docs under `web/` (image-type presets, fit-count matrix, dither contact sheets from `src/xplib`).

- Live (GitHub Pages): https://lenik.github.io/xprinter-tools/
- Also on Vercel: https://xprinter-tools.vercel.app/

```bash
cd web && npm install && npm run dither && npm run gen && npm run dev
```

## License

AGPL-3.0-or-later.
