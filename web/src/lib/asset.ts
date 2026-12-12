/** Join a site-root path with Vite's BASE_URL (works on GitHub Pages project sites). */
export function assetUrl(path: string): string {
  const base = import.meta.env.BASE_URL || "/";
  const cleaned = path.replace(/^\//, "");
  return `${base}${cleaned}`;
}
