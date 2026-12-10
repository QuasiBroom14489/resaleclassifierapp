import { existsSync, readFileSync } from "node:fs";
import { fileURLToPath } from "node:url";

const read = (rel: string) => {
  const p = fileURLToPath(new URL(`../../public/data/${rel}`, import.meta.url));
  return existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null;
};

export const loadReport = () => read("report.json");
export const loadExamples = () => read("examples.json");
export const pct = (x: number | null | undefined, d = 0) => (x == null ? "n/a" : `${(x * 100).toFixed(d)}%`);
export const loadManifest = () => {
  const p = fileURLToPath(new URL("../../public/py/manifest.json", import.meta.url));
  return existsSync(p) ? JSON.parse(readFileSync(p, "utf8")) : null;
};
export const readProvenance = () => read("provenance.json");
