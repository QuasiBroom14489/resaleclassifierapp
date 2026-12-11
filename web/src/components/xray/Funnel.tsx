import type { GradeResult, IntersectEv, TraceEvent } from "../../lib/types";
import ExplainBox from "./Explain";
import { RanBy } from "./Owner";

const logw = (n: number, max: number) => (n <= 0 ? 0 : Math.max(2, (Math.log10(n + 1) / Math.log10(max + 1)) * 100));

export default function Funnel({ inter, events, r, rows }: { inter: IntersectEv | null; events: TraceEvent[]; r: GradeResult; rows: number }) {
  const postings = events.filter((e) => e.t === "posting");
  const narrow = events.find((e) => e.t === "narrow");
  const capPct = 5;
  const maxDf = Math.max(1, ...postings.map((p) => p.df));
  return (
    <div className="xr-panel" id="xr-index">
      <div className="xr-head">
        <h3>Shelves and the word index</h3>
        <p className="muted">Each lookup returns a list of listing IDs. The lists get combined smallest first, so the grader never scans all {rows.toLocaleString()} listings.</p>
        <RanBy ran="AttributeIndex.search (search.py)" drawn="Funnel.tsx · the word-index bars, the narrowing (Jaccard + heap) and shelf widening are the AI grader's" />
      </div>
      {inter && (
        <>
          <p className="label">Filter lists (Zane's AttributeIndex.search on brand + category; the grader then merges condition ±1), log scale</p>
          <div className="funnel">
            {inter.order.map((li, k) => {
              const l = inter.lists[li];
              const max = Math.max(...inter.lists.map((x) => x.size), 1);
              return (
                <div className="fn-row" key={li}>
                  <span className="fn-k mono">{k + 1}. {l.filter} = <b>{l.key}</b></span>
                  <span className="fn-bar"><i style={{ width: `${logw(l.size, max)}%` }} /><s style={{ width: `${logw(inter.steps[k], max)}%` }} /></span>
                  <span className="fn-n mono">{l.size.toLocaleString()} <span className="faint">→</span> {inter.steps[k].toLocaleString()}</span>
                </div>
              );
            })}
          </div>
          <p className="legend mono muted"><i className="sw fn-list" /> list length <i className="sw fn-work" /> working set after intersecting</p>
        </>
      )}
      {postings.length > 0 && (
        <>
          <p className="label">Title words in the word index</p>
          <div className="funnel">
            {postings.map((p) => (
              <div className={`fn-row ${p.capped ? "capped" : ""}`} key={p.token}>
                <span className="fn-k mono">"{p.token}"</span>
                <span className="fn-bar"><i className={p.capped ? "hatch" : ""} style={{ width: `${logw(p.df, maxDf)}%` }} /></span>
                <span className="fn-n mono">{p.df.toLocaleString()}{p.capped ? <span className="faint"> · too common, skipped</span> : ""}</span>
              </div>
            ))}
          </div>
          <p className="muted small">Words found in more than {capPct}% of listings don't gather candidates, though they still count toward similarity.</p>
        </>
      )}
      {narrow && (
        <div className="narrow">
          <p className="label">Narrowing to comparables</p>
          <ol className="steps mono">
            <li><b>{narrow.pool.toLocaleString()}</b> on the shelf</li>
            <li><b>{narrow.candidates.toLocaleString()}</b> share an uncommon title word</li>
            <li><b>{narrow.passed.toLocaleString()}</b> are ≥ 20% similar (Jaccard)</li>
            <li><b>{r.comps.length}</b> kept by the size-{narrow.k} min-heap</li>
          </ol>
          {r.fallback.tried.length > 1 && (
            <p className="muted small">
              Widened the shelf {r.fallback.depth} time{r.fallback.depth > 1 ? "s" : ""}:{" "}
              {r.fallback.tried.map((t, i) => (
                <span key={i} className="mono crumb">{t.rung.brand ? `${t.rung.brand} · ` : ""}{t.rung.category} ({t.comps}){i < r.fallback.tried.length - 1 ? " → " : ""}</span>
              ))}
            </p>
          )}
        </div>
      )}
      <ExplainBox ids={["prefixes", "intersect", "bisect"]} />
    </div>
  );
}
