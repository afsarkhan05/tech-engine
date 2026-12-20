import React from "react";
import { PALETTE } from "../theme";
import { at, reveal } from "../anim";
import { LayoutProps } from "./common";

export const BulletsLayout: React.FC<LayoutProps> = ({ scene, t }) => {
  const pts = scene.points ?? [];
  const lastShown = pts.reduce((acc, p, i) => (t >= at(p, i) ? i : acc), -1);
  return (
    <div style={{ width: "100%", maxWidth: 1400, margin: "0 auto", display: "flex", flexDirection: "column", gap: 24 }}>
      {pts.map((p, i) => {
        const a = at(p, i);
        const rv = reveal(t, a, 0.5);
        const active = i === lastShown;
        return (
          <div
            key={i}
            style={{
              display: "flex", alignItems: "center", gap: 28, padding: "24px 34px", borderRadius: 20,
              backgroundColor: PALETTE.card, border: `2px solid ${active ? PALETTE.green : PALETTE.border}`,
              boxShadow: active ? `0 0 28px ${PALETTE.green}33` : `0 8px 22px ${PALETTE.shadow}`,
              opacity: rv * (active || i > lastShown ? 1 : 0.8), transform: `translateX(${(1 - rv) * 60}px)`,
            }}
          >
            <div
              style={{
                width: 58, height: 58, borderRadius: "50%", backgroundColor: PALETTE.green, color: "#0F172A",
                fontSize: 30, fontWeight: 800, display: "flex", alignItems: "center", justifyContent: "center", flexShrink: 0,
              }}
            >
              {i + 1}
            </div>
            <div style={{ fontSize: 42, fontWeight: 600, lineHeight: 1.2 }}>{p.text}</div>
          </div>
        );
      })}
    </div>
  );
};
