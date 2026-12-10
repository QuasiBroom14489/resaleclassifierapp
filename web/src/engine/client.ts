import type { GradeOut, LookupEv, MarketStats, Query, RaceOut } from "../lib/types";
import { url } from "../lib/base";

export type EngineStatus =
  | { state: "idle" | "loading-python" | "loading-code" | "loading-data" | "building-index" }
  | { state: "ready"; stats: MarketStats; timing: Record<string, number>; submission_sha: string }
  | { state: "error"; error: string };

type Listener = (s: EngineStatus) => void;

class Engine {
  private worker: Worker | null = null;
  private seq = 0;
  private pending = new Map<number, { resolve: (v: any) => void; reject: (e: Error) => void }>();
  private listeners = new Set<Listener>();
  status: EngineStatus = { state: "idle" };

  start() {
    if (this.worker || typeof window === "undefined") return;
    try {
      this.worker = new Worker(url("/engine/worker.mjs"), { type: "module" });
    } catch (e: any) {
      this.set({ state: "error", error: String(e?.message || e) });
      return;
    }
    this.worker.onmessage = (ev) => {
      const m = ev.data;
      if (m.status) {
        if (m.status === "ready") this.set({ state: "ready", stats: m.stats, timing: m.timing, submission_sha: m.submission_sha });
        else if (m.status === "error") this.set({ state: "error", error: m.error });
        else this.set({ state: m.status });
        return;
      }
      const p = this.pending.get(m.id);
      if (!p) return;
      this.pending.delete(m.id);
      m.ok ? p.resolve(m.value) : p.reject(new Error(m.error));
    };
    this.worker.onerror = (e) => this.set({ state: "error", error: e.message || "worker failed" });
  }

  private set(s: EngineStatus) {
    this.status = s;
    this.listeners.forEach((l) => l(s));
  }

  subscribe(l: Listener) {
    this.listeners.add(l);
    l(this.status);
    return () => this.listeners.delete(l);
  }

  private call<T>(fn: string, ...args: any[]): Promise<T> {
    this.start();
    return new Promise((resolve, reject) => {
      const id = ++this.seq;
      this.pending.set(id, { resolve, reject });
      this.worker!.postMessage({ id, fn, args });
    });
  }

  grade(q: Query) { return this.call<GradeOut>("grade", q); }
  race(filters: Record<string, any>, repeats = 3) { return this.call<RaceOut>("race", filters, repeats); }
  lookup(map: string, key: string) { return this.call<LookupEv>("lookup", map, key); }
}

export const engine = new Engine();
