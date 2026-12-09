import { FEES, maxAskFor, usd } from "../lib/econ";
import type { Catalog } from "../lib/types";

interface Props {
  econ: { est: number; fee: number; net: number; cost: number; profit: number; margin: number } | null;
  ask: number; // cents
  buyShip: number; // cents
  medianCents: number | null;
  preset: string;
  presets: Catalog["presets"];
  onAsk: (cents: number) => void;
  onPreset: (id: string) => void;
}

export default function WhatIf({ econ, ask, buyShip, medianCents, preset, presets, onAsk, onPreset }: Props) {
  if (!econ || medianCents == null) return null;
  const rows = [
    { label: "Likely resale (median)", v: econ.est, kind: "pos" },
    { label: `${presets.find((p) => p.id === preset)?.label ?? preset} fee`, v: -econ.fee, kind: "neg" },
    { label: "What you pay (ask + shipping)", v: -econ.cost, kind: "neg" },
  ];
  const max = Math.max(econ.est, econ.cost, 1);
  const sliderMax = Math.max(Math.round(medianCents * 2 / 100), Math.round(ask / 100) + 10, 20);
  const p = presets.find((x) => x.id === preset);
  const asks = (["A", "B", "C"] as const).map((g) => [g, maxAskFor(g, econ.net, buyShip)] as const);
  return (
    <section className="card whatif" aria-labelledby="wi-title">
      <div className="row-between">
        <h2 id="wi-title" className="label">Where the money goes</h2>
        <label className="preset">
          <span className="sr-only">Marketplace</span>
          <select value={preset} onChange={(e) => onPreset(e.target.value)}>
            {presets.map((x) => <option key={x.id} value={x.id}>{x.label}</option>)}
          </select>
        </label>
      </div>
      <div className="wf">
        {rows.map((r) => (
          <div className="wf-row" key={r.label}>
            <span className="wf-label">{r.label}</span>
            <span className="wf-bar"><i className={r.kind} style={{ width: `${(Math.abs(r.v) / max) * 100}%` }} /></span>
            <span className="wf-v mono">{usd(r.v)}</span>
          </div>
        ))}
        <div className="wf-row total">
          <span className="wf-label">Profit</span>
          <span className="wf-bar"><i className={econ.profit >= 0 ? "pos" : "neg"} style={{ width: `${(Math.abs(econ.profit) / max) * 100}%` }} /></span>
          <span className={`wf-v mono ${econ.profit >= 0 ? "pos-t" : "neg-t"}`}>{usd(econ.profit)}</span>
        </div>
      </div>
      <div className="slider">
        <label htmlFor="ask-slider" className="row-between">
          <span>What if you paid…</span>
          <span className="mono">{usd(ask, 0)}</span>
        </label>
        <input id="ask-slider" type="range" min={1} max={sliderMax} step={1} value={Math.round(ask / 100)}
          onChange={(e) => onAsk(Number(e.target.value) * 100)} />
      </div>
      <p className="max-asks mono">
        {asks.map(([g, v]) => (
          <span key={g}><b style={{ color: `var(--${g})` }}>{g}</b> if you pay ≤ {v ? usd(v) : "not reachable"}</span>
        ))}
      </p>
      {p && (
        <p className="faint fee-src">
          {p.summary}. <a href={p.source} rel="noopener">Source</a>{p.as_of ? `, as of ${p.as_of}` : ""}{p.verified ? "" : " (unverified)"}.
        </p>
      )}
    </section>
  );
}

export { FEES };
