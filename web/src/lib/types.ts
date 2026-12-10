export type Letter = "A" | "B" | "C" | "D" | "F";

export interface Query {
  title: string;
  category: string;
  ask: number;
  brand?: string;
  condition?: number | null;
  buy_ship?: number;
  resale_label?: number;
  ship_charged?: number;
  preset?: string;
}

export interface Comp {
  id: number; score: number; price: number; title: string; brand: string; condition: number; category: string;
}

export interface Econ {
  est: number; ship_charged: number; fee: number; resale_label: number; net: number;
  cost: number; profit: number; margin: number; letter: Letter;
}

export interface Rung { brand: string | null; category: string }

export interface GradeResult {
  query: Query;
  tokens: string[];
  fallback: { depth: number; rung: Rung; tried: { depth: number; rung: Rung; pool: number; candidates: number; passed: number; comps: number }[] };
  comps: Comp[];
  preset: { id: string; label: string; summary: string; source: string; as_of: string };
  confidence: { level: "High" | "Medium" | "Low" | "Insufficient"; limiting: string; reasons: string[]; factors?: Record<string, string> };
  estimate: { n: number; median: number | null; p25: number | null; p75: number | null; min: number | null; max: number | null };
  letter: Letter | null;
  band: [Letter, Letter] | null;
  econ: Econ | null;
  max_ask: Record<"A" | "B" | "C", number | null> | null;
  ms: number;
}

export interface Probe { slot: number; state: "occupied" | "match" | "empty" | "tombstone"; key?: string }

export interface LookupEv {
  seq?: number; stage?: string; t?: "lookup";
  map: string; key: string; steps: [string, number][]; hash: number; capacity: number; home: number;
  probes: Probe[]; window_lo: number; window: ("empty" | "occupied" | "tombstone")[]; found: boolean; postings: number;
}

export interface IntersectEv {
  lists: { filter: string; key: string; size: number }[]; order: number[]; steps: number[]; out: number;
}

export interface TraceEvent { seq: number; stage: string; t: string; [k: string]: any }

export interface GradeOut {
  result: GradeResult; events: TraceEvent[]; stage_ms_traced?: Record<string, number>;
  calls?: { zane: number; ai: number; zane_by_fn: Record<string, number> };
}

export interface RaceOut {
  filters: Record<string, any>; matches: number; indexed_ms: number; linear_ms: number; rows: number; intersect: IntersectEv;
}

export interface Catalog {
  brands: [string, number][];
  categories: Record<string, Record<string, Record<string, {}>>>;
  presets: { id: string; label: string; summary: string; source: string; as_of: string; verified: boolean }[];
}

export interface MarketStats {
  rows: number;
  maps: Record<string, { capacity: number; live: number; load: number }>;
  build_ms: Record<string, number>;
}

export interface Example { id: string; label: string; query: Query; out: GradeOut; race: RaceOut }
