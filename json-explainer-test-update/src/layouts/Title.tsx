import React from "react";
import { NodeIcon } from "../icons";
import { PALETTE, tone } from "../theme";
import { pop, reveal } from "../anim";
import { ThemeColor } from "../types";
import { LayoutProps } from "./common";

const CHIP_COLORS: ThemeColor[] = ["green", "blue", "yellow", "red"];
const TILE_COLORS: ThemeColor[] = ["green", "yellow", "blue"];

/** Cold open / hook: big title, subtitle, technology chips and three icon tiles. */
export const TitleLayout: React.FC<LayoutProps> = ({ scene, t, data }) => {
  const icons = (scene.icons ?? ["server", "queue", "db"]).slice(0, 3);
  const titleP = reveal(t, 0.15, 0.7);
  return (
    <div style={{ width: "100%", display: "flex", alignItems: "center", justifyContent: "space-between", padding: "0 30px" }}>
      <div style={{ maxWidth: 1050 }}>
        <div style={{ fontSize: 22, letterSpacing: 4, fontWeight: 700, color: PALETTE.green, opacity: reveal(t, 0, 0.4) }}>
          {(data.channelName ?? data.topic).toUpperCase()}
        </div>
        <div style={{ width: 130 * reveal(t, 0.05, 0.5), height: 10, borderRadius: 5, backgroundColor: PALETTE.green, margin: "22px 0 30px" }} />
        <div
          style={{
            fontSize: 100, fontWeight: 900, lineHeight: 1.04, letterSpacing: -2,
            opacity: titleP, transform: `translateY(${(1 - titleP) * 34}px)`,
          }}
        >
          {scene.title}
        </div>
        {scene.subtitle && (
          <div style={{ fontSize: 36, color: PALETTE.muted, marginTop: 26, opacity: reveal(t, 0.7, 0.5), transform: `translateY(${(1 - reveal(t, 0.7, 0.5)) * 16}px)` }}>
            {scene.subtitle}
          </div>
        )}
        <div style={{ display: "flex", gap: 16, marginTop: 44, flexWrap: "wrap" }}>
          {(scene.tags ?? []).slice(0, 5).map((tag, i) => {
            const c = tone(CHIP_COLORS[i % CHIP_COLORS.length]);
            return (
              <span
                key={tag}
                style={{
                  fontSize: 24, fontWeight: 700, color: c, border: `2px solid ${c}`, backgroundColor: `${c}1A`,
                  padding: "8px 22px", borderRadius: 999, opacity: reveal(t, 1.1 + i * 0.22, 0.4),
                  transform: `scale(${0.9 + 0.1 * reveal(t, 1.1 + i * 0.22, 0.4)})`,
                }}
              >
                {tag}
              </span>
            );
          })}
        </div>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 26, alignItems: "center", paddingRight: 60 }}>
        {icons.map((kind, i) => {
          const c = tone(TILE_COLORS[i]);
          return (
            <div
              key={i}
              style={{
                width: 190, height: 190, borderRadius: 38, border: `4px solid ${c}`, backgroundColor: PALETTE.card,
                display: "flex", alignItems: "center", justifyContent: "center",
                marginLeft: i === 1 ? -100 : 0, boxShadow: `0 0 44px ${c}44`,
                transform: `scale(${pop(t, 0.3 + i * 0.2)})`, opacity: reveal(t, 0.3 + i * 0.2, 0.3),
              }}
            >
              <NodeIcon kind={kind ?? "server"} color={c} size={100} />
            </div>
          );
        })}
      </div>
    </div>
  );
};
