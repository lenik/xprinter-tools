import { defineConfig } from "vite";
import react from "@vitejs/plugin-react";
import tailwindcss from "@tailwindcss/vite";

// Vercel / local: "/". GitHub Pages project site: "/xprinter-tools/" via VITE_BASE.
export default defineConfig({
  base: process.env.VITE_BASE || "/",
  plugins: [react(), tailwindcss()],
  server: { port: 5173, host: true },
});

