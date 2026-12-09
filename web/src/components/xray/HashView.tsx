import { useEffect, useMemo, useRef, useState } from "react";
import type { LookupEv, MarketStats } from "../../lib/types";
import ExplainBox from "./Explain";

const MAP_LABEL: Record<string, string> = { brand: "brand map", category: "category map", condition: "condition map", keyword: "word index" };

function reduced() {
  return typeof window !== "undefined" && window.matchMedia("(prefers-reduced-motion: reduce)").matches;
}

export default function HashView({ lookups, stats }: { lookups: LookupEv[]; stats: MarketStats | null }) {
  const [sel, setSel] = useState(0);
  const [step, setStep] = useState(-1); // -1 = before hashing; 0..steps.length-1 hashing; then probes
  const [playing, setPlaying] = useState(false);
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
      </div>
      <div className="pills" role="tablist" aria-label="Lookups">
        {lookups.map((l, i) => (
          <button key={i} role="tab" aria-selected={i === sel} className={`pill ${i === sel ? "on" : ""}`} onClick={() => setSel(i)}>
            <span className="faint">{MAP_LABEL[l.map] ?? l.map}</span> {l.key}
            {!l.found && <span className="faint"> · miss</span>}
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
      <div className="slots" style={{ gridTemplateColumns: `repeat(${Math.min(ev.window.length, 34)}, minmax(0, 1fr))` }}>
        {ev.window.slice(0, 34).map((st, j) => {
          const slot = ev.window_lo + j;
          const ps = stateAt.get(slot);
          const cls = ps ? `p-${ps}` : `s-${st}`;
          return (
            <span key={slot} className={`slot ${cls} ${slot === ev.home ? "home" : ""} ${lastProbe?.slot === slot ? "cur" : ""}`}
              title={`slot ${slot}: ${ps ?? st}`}>
              {slot === ev.home || ps ? <em>{slot}</em> : null}
            </span>
          );
        })}
      </div>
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
