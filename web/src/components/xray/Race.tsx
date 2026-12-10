import { useEffect, useState } from "react";
import type { RaceOut } from "../../lib/types";
import { engine } from "../../engine/client";
import { COMPLEXITY } from "../../content/explain";
import ExplainBox from "./Explain";
import { OwnerTag, RanBy } from "./Owner";
import { url } from "../../lib/base";

interface Bench {
  generated: string;
  machine: string;
  search: { rows: number; query: string; linear_ms: number; custom_ms: number; dict_ms: number }[];
  build: { rows: number; custom_ms: number; dict_ms: number }[];
  pandas_note?: { rows: number; custom_ms: number; dict_ms: number };
}

const fmt = (ms: number) => (ms >= 100 ? `${Math.round(ms).toLocaleString()} ms` : ms >= 1 ? `${ms.toFixed(1)} ms` : `${(ms * 1000).toFixed(0)} µs`);

export default function Race({ initial, ready, filters }: { initial: RaceOut | null; ready: boolean; filters: Record<string, any> | null }) {
  const [race, setRace] = useState<RaceOut & { runtime?: string } | null>(initial);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [bench, setBench] = useState<Bench | null>(null);
  useEffect(() => setRace(initial), [initial]);
  useEffect(() => {
    fetch(url("/data/bench.json")).then((r) => (r.ok ? r.json() : null)).then(setBench).catch(() => setBench(null));
  }, []);

  const run = async () => {
    if (!filters) return;
    setBusy(true); setErr(null);
    try {
      const out = await engine.race(filters, 3);
      setRace({ ...out, runtime: "browser" });
    } catch (e: any) { setErr(e.message); }
    setBusy(false);
  };

  const speed = race ? race.linear_ms / Math.max(race.indexed_ms, 0.001) : 0;
  const maxMs = race ? Math.max(race.linear_ms, race.indexed_ms) : 1;
  return (
    <div className="xr-panel" id="xr-race">
      <div className="xr-head">
        <h3>Index vs. linear scan</h3>
        <p className="muted">The same filters run through Zane's indexed <code>search</code> and his <code>searchLinear</code>, with results checked to be identical.</p>
        <RanBy ran="AttributeIndex.search · searchLinear (search.py)" drawn="Race.tsx · timing harness in grader/web.py" />
      </div>
      {race && (
        <div className="race">
          <div className="race-row">
            <span className="mono">searchLinear</span>
            <span className="race-bar"><i className="lin" style={{ width: `${(race.linear_ms / maxMs) * 100}%` }} /></span>
            <span className="mono">{fmt(race.linear_ms)}</span>
          </div>
          <div className="race-row">
            <span className="mono">indexed search</span>
            <span className="race-bar"><i className="idx" style={{ width: `${Math.max(0.6, (race.indexed_ms / maxMs) * 100)}%` }} /></span>
            <span className="mono">{fmt(race.indexed_ms)}</span>
          </div>
          <p className="race-sum">
            <b>{speed >= 10 ? Math.round(speed).toLocaleString() : speed.toFixed(1)}× faster</b>{" "}
            <span className="muted">· {race.matches.toLocaleString()} matches out of {race.rows.toLocaleString()} listings · {race.runtime === "browser" ? "measured just now in your browser (Pyodide)" : "measured offline in CPython"}</span>
          </p>
        </div>
      )}
      <div className="player">
        <button onClick={run} disabled={!ready || busy || !filters}>{busy ? "Racing…" : ready ? "▶ Race it in your browser" : "Engine warming up…"}</button>
        {err && <p className="err">{err}</p>}
      </div>

      {bench && (
        <>
          <p className="label">On the real data, from 10k to 1.48M listings</p>
          <BenchChart bench={bench} />
          <p className="muted small">
            Building the index: Zane's HashMap takes {(bench.build[bench.build.length - 1].custom_ms / 1000).toFixed(1)} s on {bench.build[bench.build.length - 1].rows.toLocaleString()} rows,
            vs {(bench.build[bench.build.length - 1].dict_ms / 1000).toFixed(1)} s with Python's dict, which is written in C.
            {bench.pandas_note && <> Through pandas <code>iterrows()</code> (as in his benchmark), the gap looks smaller: {(bench.pandas_note.custom_ms / 1000).toFixed(1)} s vs {(bench.pandas_note.dict_ms / 1000).toFixed(1)} s at {bench.pandas_note.rows.toLocaleString()} rows, because the row loop dominates.</>}
          </p>
        </>
      )}
      <p className="label">Big-O at a glance <span className="faint">· Zane's rows quote his docs/analysis.md §5</span></p>
      <table className="cx-table">
        <thead><tr><th>Operation</th><th>Cost</th><th className="hide-sm">Note</th><th>Source</th></tr></thead>
        <tbody>{COMPLEXITY.map((c) => <tr key={c.op}><td>{c.op}</td><td className="mono">{c.cost}</td><td className="muted hide-sm">{c.note}</td><td><OwnerTag who={c.who} short /></td></tr>)}</tbody>
      </table>
      <ExplainBox ids={["linear", "dict"]} />
    </div>
  );
}

function BenchChart({ bench }: { bench: Bench }) {
  const W = 580, H = 220, P = { l: 56, r: 112, t: 12, b: 34 };
  const pts = bench.search;
  const xs = pts.map((p) => p.rows);
  const ys = pts.flatMap((p) => [p.linear_ms, p.custom_ms, p.dict_ms]).filter((v) => v > 0);
  const lx = (v: number) => P.l + ((Math.log10(v) - Math.log10(Math.min(...xs))) / (Math.log10(Math.max(...xs)) - Math.log10(Math.min(...xs)) || 1)) * (W - P.l - P.r);
  const y0 = Math.floor(Math.log10(Math.min(...ys))), y1 = Math.ceil(Math.log10(Math.max(...ys)));
  const ly = (v: number) => H - P.b - ((Math.log10(v) - y0) / (y1 - y0)) * (H - P.t - P.b);
  const series = [
    { k: "linear_ms", label: "linear scan", cls: "lin" },
    { k: "custom_ms", label: "Zane's HashMap", cls: "idx" },
    { k: "dict_ms", label: "dict", cls: "dct" },
  ] as const;
  // End labels: nudge apart when lines finish close together (HashMap and dict nearly coincide).
  const labelY: Record<string, number> = {};
  series
    .map((s) => { const p = pts.filter((d) => d[s.k] > 0); return { k: s.k, y: p.length ? ly(p[p.length - 1][s.k]) + 4 : 0 }; })
    .sort((a, b) => a.y - b.y)
    .forEach((l, i, arr) => { labelY[l.k] = i > 0 ? Math.max(l.y, labelY[arr[i - 1].k] + 14) : l.y; });
  return (
    <svg viewBox={`0 0 ${W} ${H}`} className="bench" role="img" aria-label="Query time versus number of listings, log-log scale">
      {Array.from({ length: y1 - y0 + 1 }, (_, i) => y0 + i).map((e) => (
        <g key={e}>
          <line x1={P.l} x2={W - P.r} y1={ly(10 ** e)} y2={ly(10 ** e)} className="grid" />
          <text x={P.l - 8} y={ly(10 ** e) + 4} textAnchor="end" className="tick">{e >= 3 ? `${10 ** (e - 3)} s` : e >= 0 ? `${10 ** e} ms` : `${10 ** (e + 3)} µs`}</text>
        </g>
      ))}
      {xs.map((x) => <text key={x} x={lx(x)} y={H - 12} textAnchor="middle" className="tick">{x >= 1e6 ? `${(x / 1e6).toFixed(2)}M` : `${x / 1e3}k`}</text>)}
      {series.map((s) => {
        const p = pts.filter((d) => d[s.k] > 0);
        if (!p.length) return null;
        const last = p[p.length - 1];
        return (
          <g key={s.k} className={`ser ${s.cls}`}>
            <polyline points={p.map((d) => `${lx(d.rows)},${ly(d[s.k])}`).join(" ")} />
            {p.map((d) => <circle key={d.rows} cx={lx(d.rows)} cy={ly(d[s.k])} r={3.5} />)}
            <text x={lx(last.rows) + 8} y={labelY[s.k]} className="ser-label">{s.label}</text>
          </g>
        );
      })}
    </svg>
  );
}
