// Runs Zane's vendored Python + the grader inside Pyodide, off the main thread.
// A module worker served as-is from /public (not bundled by Vite), importing the self-hosted runtime.
// The site can live under a base path (zanenaz.com/resale), so every URL is relative to this file: <base>/engine/worker.mjs.
const BASE = new URL("..", self.location.href).pathname; // e.g. "/resale/" or "/"
const at = (p) => BASE + p;

let web = null;
const post = (m) => self.postMessage(m);

async function boot() {
  const t0 = performance.now();
  post({ status: "loading-python" });
  const { loadPyodide } = await import(at("pyodide/pyodide.mjs"));
  const py = await loadPyodide({ indexURL: at("pyodide/") });
  const tPy = performance.now();

  post({ status: "loading-code" });
  const manifest = await (await fetch(at("py/manifest.json"))).json();
  await Promise.all(manifest.files.map(async (f) => {
    const src = await (await fetch(at("py/" + f))).text();
    const dir = "/home/pyodide/" + f.split("/")[0];
    try { py.FS.mkdir(dir); } catch (e) {}
    py.FS.writeFile("/home/pyodide/" + f, src);
  }));
  py.runPython("import sys; sys.path.insert(0, '/home/pyodide')");
  web = py.pyimport("grader.web");

  post({ status: "loading-data" });
  const cols = await (await fetch(at("data/market.json"))).text();
  const tData = performance.now();

  post({ status: "building-index" });
  const stats = JSON.parse(web.init(cols, JSON.stringify(manifest.opts || {})));
  post({
    status: "ready", stats, submission_sha: manifest.submission_sha,
    timing: { python_ms: tPy - t0, data_ms: tData - tPy, build_ms: performance.now() - tData, total_ms: performance.now() - t0 },
  });
}

const ready = boot().catch((e) => { post({ status: "error", error: String((e && e.message) || e) }); throw e; });

self.onmessage = async (ev) => {
  const { id, fn, args } = ev.data;
  try {
    await ready;
    let out;
    if (fn === "grade") out = web.grade(JSON.stringify(args[0]), true);
    else if (fn === "race") out = web.race(JSON.stringify(args[0]), args[1] == null ? 3 : args[1]);
    else out = web.lookup(args[0], String(args[1]));
    post({ id, ok: true, value: JSON.parse(out) });
  } catch (e) {
    const msg = String((e && e.message) || e);
    const last = msg.trim().split("\n").filter(Boolean).pop() || msg;
    post({ id, ok: false, error: last.replace(/^\w+Error: /, "") });
  }
};
