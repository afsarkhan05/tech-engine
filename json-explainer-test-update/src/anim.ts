import { Easing, interpolate } from "remotion";

const clamp = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

/** 0 -> 1 over `dur` seconds starting at `at` (ease-out). */
export const reveal = (t: number, at: number, dur = 0.5) =>
  interpolate(t - at, [0, dur], [0, 1], { ...clamp, easing: Easing.out(Easing.cubic) });

/** Overshooting pop-in, 0 -> ~1.06 -> 1. */
export const pop = (t: number, at: number, dur = 0.55) =>
  interpolate(t - at, [0, dur * 0.6, dur], [0, 1.06, 1], { ...clamp, easing: Easing.out(Easing.cubic) });

/** Time an item appears; before compilation (no atSec) fall back to a simple stagger so Studio still previews. */
export const at = (item: { atSec?: number }, i: number) => item.atSec ?? 0.5 + i * 0.9;

export const niceMax = (v: number) => {
  const raw = v / 4;
  const mag = Math.pow(10, Math.floor(Math.log10(raw || 1)));
  for (const m of [1, 2, 2.5, 5, 10]) if (raw <= m * mag) return m * mag * 4;
  return v;
};

export const fmt = (n: number) =>
  Math.abs(n) >= 1000 ? Math.round(n).toLocaleString("en-US") : Number.isInteger(n) ? String(n) : n.toFixed(1);
