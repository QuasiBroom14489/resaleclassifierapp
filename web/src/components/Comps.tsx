import { useState } from "react";
import type { GradeResult } from "../lib/types";
import { usdF } from "../lib/econ";

const COND = ["", "New", "Like new", "Good", "Fair", "Poor"];

export default function Comps({ r, cost }: { r: GradeResult; cost: number }) {
  const [hover, setHover] = useState<number | null>(null);
  const comps = r.comps;
  if (!comps.length) return null;
  const prices = comps.map((c) => c.price);
  const hi = Math.max(...prices, cost) * 1.08;
  const x = (v: number) => `${(v / hi) * 100}%`;
  const e = r.estimate;
  const shown = hover != null ? comps[hover] : null;
  return (
    <section className="card comps" aria-labelledby="comps-title">
      <h2 id="comps-title" className="label">The {comps.length} most similar listings</h2>
      <div className="strip" role="group" aria-label="Prices of similar listings">
        {e.p25 != null && e.p75 != null && (
          <div className="strip-iqr" style={{ left: x(e.p25), width: `calc(${x(e.p75)} - ${x(e.p25)})` }} />
        )}
        {e.median != null && <div className="strip-med" style={{ left: x(e.median) }} />}
        <div className="strip-cost" style={{ left: x(cost) }} title={`Your cost ${usdF(cost)}`} />
        {comps.map((c, i) => (
          <button
            key={c.id}
            className={`dot ${hover === i ? "on" : ""}`}
            style={{ left: x(c.price), top: `${18 + ((i * 37) % 5) * 7}px`, opacity: 0.35 + c.score * 0.65 }}
            onMouseEnter={() => setHover(i)}
            onFocus={() => setHover(i)}
            onMouseLeave={() => setHover(null)}
            aria-label={`${c.title}, ${usdF(c.price)}, title match ${(c.score * 100).toFixed(0)}%`}
          />
        ))}
        <div className="strip-axis mono"><span>$0</span><span>{usdF(Math.round(hi))}</span></div>
      </div>
      <p className="strip-detail mono" aria-live="polite">
        {shown ? <>{usdF(shown.price)} · {shown.title} · {COND[shown.condition]} · {(shown.score * 100).toFixed(0)}% match</> :
          <span className="muted">Hover or tab through the dots. Brighter dots match the title more closely.</span>}
      </p>
      <ol className="comp-list">
        {comps.slice(0, 5).map((c) => (
          <li key={c.id}>
            <span className="mono score">{(c.score * 100).toFixed(0)}%</span>
            <span className="t">{c.title}</span>
            <span className="mono">{usdF(c.price)}</span>
          </li>
        ))}
      </ol>
    </section>
  );
}
