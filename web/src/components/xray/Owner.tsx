import { fnName, useProvenance, type CallCounts, type Who, type ZaneFn } from "../../lib/provenance";
import { url } from "../../lib/base";

const LABEL: Record<Who, string> = { zane: "Zane's code", ai: "Built with AI", mixed: "AI on Zane's HashMap" };

export function OwnerTag({ who, short = false }: { who: Who; short?: boolean }) {
  const text = short ? (who === "zane" ? "Zane" : who === "ai" ? "AI" : "AI + Zane") : LABEL[who];
  return <span className={`own own-${who}`}><i aria-hidden="true" />{text}</span>;
}

/** One line under a panel title: whose code produced the numbers, and who built the drawing. */
export function RanBy({ ran, ranWho = "zane", drawn }: { ran: string; ranWho?: Who; drawn: string }) {
  return (
    <p className="ranby small">
      <span><OwnerTag who={ranWho} short /> <span className="muted">ran</span> <code>{ran}</code></span>
      <span><OwnerTag who="ai" short /> <span className="muted">drew this view</span> <span className="faint mono">{drawn}</span></span>
    </p>
  );
}

export function Legend() {
  return (
    <p className="legend small" aria-label="Who built what">
      <span><OwnerTag who="zane" /> <span className="muted">hand-written for CSE 20312, run unmodified</span></span>
      <span><OwnerTag who="ai" /> <span className="muted">the grader, this site, and every visualization</span></span>
      <a href={url("/built")}>Who built what →</a>
    </p>
  );
}

export function SourceBlock({ fn, sha }: { fn: ZaneFn; sha?: string }) {
  return (
    <details className="src-view">
      <summary><code>{fn.qualname}</code> <span className="faint mono">{fn.file} · lines {fn.start}–{fn.end}</span></summary>
      <pre className="code"><code>{fn.source.split("\n").map((l, i) => (
        <span key={i} className="cl"><i className="ln">{fn.start + i}</i>{l || " "}{"\n"}</span>
      ))}</code></pre>
      <p className="faint small mono">Exactly as submitted{sha ? ` · commit ${sha.slice(0, 7)}` : ""} · read with git show, sha256-locked</p>
    </details>
  );
}

/** "Whose code ran": call counts from re-grading this listing under a profiler hook. */
export function WhoRan({ calls }: { calls: CallCounts | undefined }) {
  const prov = useProvenance();
  if (!calls) return null;
  const fns = Object.entries(calls.zane_by_fn).sort((a, b) => b[1] - a[1]);
  const byKey = new Map((prov?.functions ?? []).map((f) => [f.key, f]));
  const build = prov?.build_calls;
  return (
    <div className="xr-panel who-ran" id="xr-who">
      <div className="xr-head">
        <h3>Whose code ran</h3>
        <p className="muted">
          This listing was graded once more with a call counter switched on (Python's <code>sys.setprofile</code>), so every
          function call is sorted by who wrote it (a generator counts once). Nothing in Zane's code is wrapped or edited.
        </p>
      </div>
      <div className="who-split">
        <div className="who-n zane"><OwnerTag who="zane" /><b className="mono">{calls.zane.toLocaleString()}</b><span className="muted small">calls into his functions</span></div>
        <div className="who-n ai"><OwnerTag who="ai" /><b className="mono">{calls.ai.toLocaleString()}</b><span className="muted small">calls into the grader around them</span></div>
        {prov?.build_split && (
          <div className="who-n zane"><OwnerTag who="zane" /><b className="mono">{(prov.build_split.attribute_index / 1e6).toFixed(1)}M</b><span className="muted small">calls inside his AttributeIndex.build on page load (plus {(prov.build_split.keyword_index / 1e6).toFixed(1)}M from the AI word index into his HashMap)</span></div>
        )}
      </div>
      <p className="muted small">
        These are call counts, not time. One call to his <code>search</code> hands thousands of listing IDs to a set
        intersection that runs in C, while the grader makes many small calls (one per word and per candidate). The indexes
        every lookup reads were built when the page loaded: his <code>AttributeIndex.build</code>, plus the AI word index, which stores its words in his <code>HashMap</code>.
      </p>
      <p className="label">His functions this grade called</p>
      <ul className="fn-list">
        {fns.map(([k, n]) => {
          const f = byKey.get(k);
          return (
            <li key={k}>
              <span className="mono fn-n">×{n}</span>
              {f ? <SourceBlock fn={f} sha={prov?.lock.sha} /> : <code>{fnName(k)}</code>}
            </li>
          );
        })}
      </ul>
      {prov && (
        <p className="faint small">
          {prov.lock.all_ok ? "✓" : "✗"} His {prov.lock.files.length} vendored files match the sha256 hashes in <code>vendor/MANIFEST.json</code>
          {" "}(commit {prov.lock.sha.slice(0, 7)}). {prov.functions.filter((f) => !f.called).length} of his {prov.functions.length} functions
          are never called here: {prov.functions.filter((f) => !f.called).map((f) => f.qualname).join(", ")}.
        </p>
      )}
    </div>
  );
}
