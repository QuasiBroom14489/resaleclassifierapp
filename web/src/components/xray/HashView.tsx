import { useEffect, useMemo, useRef, useState } from "react";
import type { LookupEv, MarketStats } from "../../lib/types";
import ExplainBox from "./Explain";
import { RanBy } from "./Owner";

const MAP_LABEL: Record<string, string> = { brand: "brand map", category: "category map", condition: "condition map", keyword: "word index" };

function reduced() {
  return typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export default function HashView({ lookups, stats }: { lookups: LookupEv[]; stats: MarketStats | null }) {
  const busiest = lookups.reduce((b, l, i) => (l.probes.length > lookups[b].probes.length ? i : b), 0);
  const [sel, setSel] = useState(busiest);
  const sig = lookups.map((l) => l.map + l.key).join("|");
  useEffect(() => setSel(busiest), [sig]);
  const [step, setStep] = useState(-1); // -1 = before hashing; 0..steps.length-1 hashing; then probes
  const [playing, setPlaying] = useState(false);
  const [narrow, setNarrow] = useState(false);
  useEffect(() => {
    const mq = window.matchMedia("(max-width: 600px)");
    const on = () => setNarrow(mq.matches);
    on(); mq.addEventListener("change", on);
    return () => mq.removeEventListener("change", on);
  }, []);
  const timer = useRef<number | null>(null);
  const ev = lookups[Math.min(sel, lookups.length - 1)];

  const nChars = ev?.steps.length ?? 0;
  const total = nChars + (ev?.probes.length ?? 0);
  useEffect(() => { setStep(total - 1); setPlaying(false); }, [sel, ev?.key, ev?.map]);
  useEffect(() => {
    if (!playing) return;
    timer.current = window.setInterval(() => {
      setStep((s) => {
        if (s >= total - 1) { setPlaying(false); return s; }
        return s + 1;
      });
    }, nChars > 12 ? 140 : 320);
    return () => { if (timer.current) window.clearInterval(timer.current); };
  }, [playing, total, nChars]);

  const play = () => {
    if (reduced()) { setStep(total - 1); return; }
    setStep(-1);
    setPlaying(true);
  };

  const chars = useMemo(() => {
    if (!ev) return [];
    if (nChars <= 14) return ev.steps.map((s, i) => ({ s, i }));
    return [...ev.steps.slice(0, 8).map((s, i) => ({ s, i })), null, ...ev.steps.slice(-4).map((s, j) => ({ s, i: nChars - 4 + j }))];
  }, [ev, nChars]);

  if (!ev) return null;
  const all = ev.window.map((st, j) => [st, ev.window_lo + j] as const);
  const lastSlot = ev.probes.length ? ev.probes[ev.probes.length - 1].slot : ev.home;
  const half = narrow ? 8 : 17;
  const center = Math.max(ev.home, lastSlot - half + 2) - ev.window_lo;
  const lo = Math.max(0, Math.min(center - (narrow ? 5 : 16), all.length - 2 * half));
  const shown = all.slice(lo, lo + 2 * half);
  const full = shown.filter(([st]) => st === "occupied").length / Math.max(1, shown.length);
  const hashedChars = Math.min(step + 1, nChars);
  const probeIdx = step - nChars; // index into probes shown so far
  const curH = hashedChars > 0 ? ev.steps[hashedChars - 1][1] : 5381;
  const probesShown = ev.probes.slice(0, Math.max(0, probeIdx + 1));
  const stateAt = new Map(probesShown.map((p) => [p.slot, p.state]));
  const lastProbe = probesShown[probesShown.length - 1];
  const ms = stats?.maps[ev.map];

  const narration =
    step < 0 ? `Start: h = 5381` :
    probeIdx < 0 ? `"${ev.steps[hashedChars - 1][0]}" → h × 33 + ${ev.steps[hashedChars - 1][0].charCodeAt(0)} = ${curH.toLocaleString()}` :
    lastProbe.state === "match" ? `Slot ${lastProbe.slot} holds "${lastProbe.key}". Found after ${probesShown.length} probe${probesShown.length > 1 ? "s" : ""}: ${ev.postings.toLocaleString()} listings.` :
    lastProbe.state === "empty" ? `Slot ${lastProbe.slot} is empty, so "${ev.key}" isn't in this map.` :
    lastProbe.state === "tombstone" ? `Slot ${lastProbe.slot} is a tombstone. Keep probing.` :
    `Slot ${lastProbe.slot} holds "${lastProbe.key}", a collision. Step to the next slot.`;

  return (
    <div className="xr-panel" id="xr-hash">
      <div className="xr-head">
        <h3>Hash map lookups</h3>
        <p className="muted">Every filter and title word becomes one lookup in Zane's hash map. Pick one to replay it.</p>
        <RanBy ran="HashMap.hash · HashMap.get (hashmap.py)" drawn="HashView.tsx · replayed by grader/trace.py, checked against his get()" />
      </div>
      <div className="pills" role="group" aria-label="Lookups to replay">
        {lookups.map((l, i) => (
          <button key={i} aria-pressed={i === sel}
            aria-label={`${MAP_LABEL[l.map] ?? l.map}: ${l.key}${l.found ? "" : ", not found"}${l.probes.length > 1 ? `, ${l.probes.length} probes` : ""}`}
            className={`pill ${i === sel ? "on" : ""}`} onClick={() => setSel(i)}>
            <span className="faint">{MAP_LABEL[l.map] ?? l.map}</span> {l.key}
            {!l.found && <span className="faint"> · miss</span>}
            {l.probes.length > 1 && <span className="probe-n"> · {l.probes.length} probes</span>}
          </button>
        ))}
      </div>

      <div className="hash-grid">
        <div>
          <p className="label">1 · djb2 hash of "{ev.key}"</p>
          <div className="tape" aria-hidden="true">
            {chars.map((c, k) =>
              c === null ? <span key={k} className="ch gap">…</span> : (
                <span key={k} className={`ch ${c.i < hashedChars ? "done" : ""} ${c.i === hashedChars - 1 && probeIdx < 0 ? "cur" : ""}`}>
                  <b>{c.s[0] === " " ? "␣" : c.s[0]}</b>
                  <i>{c.i < hashedChars ? c.s[1].toString(16).padStart(8, "0").slice(-6) : "······"}</i>
                </span>
              ),
            )}
          </div>
          <p className="mono eq">
            h = {curH.toLocaleString()}
            {hashedChars === nChars && <> &nbsp;→&nbsp; h % {ev.capacity.toLocaleString()} = <b className="home">slot {ev.home.toLocaleString()}</b></>}
          </p>
        </div>
        <div className="gauge">
          <p className="label">{MAP_LABEL[ev.map]} load</p>
          {ms && (
            <>
              <div className="gauge-bar" role="img" aria-label={`Load ${(ms.load * 100).toFixed(0)} percent; resize at 70 percent`}>
                <i style={{ width: `${ms.load * 100}%` }} />
                <span className="gauge-limit" style={{ left: "70%" }} />
              </div>
              <p className="mono muted">{ms.live.toLocaleString()} keys / {ms.capacity.toLocaleString()} slots = {ms.load.toFixed(2)} · doubles past 0.70</p>
            </>
          )}
        </div>
      </div>

      <p className="label">2 · linear probing from slot {ev.home.toLocaleString()}</p>
      <div className="slots" style={{ gridTemplateColumns: `repeat(${shown.length}, minmax(0, 1fr))` }}>
        {shown.map(([st, slot]) => {
          const ps = stateAt.get(slot);
          const cls = ps ? `p-${ps}` : `s-${st}`;
          return (
            <span key={slot} className={`slot ${cls} ${slot === ev.home ? "home" : ""} ${lastProbe?.slot === slot ? "cur" : ""}`}
              title={`slot ${slot}: ${ps ?? st}`}>
              {lastProbe?.slot === slot ? <em>{slot.toLocaleString()}</em> : null}
            </span>
          );
        })}
      </div>
      {full >= 0.8 && (
        <p className="muted small cluster">
          {full === 1 ? `Every slot in view is full.` : `${Math.round(full * 100)}% of the slots in view are full.`}{" "}
          Keys whose homes land close together fill a solid run, and a lookup that starts inside the run steps past its neighbors until it finds its key or an empty slot. This is called primary clustering.
        </p>
      )}
      <p className="legend mono muted">
        <i className="sw s-occupied" /> filled <i className="sw s-empty" /> empty <i className="sw p-occupied" /> probed, collision <i className="sw p-match" /> match
        {ev.window.includes("tombstone") && <><i className="sw s-tombstone" /> tombstone</>}
      </p>
      <div className="player">
        <button onClick={play} aria-label="Replay lookup">▶ Replay</button>
        <button onClick={() => { setPlaying(false); setStep((s) => Math.min(total - 1, s + 1)); }} aria-label="Next step">Step →</button>
        <button onClick={() => { setPlaying(false); setStep(-1); }} aria-label="Reset">Reset</button>
        <p className="mono narr" aria-live="polite">{narration}</p>
      </div>
      <ExplainBox ids={["djb2", "probing", "resize"]} />
    </div>
  );
}
