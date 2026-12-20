import React from "react";
import { PALETTE, tone } from "../theme";
import { at, reveal } from "../anim";
import { LayoutProps } from "./common";

export const ComparisonLayout: React.FC<LayoutProps> = ({ scene, t }) => {
  const cols = scene.columns ?? [];
  const w = (1620 - (cols.length - 1) * 34) / Math.max(1, cols.length);
  const first = Math.min(...cols.flatMap((c) => c.items.map((it, i) => at(it, i))), 0.6);
  const frame = reveal(t, Math.max(0, first - 0.6), 0.6);
  return (
    <div style={{ width: "100%", display: "flex", gap: 34, justifyContent: "center", alignItems: "stretch", opacity: frame }}>
      {cols.map((c, ci) => {
        const col = tone(c.status, (["blue", "green", "yellow"] as const)[ci % 3]);
        return (
          <div
            key={ci}
            style={{
              width: w, borderRadius: 26, border: `3px solid ${col}`, backgroundColor: `${col}12`, padding: 30,
              display: "flex", flexDirection: "column", gap: 26, boxShadow: `0 14px 34px ${PALETTE.shadow}`,
            }}
          >
            <div style={{ backgroundColor: col, color: "#fff", fontSize: 36, fontWeight: 800, textAlign: "center", padding: "14px 10px", borderRadius: 16 }}>
              {c.heading}
            </div>
            {c.items.map((it, i) => {
              const rv = reveal(t, at(it, i), 0.45);
              return (
                <div key={i} style={{ display: "flex", gap: 16, alignItems: "flex-start", opacity: rv, transform: `translateY(${(1 - rv) * 16}px)` }}>
                  <svg width={34} height={34} viewBox="0 0 24 24" fill="none" stroke={col} strokeWidth={3} strokeLinecap="round" strokeLinejoin="round" style={{ flexShrink: 0, marginTop: 4 }}>
                    <path d="m5 12.5 4.5 4.5L19 7" />
                  </svg>
                  <div style={{ fontSize: 32, lineHeight: 1.25 }}>{it.text}</div>
                </div>
              );
            })}
          </div>
        );
      })}
    </div>
  );
};
