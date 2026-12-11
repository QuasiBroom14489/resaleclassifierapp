import { useEffect, useMemo, useRef, useState } from "react";
import type { Catalog, Example, Query } from "../lib/types";

interface Props {
  catalog: Catalog | null;
  examples: Example[];
  activeExample: string | null;
  busy: boolean;
  engineReady: boolean;
  onExample: (ex: Example) => void;
  onSubmit: (q: Query) => void;
}

const CONDITIONS = [
  [1, "New"], [2, "Like new"], [3, "Good"], [4, "Fair"], [5, "Poor"],
] as const;

export default function ListingForm({ catalog, examples, activeExample, busy, engineReady, onExample, onSubmit }: Props) {
  const [title, setTitle] = useState("");
  const [brand, setBrand] = useState("");
  const [c1, setC1] = useState("");
  const [c2, setC2] = useState("");
  const [c3, setC3] = useState("");
  const [cond, setCond] = useState<number | null>(3);
  const [ask, setAsk] = useState("");
  const [ship, setShip] = useState("");
  const [err, setErr] = useState<string | null>(null);

  const tree = catalog?.categories ?? {};
  const l1 = Object.keys(tree).sort();
  const l2 = c1 ? Object.keys(tree[c1] ?? {}).sort() : [];
  const l3 = c1 && c2 ? Object.keys(tree[c1]?.[c2] ?? {}).sort() : [];
  const brands = useMemo(() => (catalog?.brands ?? []).slice(0, 1500).map(([b]) => b), [catalog]);

  const fill = (ex: Example) => {
    const q = ex.query;
    setTitle(q.title); setBrand(q.brand ?? "");
    const [a, b, c] = q.category.split("/");
    setC1(a ?? ""); setC2(b ?? ""); setC3(c ?? "");
    setCond(q.condition ?? null); setAsk(String(q.ask)); setShip(q.buy_ship ? String(q.buy_ship) : "");
    setErr(null);
    onExample(ex);
  };

  const seeded = useRef(false);
  useEffect(() => {
    if (seeded.current || !examples.length) return;
    seeded.current = true;
    const ex = examples.find((x) => x.id === activeExample) ?? examples[0];
    const q = ex.query;
    setTitle(q.title); setBrand(q.brand ?? "");
    const [a, b, c] = q.category.split("/");
    setC1(a ?? ""); setC2(b ?? ""); setC3(c ?? "");
    setCond(q.condition ?? null); setAsk(String(q.ask)); setShip(q.buy_ship ? String(q.buy_ship) : "");
  }, [examples, activeExample]);

  const submit = (e: React.FormEvent) => {
    e.preventDefault();
    const a = Number(ask);
    if (!title.trim()) return setErr("Enter a title, like the one on the listing.");
    if (!c1) return setErr("Pick at least a top-level category.");
    if (!(a > 0)) return setErr("Enter the asking price.");
    if (ship && !(Number(ship) >= 0)) return setErr("Shipping can't be negative.");
    setErr(null);
    onSubmit({
      title: title.trim(), brand: brand.trim(), category: [c1, c2, c3].filter(Boolean).join("/"),
      condition: cond, ask: a, buy_ship: Number(ship) || 0,
    });
  };

  return (
    <section className="card form" aria-labelledby="form-title">
      <h2 id="form-title" className="label">Grade a listing</h2>
      <div className="chips" role="group" aria-label="Example listings">
        {examples.map((ex) => (
          <button key={ex.id} type="button" className={`chip ${activeExample === ex.id ? "on" : ""}`} onClick={() => fill(ex)}>
            {ex.label} <span className="chip-g" style={{ color: `var(--${ex.out.result.letter ?? "C"})` }}>{ex.out.result.letter ?? "?"}</span>
          </button>
        ))}
      </div>
      <form onSubmit={submit} noValidate>
        <label>
          <span>Title</span>
          <input type="text" value={title} onChange={(e) => { setTitle(e.target.value); setErr(null); }} placeholder="Nike Air Max 90" autoComplete="off" />
        </label>
        <label>
          <span>Brand <em className="faint">optional</em></span>
          <input type="text" list="brand-list" value={brand} onChange={(e) => setBrand(e.target.value)} placeholder="Nike" autoComplete="off" />
          <datalist id="brand-list">{brands.map((b) => <option key={b} value={b} />)}</datalist>
        </label>
        <fieldset className="cats">
          <legend>Category</legend>
          <select aria-label="Top-level category" value={c1} onChange={(e) => { setC1(e.target.value); setC2(""); setC3(""); setErr(null); }}>
            <option value="">Choose…</option>
            {l1.map((c) => <option key={c}>{c}</option>)}
          </select>
          <select aria-label="Subcategory" value={c2} disabled={!l2.length} onChange={(e) => { setC2(e.target.value); setC3(""); }}>
            <option value="">Any</option>
            {l2.map((c) => <option key={c}>{c}</option>)}
          </select>
          <select aria-label="Sub-subcategory" value={c3} disabled={!l3.length} onChange={(e) => setC3(e.target.value)}>
            <option value="">Any</option>
            {l3.map((c) => <option key={c}>{c}</option>)}
          </select>
        </fieldset>
        <fieldset className="conds">
          <legend>Condition</legend>
          <div className="seg" role="radiogroup" aria-label="Condition">
            {CONDITIONS.map(([v, l]) => (
              <button key={v} type="button" role="radio" aria-checked={cond === v} className={cond === v ? "on" : ""} onClick={() => setCond(v)}>{l}</button>
            ))}
          </div>
        </fieldset>
        <div className="two">
          <label>
            <span>Asking price</span>
            <input type="number" inputMode="decimal" min="0" step="0.01" value={ask} onChange={(e) => { setAsk(e.target.value); setErr(null); }} placeholder="25" />
          </label>
          <label>
            <span>Shipping to you</span>
            <input type="number" inputMode="decimal" min="0" step="0.01" value={ship} onChange={(e) => setShip(e.target.value)} placeholder="0" />
          </label>
        </div>
        {err && <p className="err" role="alert">{err}</p>}
        <button className="primary" type="submit" disabled={busy}>
          {busy ? "Grading…" : engineReady ? "Grade it" : "Grade it (engine warming up)"}
        </button>
      </form>
    </section>
  );
}
