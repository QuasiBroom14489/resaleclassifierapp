import { EXPLAIN } from "../../content/explain";
import { OwnerTag } from "./Owner";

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
              {e.status === "from-readme"
                ? <span className="ex-who"><OwnerTag who="zane" short /> in his words</span>
                : <span className="ex-who"><OwnerTag who="ai" short /> summary of his code</span>}
            </summary>
            {e.status === "from-readme"
              ? <blockquote className="ex-quote">{e.body.map((p, i) => <p key={i}>{p}</p>)}</blockquote>
              : e.body.map((p, i) => <p key={i}>{p}</p>)}
            {e.complexity && <p className="mono cx">{e.complexity}</p>}
            <p className="faint mono src">{e.source}</p>
          </details>
        );
      })}
    </div>
  );
}
