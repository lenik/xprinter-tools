# xprinter-tools · Dev site

Node.js + React + Tailwind. JSON and dither contact sheets are generated from `src/xplib`.

Published automatically by `.github/workflows/pages.yml` to
https://lenik.github.io/xprinter-tools/ (`VITE_BASE=/xprinter-tools/`).
Vercel builds the same tree with the default base `/`.

```bash
cd web
npm install
npm run dither   # optional: re-render public/dither/*
npm run gen      # presets, fit matrix, CLI, dither manifest → src/data
npm run dev      # http://127.0.0.1:5173
VITE_BASE=/xprinter-tools/ npm run build   # Pages-shaped build
```
