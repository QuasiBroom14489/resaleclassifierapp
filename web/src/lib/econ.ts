// TypeScript twin of grader/fees.py + grader/economics.py (cents), so the what-if slider
// works before Pyodide loads. Golden-tested against the Python in scripts/econ.test.mjs.
import type { Letter } from "./types";

const pct = (cents: number, rate: number) => Math.round(cents * rate);
// Python's round() is banker's rounding; match it for .5 cases.
function pyRound(x: number) {
  const r = Math.round(x);
  return Math.abs(x % 1) === 0.5 && r % 2 !== 0 ? r - 1 : r;
}
const ppct = (cents: number, rate: number) => pyRound(cents * rate);

export const FEES: Record<string, (item: number, ship: number) => number> = {
  mercari: (item, ship) => ppct(item + ship, 0.1),
  ebay: (item, ship) => {
    const total = item + ship;
    return ppct(Math.min(total, 750_000), 0.136) + ppct(Math.max(total - 750_000, 0), 0.0235) + (total > 1_000 ? 40 : 30);
  },
  poshmark: (item) => (item < 1_500 ? 295 : ppct(item, 0.2)),
  depop: (item, ship) => ppct(item + ship, 0.033) + 45,
};
void pct;

const CUTOFFS: [Letter, number][] = [["A", 0.4], ["B", 0.25], ["C", 0.1], ["D", 0]];
export const ORDER: Letter[] = ["A", "B", "C", "D", "F"];

export function letter(margin: number): Letter {
  const m = Math.round(margin * 1e4) / 1e4;
  for (const [g, t] of CUTOFFS) if (m >= t) return g;
  return "F";
}

export interface EconIn { est: number; ask: number; buyShip: number; preset: string; shipCharged?: number; resaleLabel?: number }

export function economics({ est, ask, buyShip, preset, shipCharged = 0, resaleLabel = 0 }: EconIn) {
  const fee = FEES[preset](est, shipCharged);
  const net = est + shipCharged - fee - resaleLabel;
  const cost = ask + buyShip;
  const profit = net - cost;
  const margin = cost > 0 ? profit / cost : 0;
  return { est, fee, net, cost, profit, margin, letter: letter(margin) };
}

export function maxAskFor(target: "A" | "B" | "C", net: number, buyShip: number): number | null {
  const t = CUTOFFS.find(([g]) => g === target)![1];
  const v = Math.trunc(net / (1 + t)) - buyShip;
  return v > 0 ? v : null;
}

export const cents = (x: number) => Math.round(x * 100);
export const usd = (c: number | null | undefined, digits = 2) =>
  c == null ? "n/a" : (c < 0 ? "−$" : "$") + (Math.abs(c) / 100).toFixed(digits);
export const usdF = (x: number | null | undefined) => (x == null ? "n/a" : "$" + x.toFixed(2).replace(/\.00$/, ""));
