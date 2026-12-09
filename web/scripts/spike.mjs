// Pyodide spike: load Zane's code + grader into Pyodide (Node), build the 100k market, grade, race.
// node scripts/spike.mjs
import { loadPyodide } from "pyodide";
import { readFileSync } from "node:fs";

const t0 = performance.now();
const py = await loadPyodide();
const tLoad = performance.now();

const manifest = JSON.parse(readFileSync("public/py/manifest.json", "utf8"));
for (const f of manifest.files) {
  const dir = "/home/pyodide/" + f.split("/")[0];
  try { py.FS.mkdir(dir); } catch {}
  py.FS.writeFile("/home/pyodide/" + f, readFileSync("public/py/" + f, "utf8"));
}
py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
const web = py.pyimport("grader.web");
const cols = readFileSync("public/data/market.json", "utf8");
const tFiles = performance.now();
const stats = JSON.parse(web.init(cols));
const tBuild = performance.now();

const q = JSON.stringify({ title: "Nike Air Max 90", brand: "Nike", category: "Men/Shoes/Athletic", condition: 3, ask: 25 });
const g1 = performance.now();
const out = JSON.parse(web.grade(q, true));
const g2 = performance.now();
const race = JSON.parse(web.race(JSON.stringify({ brand: "Nike", category: "Men/Shoes", condition: 3 }), 1));
const g3 = performance.now();

console.log(JSON.stringify({
  pyodide_load_ms: Math.round(tLoad - t0),
  files_and_json_read_ms: Math.round(tFiles - tLoad),
  market_build_ms: Math.round(tBuild - tFiles),
  build_breakdown_ms: Object.fromEntries(Object.entries(stats.build_ms).map(([k, v]) => [k, Math.round(v)])),
  maps: stats.maps,
  grade_traced_ms: Math.round(g2 - g1),
  grade_untraced_ms: Math.round(out.result.ms),
  letter: out.result.letter, events: out.events.length,
  race_ms: Math.round(g3 - g2), race: { matches: race.matches, indexed_ms: race.indexed_ms.toFixed(2), linear_ms: Math.round(race.linear_ms) },
}, null, 1));
