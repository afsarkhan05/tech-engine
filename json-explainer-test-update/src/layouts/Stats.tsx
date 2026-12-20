import React from "react";
import { PALETTE, tone } from "../theme";
import { at, pop, reveal } from "../anim";
import { LayoutProps } from "./common";

/** Big-number cards. A "before" value is struck through, then morphs into the new value. */
export const StatsLayout: React.FC<LayoutProps> = ({ scene, t }) => {
  const stats = scene.stats ?? [];
  const n = stats.length;
  const cardW = Math.min(480, (1560 - (n - 1) * 36) / n);
  const big = n <= 2 ? 120 : n === 3 ? 96 : 76;
  return (
    <div style={{ width: "100%", display: "flex", gap: 36, justifyContent: "center" }}>
      {stats.map((s, i) => {
        const a = at(s, i);
        const c = tone(s.status);
        const k = t - a;
        const showBefore = !!s.before;
        const beforeOpacity = showBefore ? 1 - reveal(t, a + 1.0, 0.35) : 0;
        const valueOpacity = showBefore ? reveal(t, a + 1.0, 0.45) : reveal(t, a + 0.1, 0.4);
        const strike = reveal(t, a + 0.45, 0.4);
        const good = s.deltaGood ?? !String(s.delta ?? "").startsWith("+");
        const dc = good ? PALETTE.green : PALETTE.red;
        return (
          <div
            key={i}
            style={{
              width: cardW, minHeight: 380, borderRadius: 28, border: `3px solid ${c}`, backgroundColor: `${c}14`,
              display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "center",
              padding: "36px 28px", gap: 22, boxShadow: `0 14px 34px ${PALETTE.shadow}`,
              opacity: k < 0 ? 0 : reveal(t, a, 0.4), transform: `scale(${k < 0 ? 0.9 : pop(t, a)})`,
            }}
          >
            <div style={{ position: "relative", height: big * 1.15, display: "flex", alignItems: "center", justifyContent: "center", width: "100%" }}>
              {showBefore && (
                <div style={{ position: "absolute", fontSize: big, fontWeight: 900, color: PALETTE.red, opacity: beforeOpacity, whiteSpace: "nowrap" }}>
                  {s.before}
                  <div style={{ position: "absolute", left: -10, top: "52%", height: 7, width: `${strike * 108}%`, backgroundColor: PALETTE.red, borderRadius: 4 }} />
                </div>
              )}
              <div style={{ fontSize: big, fontWeight: 900, color: c, opacity: valueOpacity, whiteSpace: "nowrap" }}>{s.value}</div>
            </div>
            {s.label && <div style={{ fontSize: 30, textAlign: "center", lineHeight: 1.25 }}>{s.label}</div>}
            {s.delta && (
              <div
                style={{
                  fontSize: 26, fontWeight: 800, backgroundColor: dc, color: "#fff", padding: "6px 22px", borderRadius: 999,
                  opacity: reveal(t, a + (showBefore ? 1.3 : 0.4), 0.4),
                }}
              >
                {s.delta}
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};
