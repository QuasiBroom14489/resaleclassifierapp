// Who built what. The numbers come from tools/export_provenance.py (measured, not hand-written);
// the stage owners below are the one hand-kept map, and each names the file that does the work.
import { useEffect, useState } from "react";
import { url } from "./base";

export type Who = "zane" | "ai" | "mixed";

export interface CallCounts { zane: number; ai: number; zane_by_fn: Record<string, number> }

export interface ZaneFn { file: string; qualname: string; key: string; start: number; end: number; source: string; called: boolean }

export interface Provenance {
  submission: { repo: string; docs_sha: string; ai_note: string; ai_note_source: string };
  files: { owner: "zane" | "ai"; group: string; label: string; files: number; lines: number; paths: string[] }[];
  functions: ZaneFn[];
  build_calls: CallCounts;
  build_split: { attribute_index: number; keyword_index: number };
  example_calls: Record<string, { grade: CallCounts; race: CallCounts }>;
  lock: { source: string; sha: string; files: { path: string; sha256: string; ok: boolean }[]; all_ok: boolean };
  commits: { total: number; ai_coauthored: number };
}

export const STAGE_OWNER: Record<string, { who: Who; what: string }> = {
  words: { who: "ai", what: "grader/tokenize.py" },
  word_index: { who: "mixed", what: "AI's word index (grader/market.py), stored in Zane's HashMap" },
  shelves: { who: "mixed", what: "AI fallback ladder + condition ±1 merge (grader/pipeline.py); each lookup is Zane's AttributeIndex.search (search.py)" },
  narrowing: { who: "ai", what: "Jaccard similarity + top-k heap (grader/pipeline.py)" },
  worth: { who: "zane", what: "Zane's priceStats (pricing.py)" },
  make: { who: "ai", what: "fees, profit, grade (grader/fees.py, economics.py)" },
  how_sure: { who: "ai", what: "confidence (grader/confidence.py)" },
};

let cache: Promise<Provenance | null> | null = null;
export function loadProvenance(): Promise<Provenance | null> {
  cache ??= fetch(url("/data/provenance.json")).then((r) => (r.ok ? r.json() : null)).catch(() => null);
  return cache;
}

export function useProvenance(): Provenance | null {
  const [p, setP] = useState<Provenance | null>(null);
  useEffect(() => { loadProvenance().then(setP); }, []);
  return p;
}

/** "hashmap.py:HashMap.get" -> "HashMap.get" */
export const fnName = (key: string) => key.split(":")[1] ?? key;
