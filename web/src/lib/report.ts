import { existsSync, readFileSync } from "node:fs";
import { resolve } from "node:path";

// Resolve from the web/ folder, not import.meta.url: in a production build this module is bundled
// into a chunk somewhere else, and a relative path silently finds nothing.
const PUBLIC = resolve(process.cwd(), "public");
const read = (rel: string) => {
  const p = resolve(PUBLIC, "data", rel);
  return existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null;
};

export const loadReport = () => read("report.json");
export const loadExamples = () => read("examples.json");
export const pct = (x: number | null | undefined, d = 0) => (x == null ? "n/a" : `${(x * 100).toFixed(d)}%`);
export const loadManifest = () => {
  const p = resolve(PUBLIC, "py", "manifest.json");
  return existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null;
};
export const readProvenance = () => read("provenance.json");
