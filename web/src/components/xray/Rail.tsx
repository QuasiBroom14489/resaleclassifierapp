import type { GradeResult, TraceEvent } from "../../lib/types";
import { STAGE_OWNER } from "../../lib/provenance";
import { OwnerTag, RanBy } from "./Owner";

export const STAGES = [
  { id: "words", name: "Words", panel: "xr-words" },
  { id: "word_index", name: "Word index", panel: "xr-hash" },
  { id: "shelves", name: "Shelves", panel: "xr-index" },
  { id: "narrowing", name: "Narrowing", panel: "xr-index" },
  { id: "worth", name: "What it's worth", panel: "xr-worth" },
  { id: "make", name: "What you'd make", panel: "xr-worth" },
  { id: "how_sure", name: "How sure", panel: "xr-worth" },
];

export default function Rail({ r, events }: { r: GradeResult; events: TraceEvent[] }) {
  const tokens = events.find((e) => e.t === "tokens");
  const narrow = events.find((e) => e.t === "narrow");
  const lookups = events.filter((e) => e.t === "lookup").length;
  const counts: Record<string, string> = {
    words: tokens ? `${tokens.kept.length} kept` : "",
    word_index: `${lookups} lookups`,
    shelves: narrow ? `${narrow.pool.toLocaleString()} listings` : "",
    narrowing: narrow ? `${narrow.candidates.toLocaleString()} → ${r.comps.length}` : "",
    worth: r.estimate.median != null ? `$${r.estimate.median}` : "n/a",
    make: r.letter ?? "n/a",
    how_sure: r.confidence.level,
  };
  const go = (id: string) => document.getElementById(id)?.scrollIntoView({ behavior: "smooth", block: "start" });
  return (
    <nav className="rail" aria-label="Pipeline stages">
      {STAGES.map((s, i) => (
        <button key={s.id} className={`stage by-${STAGE_OWNER[s.id].who}`} onClick={() => go(s.panel)} style={{ animationDelay: `${i * 70}ms` }}
          title={STAGE_OWNER[s.id].what}>
          <span className="st-n mono">{i + 1} <OwnerTag who={STAGE_OWNER[s.id].who} short /></span>
          <span className="st-name">{s.name}</span>
          <span className="st-c mono">{counts[s.id]}</span>
        </button>
      ))}
      <span className="rail-ms mono" title="Untraced grading time">{r.ms.toFixed(1)} ms total</span>
    </nav>
  );
}

export function WordsPanel({ events }: { events: TraceEvent[] }) {
  const t = events.find((e) => e.t === "tokens");
  if (!t) return null;
  return (
    <div className="xr-panel" id="xr-words">
      <div className="xr-head">
        <h3>Words</h3>
        <p className="muted">The title is lowercased, accents are folded, and it's split into words. Common filler words and single letters are dropped, but numbers stay ("iPhone 7" shouldn't match an iPhone 6).</p>
        <RanBy ran="tokenize (grader/tokenize.py)" ranWho="ai" drawn="Rail.tsx" />
      </div>
      <p className="mono raw">"{t.raw}"</p>
      <div className="toks">
        {t.kept.map((k: string) => <span key={k} className="tok kept">{k}</span>)}
        {t.dropped.map((d: any, i: number) => <span key={i} className="tok dropped" title={d.why}>{d.tok} <i>{d.why}</i></span>)}
      </div>
    </div>
  );
}
