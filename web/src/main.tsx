import { StrictMode } from "react";
import { createRoot } from "react-dom/client";
import { BrowserRouter } from "react-router-dom";
import App from "./App";
import "./index.css";

const basename = (import.meta.env.BASE_URL || "/").replace(/\/$/, "") || "/";

// GitHub Pages 404.html redirects deep links to /?/<path>; unwrap that here.
if (typeof window !== "undefined" && window.location.search.startsWith("?/")) {
  const raw = window.location.search.slice(2);
  const [pathPart, queryPart] = raw.split("?");
  const path = "/" + (pathPart || "").replace(/^\//, "");
  const url =
    (basename === "/" ? "" : basename) +
    path +
    (queryPart ? "?" + queryPart : "") +
    window.location.hash;
  window.history.replaceState(null, "", url);
}

createRoot(document.getElementById("root")!).render(
  <StrictMode>
    <BrowserRouter basename={basename === "/" ? undefined : basename}>
      <App />
    </BrowserRouter>
  </StrictMode>,
);
