import type { GradeResult, Letter } from "../lib/types";
import { usd, usdF } from "../lib/econ";

export const SHAPE: Record<Letter, string> = { A: "◆", B: "●", C: "■", D: "▲", F: "✕" };
export const WORD: Record<Letter, string> = {
  A: "Great flip", B: "Good flip", C: "Thin margin", D: "Barely breaks even", F: "Likely loses money",
};

interface Props {
  r: GradeResult;
  econ: { letter: Letter; profit: number; margin: number; cost: number } | null;
  band: [Letter, Letter] | null;
  xray: boolean;
  onJump?: (stage: string) => void;
}

export default function GradeCard({ r, econ, band, xray, onJump }: Props) {
  const q = r.query;
  const est = r.estimate;
  const L = econ?.letter ?? null;
  const conf = r.confidence;
  const jump = (s: string) => (xray && onJump ? () => onJump(s) : undefined);
  return (
    <section className="card grade-card" aria-labelledby="grade-title" style={L ? ({ ["--g" as any]: `var(--${L})` }) : undefined}>
      <div className="gc-head">
        <p className="muted gc-listing">
          {q.title}{q.brand ? ` · ${q.brand}` : ""} · ask {usdF(q.ask)}{q.buy_ship ? ` + ${usdF(q.buy_ship)} ship` : ""}
        </p>
        <span className={`conf conf-${conf.level.toLowerCase()}`} title={conf.reasons.join(" · ")}>
          {conf.level === "Insufficient" ? "Not enough data" : `${conf.level} confidence`}
        </span>
      </div>
      {L ? (
        <>
          <div className="gc-main">
            <button className={`letter ${xray ? "jumpable" : ""}`} onClick={jump("make")} aria-label={`Grade ${L}`} tabIndex={xray ? 0 : -1}>
              <span className="glyph" aria-hidden="true">{SHAPE[L]}</span>
              <span id="grade-title">{L}</span>
            </button>
            <div className="gc-numbers">
              <p className="gc-word">{WORD[L]}</p>
              <p className="gc-profit">
                <span className={econ!.profit >= 0 ? "pos" : "neg"}>{usd(econ!.profit)}</span> profit ·{" "}
                <strong>{(econ!.margin * 100).toFixed(0)}%</strong> margin
              </p>
              {band && <p className="muted">{band[0] === band[1] ? `Still ${band[0]} anywhere in the likely price range` : `Could land anywhere from ${band[0]} to ${band[1]}, depending on the sale price`}</p>}
            </div>
          </div>
          <RangeBar est={est} cost={econ!.cost / 100} onClick={jump("worth")} />
          <p className="gc-reason muted">
            <span className="faint">Why {conf.level.toLowerCase()}:</span> {conf.reasons[0]}
            {r.fallback.depth > 0 && <> · searched <em>{r.fallback.rung.category}</em>{r.fallback.rung.brand ? ` for ${r.fallback.rung.brand}` : ""}</>}
          </p>
        </>
      ) : (
        <div className="gc-insufficient">
          <p className="gc-word">Not enough comparable listings</p>
          <p className="muted">{conf.reasons[0]}. Try a shorter title, a broader category, or leave the brand blank.</p>
        </div>
      )}
    </section>
  );
}

export function RangeBar({ est, cost, onClick }: { est: GradeResult["estimate"]; cost: number; onClick?: () => void }) {
  if (est.p25 == null || est.median == null || est.p75 == null) return null;
  const lo = Math.min(est.min ?? est.p25, cost) * 0.9;
  const hi = Math.max(est.p75 * 1.35, cost * 1.15, est.median * 1.5);
  const x = (v: number) => `${Math.max(0, Math.min(100, ((v - lo) / (hi - lo)) * 100))}%`;
  return (
    <div className={`range ${onClick ? "jumpable" : ""}`} onClick={onClick} role="img"
      aria-label={`Middle half of similar listings priced ${usdF(est.p25)} to ${usdF(est.p75)}, median ${usdF(est.median)}; your cost ${usdF(cost)}`}>
      <div className="range-track">
        <div className="range-iqr" style={{ left: x(est.p25), width: `calc(${x(est.p75)} - ${x(est.p25)})` }} />
        <div className="range-med" style={{ left: x(est.median) }} />
        <div className="range-cost" style={{ left: x(cost) }} />
      </div>
      <div className="range-labels mono">
        <span style={{ left: x(est.p25) }}>{usdF(est.p25)}</span>
        <span className="med" style={{ left: x(est.median) }}>median {usdF(est.median)}</span>
        <span style={{ left: x(est.p75) }}>{usdF(est.p75)}</span>
      </div>
      <p className="range-legend mono muted">
        <i className="sw iqr" /> middle half of {est.n} similar listings <i className="sw cost" /> your cost {usdF(cost)}
      </p>
    </div>
  );
}
