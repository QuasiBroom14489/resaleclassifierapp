import { EXPLAIN } from "../../content/explain";

export default function ExplainBox({ ids }: { ids: string[] }) {
  return (
    <div className="explain">
      {ids.map((id) => {
        const e = EXPLAIN[id];
        if (!e) return null;
        return (
          <details key={id} className="ex">
            <summary>
              {e.title}
              {e.status === "draft-from-code" && import.meta.env.DEV && <span className="draft" title="Draft written from the code; to be replaced by Zane's README">draft</span>}
            </summary>
            {e.body.map((p, i) => <p key={i}>{p}</p>)}
            {e.complexity && <p className="mono cx">{e.complexity}</p>}
            <p className="faint mono src">{e.source}</p>
          </details>
        );
      })}
    </div>
  );
}
