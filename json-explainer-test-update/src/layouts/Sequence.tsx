import React from "react";
import { NodeIcon } from "../icons";
import { PALETTE, tone } from "../theme";
import { at, reveal } from "../anim";
import { LayoutProps } from "./common";

/** UML-style sequence diagram: actors on top, lifelines, numbered messages that draw in one by one. */
export const SequenceLayout: React.FC<LayoutProps> = ({ scene, t }) => {
  const actors = scene.actors ?? [];
  const msgs = scene.messages ?? [];
  const W = 1660;
  const H = 640;
  const padX = 190;
  const headH = 92;
  const xOf = new Map(actors.map((a, i) => [a.id, padX + (actors.length > 1 ? (i * (W - 2 * padX)) / (actors.length - 1) : 0)]));
  const dy = Math.min(88, (H - headH - 60) / Math.max(1, msgs.length));
  const yOf = (i: number) => headH + 54 + i * dy;
  const lifeP = reveal(t, 0, 0.6);

  return (
    <div style={{ position: "relative", width: W, height: H, margin: "0 auto" }}>
      <svg width={W} height={H} style={{ position: "absolute", inset: 0 }}>
        {actors.map((a) => (
          <line key={a.id} x1={xOf.get(a.id)} x2={xOf.get(a.id)} y1={headH} y2={headH + (H - headH) * lifeP}
            stroke={PALETTE.border} strokeWidth={3} strokeDasharray="10 8" />
        ))}
        {msgs.map((m, i) => {
          const x1 = xOf.get(m.from);
          const x2 = xOf.get(m.to);
          if (x1 === undefined || x2 === undefined) return null;
          const c = tone(m.status);
          const a = at(m, i);
          const p = reveal(t, a, 0.5);
          if (p <= 0) return null;
          const y = yOf(i);
          const self = x1 === x2;
          const dir = x2 >= x1 ? 1 : -1;
          const endX = x1 + (x2 - x1) * p;
          const label = m.label ?? "";
          const pillW = label.length * 9.2 + 64;
          const cx = self ? x1 + 118 : (x1 + x2) / 2;
          const cy = self ? y + 22 : y;
          const travel = reveal(t, a + 0.1, 0.45);
          return (
            <g key={i}>
              {self ? (
                <>
                  <path d={`M ${x1} ${y} L ${x1 + 76} ${y} L ${x1 + 76} ${y + 44} L ${x1 + 6} ${y + 44}`} stroke={c} strokeWidth={4}
                    fill="none" strokeDasharray={`${300} ${300}`} strokeDashoffset={300 * (1 - p)} />
                  <polygon points={`${x1 + 2},${y + 44} ${x1 + 16},${y + 37} ${x1 + 16},${y + 51}`} fill={c} opacity={p} />
                </>
              ) : (
                <>
                  <line x1={x1} y1={y} x2={endX} y2={y} stroke={c} strokeWidth={4} strokeDasharray={m.dashed ? "12 8" : undefined} />
                  {p > 0.85 && (
                    <polygon points={`${x2},${y} ${x2 - dir * 17},${y - 9} ${x2 - dir * 17},${y + 9}`} fill={c} />
                  )}
                  {travel > 0 && travel < 1 && <circle cx={x1 + (x2 - x1) * travel} cy={y} r={9} fill={PALETTE.yellow} />}
                </>
              )}
              <g transform={`translate(${self ? cx + pillW / 2 - 10 : cx}, ${self ? cy : cy - 1})`} opacity={p}>
                <rect x={-pillW / 2} y={-18} width={pillW} height={36} rx={9} fill={PALETTE.card} stroke={c} strokeWidth={2} />
                <circle cx={-pillW / 2 + 22} cy={0} r={13} fill={c} />
                <text x={-pillW / 2 + 22} y={1} textAnchor="middle" dominantBaseline="central" fontSize={16} fontWeight={800} fill="#fff">
                  {i + 1}
                </text>
                <text x={-pillW / 2 + 44} y={1} dominantBaseline="central" fontSize={19} fontWeight={600} fill={PALETTE.text}
                  fontFamily="JetBrains Mono, monospace">
                  {label}
                </text>
              </g>
            </g>
          );
        })}
      </svg>
      {actors.map((a) => {
        const c = tone(a.status);
        return (
          <div
            key={a.id}
            style={{
              position: "absolute", left: (xOf.get(a.id) ?? 0) - 120, top: 0, width: 240, height: headH - 8, borderRadius: 18,
              backgroundColor: PALETTE.card, border: `3px solid ${c}`, display: "flex", alignItems: "center",
              justifyContent: "center", gap: 12, fontSize: 28, fontWeight: 800, boxShadow: `0 10px 24px ${PALETTE.shadow}`,
              opacity: reveal(t, 0, 0.5),
            }}
          >
            {a.icon && <NodeIcon kind={a.icon} color={c} size={30} />}
            {a.label}
          </div>
        );
      })}
    </div>
  );
};
