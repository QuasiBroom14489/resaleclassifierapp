import { useCallback, useEffect, useMemo, useRef, useState } from "react";
import { engine, type EngineStatus } from "../engine/client";
import { cents, economics, ORDER, usdF } from "../lib/econ";
import type { Catalog, Example, GradeOut, LookupEv, MarketStats, Query, RaceOut } from "../lib/types";
import Comps from "./Comps";
import GradeCard from "./GradeCard";
import ListingForm from "./ListingForm";
import WhatIf from "./WhatIf";
import Funnel from "./xray/Funnel";
import HashView from "./xray/HashView";
import Race from "./xray/Race";
import Rail, { WordsPanel } from "./xray/Rail";
import ExplainBox from "./xray/Explain";
import { Legend, RanBy, WhoRan } from "./xray/Owner";
import { url } from "../lib/base";

interface Report {
  test_n: number; index_rows: number;
  results: { grader: any; by_tier: Record<string, any>; on_graded_rows: Record<string, any> };
}

const STATUS_TEXT: Record<string, string> = {
  idle: "Engine idle",
  "loading-python": "Loading Python (Pyodide)…",
  "loading-code": "Loading Zane's code…",
  "loading-data": "Loading 100,000 listings…",
  "building-index": "Building Zane's hash map index…",
};

export default function App() {
  const [catalog, setCatalog] = useState<Catalog | null>(null);
  const [examples, setExamples] = useState<Example[]>([]);
  const [baseStats, setBaseStats] = useState<MarketStats | null>(null);
  const [status, setStatus] = useState<EngineStatus>({ state: "idle" });
  const [cur, setCur] = useState<{ out: GradeOut; race: RaceOut | null; exampleId: string | null; live: boolean } | null>(null);
  const [ask, setAsk] = useState(0);
  const [preset, setPreset] = useState("mercari");
  const [xray, setXray] = useState(false);
  const [busy, setBusy] = useState(false);
  const [err, setErr] = useState<string | null>(null);
  const [report, setReport] = useState<Report | null>(null);
  const xrRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    fetch(url("/data/catalog.json")).then((r) => r.json()).then(setCatalog);
    fetch(url("/data/examples.json")).then((r) => r.json()).then((d) => {
      setExamples(d.examples);
      setBaseStats(d.stats);
      const ex = d.examples[0];
      setCur({ out: ex.out, race: ex.race, exampleId: ex.id, live: false });
      setAsk(cents(ex.query.ask));
    });
    fetch(url("/data/report.json")).then((r) => (r.ok ? r.json() : null)).then(setReport).catch(() => null);
    const unsub = engine.subscribe(setStatus);
    const start = () => engine.start();
    const w = window as any;
    w.requestIdleCallback ? w.requestIdleCallback(start, { timeout: 1500 }) : setTimeout(start, 600);
    const params = new URLSearchParams(location.search);
    if (params.get("xray") === "1") setXray(true);
    return () => { unsub(); };
  }, []);

  useEffect(() => {
    const onKey = (e: KeyboardEvent) => {
      const t = e.target as HTMLElement;
      if (t && (t.tagName === "INPUT" || t.tagName === "SELECT" || t.tagName === "TEXTAREA" || t.isContentEditable)) return;
      if ((e.key === "x" || e.key === "X") && !e.metaKey && !e.ctrlKey && !e.altKey) setXray((v) => !v);
    };
    window.addEventListener("keydown", onKey);
    return () => window.removeEventListener("keydown", onKey);
  }, []);

  const ready = status.state === "ready";
  const stats = status.state === "ready" ? status.stats : baseStats;

  const onExample = useCallback((ex: Example) => {
    setCur({ out: ex.out, race: ex.race, exampleId: ex.id, live: false });
    setAsk(cents(ex.query.ask));
    setPreset("mercari");
    setErr(null);
  }, []);

  const onSubmit = useCallback(async (q: Query) => {
    setBusy(true); setErr(null);
    try {
      const out = await engine.grade({ ...q, preset: "mercari" });
      setCur({ out, race: null, exampleId: null, live: true });
      setAsk(cents(q.ask));
      setPreset("mercari");
    } catch (e: any) {
      setErr(e.message || "Something went wrong grading that listing.");
    }
    setBusy(false);
  }, []);

  const r = cur?.out.result ?? null;
  const events = cur?.out.events ?? [];
  const buyShip = r ? cents(r.query.buy_ship ?? 0) : 0;
  const med = r?.estimate.median != null ? cents(r.estimate.median) : null;
  const econ = useMemo(() => (r && med != null && r.letter ? economics({ est: med, ask, buyShip, preset }) : null), [r, med, ask, buyShip, preset]);
  const band = useMemo(() => {
    if (!r || r.estimate.p25 == null || r.estimate.p75 == null || !r.letter) return null;
    const a = economics({ est: cents(r.estimate.p25), ask, buyShip, preset }).letter;
    const b = economics({ est: cents(r.estimate.p75), ask, buyShip, preset }).letter;
    return [a, b].sort((x, y) => ORDER.indexOf(x) - ORDER.indexOf(y)) as [any, any];
  }, [r, ask, buyShip, preset]);

  const lookups = events.filter((e) => e.t === "lookup") as unknown as LookupEv[];
  const orderedLookups = [...lookups.filter((l) => l.map !== "keyword"), ...lookups.filter((l) => l.map === "keyword")];
  const inter = (events.find((e) => e.t === "intersect") as any) ?? null;
  const rung = r?.fallback.rung;
  const raceFilters = r && rung ? { brand: rung.brand, category: rung.category, condition: r.query.condition ?? null } : null;
  const shownQuery = r ? { ...r.query, ask: ask / 100 } : null;

  const g = report?.results.grader;
  const base = report?.results.on_graded_rows?.category_full;

  const toggle = () => {
    setXray((v) => {
      if (!v) setTimeout(() => xrRef.current?.scrollIntoView({ behavior: "smooth", block: "start" }), 60);
      return !v;
    });
  };

  return (
    <div className={`app ${xray ? "xray-on" : ""}`}>
      <div className="hero">
        <div>
          <h1>Is this flip worth it?</h1>
          <p className="muted lede">
            Grade a secondhand listing A–F against <b>{(stats?.rows ?? 100000).toLocaleString()} real Mercari listings</b>.
            Then turn on X-ray to watch the hash map and indexes I built for CSE 20312 find the answer.
          </p>
        </div>
        <div className="hero-side">
          <button className={`xray-toggle ${xray ? "on" : ""}`} onClick={toggle} aria-pressed={xray}>
            <span className="knob" aria-hidden="true" /> X-ray <kbd>X</kbd>
          </button>
          <EngineChip status={status} />
        </div>
      </div>

      <div className="strip-stats mono" aria-label="Key numbers">
        <span><b>{r ? `${r.ms.toFixed(1)} ms` : "n/a"}</b> to grade</span>
        <span><b>{cur?.race ? `${Math.round(cur.race.linear_ms / Math.max(cur.race.indexed_ms, 0.001)).toLocaleString()}×` : "n/a"}</b> faster than a linear scan</span>
        {g && base ? (
          <span><b>{(g.median_ape * 100).toFixed(0)}%</b> median error vs <b>{(base.median_ape * 100).toFixed(0)}%</b> for a category median · <a href={url("/accuracy")}>backtest</a></span>
        ) : (
          <span><a href={url("/accuracy")}>How accurate is it?</a></span>
        )}
      </div>

      <div className="grid">
        <ListingForm catalog={catalog} examples={examples} activeExample={cur?.exampleId ?? null} busy={busy}
          engineReady={ready} onExample={onExample} onSubmit={onSubmit} />
        <div className="results">
          {err && <p className="card err" role="alert">{err}</p>}
          {r && shownQuery && (
            <>
              <GradeCard r={{ ...r, query: shownQuery }} econ={econ} band={band} xray={xray}
                onJump={(s) => document.getElementById(s === "worth" || s === "make" ? "xr-worth" : "xr-index")?.scrollIntoView({ behavior: "smooth" })} />
              {r.letter && (
                <WhatIf econ={econ} ask={ask} buyShip={buyShip} medianCents={med} preset={preset}
                  presets={catalog?.presets ?? []} onAsk={setAsk} onPreset={setPreset} />
              )}
              <Comps r={r} cost={(ask + buyShip) / 100} />
              {!cur?.live && <p className="faint small">This example was graded ahead of time{ready ? ". The engine is ready, so edit it and grade it yourself." : " while the engine loads."}</p>}
            </>
          )}
        </div>
      </div>

      <div ref={xrRef} className={`xray ${xray ? "open" : ""}`} aria-hidden={!xray} hidden={!xray}>
        {xray && r && (
          <>
            <div className="xr-title">
              <h2>X-ray <span className="muted">· how "{r.query.title}" got {r.letter ? `a ${r.letter}` : "no grade"}</span></h2>
              <p className="muted small">Each panel says whose code produced it. Zane's code is replayed step by step and checked against what it actually returned.</p>
              <Legend />
            </div>
            <Rail r={r} events={events} />
            <WordsPanel events={events} />
            <HashView lookups={orderedLookups} stats={stats} />
            <Funnel inter={inter} events={events} r={r} rows={stats?.rows ?? 100000} />
            <WorthPanel r={r} />
            <WhoRan calls={cur?.out.calls} />
            <Race initial={cur?.race ?? null} ready={ready} filters={raceFilters} />
          </>
        )}
      </div>
    </div>
  );
}

function EngineChip({ status }: { status: EngineStatus }) {
  if (status.state === "ready") {
    return <span className="engine ok mono" title={`Zane's code @ ${status.submission_sha.slice(0, 7)}`}>● Engine ready · indexed in {(status.timing.build_ms / 1000).toFixed(1)} s</span>;
  }
  if (status.state === "error") return <span className="engine bad mono" title={status.error}>● Engine unavailable · examples still work</span>;
  return <span className="engine wait mono" aria-live="polite">◌ {STATUS_TEXT[status.state]}</span>;
}

function WorthPanel({ r }: { r: GradeOut["result"] }) {
  const prices = r.comps.map((c) => c.price).sort((a, b) => a - b);
  const n = prices.length;
  if (!n || r.estimate.median == null) return null;
  const pos = (p: number) => p * (n - 1);
  const marks = [
    { p: 0.25, label: "p25", v: r.estimate.p25! },
    { p: 0.5, label: "median", v: r.estimate.median },
    { p: 0.75, label: "p75", v: r.estimate.p75! },
  ];
  return (
    <div className="xr-panel" id="xr-worth">
      <div className="xr-head">
        <h3>What it's worth</h3>
        <p className="muted">Zane's <code>priceStats</code> sorts the {n} comparable prices once, then reads the median and percentiles by position. A percentile that falls between two prices is interpolated.</p>
        <RanBy ran="priceStats · median · percentile (pricing.py)" drawn="App.tsx" />
      </div>
      <div className="prices">
        {prices.map((p, i) => {
          const hit = marks.filter((m) => Math.floor(pos(m.p)) === i || Math.ceil(pos(m.p)) === i);
          return <span key={i} className={`pr ${hit.length ? "hit" : ""}`}><i className="mono">{i}</i>{usdF(p)}</span>;
        })}
      </div>
      <ul className="marks mono">
        {marks.map((m) => (
          <li key={m.label}>{m.label}: position {m.p} × ({n} − 1) = {pos(m.p).toFixed(2)} → <b>{usdF(m.v)}</b></li>
        ))}
      </ul>
      <p className="muted small">
        <span className="own-inline">Then the AI-built grader takes over:</span> fee from the {r.preset.label} schedule, profit = likely resale − fee − what you paid, margin = profit ÷ what you paid.
        Grades: A ≥ 40%, B ≥ 25%, C ≥ 10%, D ≥ 0%, F below 0. Confidence takes the weakest of comp count, price spread, how far the search widened, and title match.
      </p>
      <ExplainBox ids={["worth"]} />
    </div>
  );
}
