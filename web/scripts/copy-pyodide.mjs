// Self-host the Pyodide runtime from node_modules (pinned version, no CDN).
import { copyFileSync, mkdirSync } from "node:fs";
const files = ["pyodide.js", "pyodide.mjs", "pyodide.asm.mjs", "pyodide.asm.wasm", "python_stdlib.zip", "pyodide-lock.json"];
mkdirSync("public/pyodide", { recursive: true });
for (const f of files) copyFileSync(`node_modules/pyodide/${f}`, `public/pyodide/${f}`);
console.log("copied pyodide runtime");
