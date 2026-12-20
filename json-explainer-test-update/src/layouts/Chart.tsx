import React from "react";
import { PALETTE, tone } from "../theme";
import { at, fmt, niceMax, reveal } from "../anim";
import { LayoutProps } from "./common";

export const ChartLayout: React.FC<LayoutProps> = (props) =>
  props.scene.mode === "line" ? <LineChart {...props} /> : <BarChart {...props} />;

const BarChart: React.FC<LayoutProps> = ({ scene, t }) => {
  const bars = scene.bars ?? [];
  const unit = scene.unit ?? "";
  const vmax = Math.max(...bars.map((b) => b.value), 1);
  const H = 430;
  const barW = Math.min(230, 1250 / Math.max(1, bars.length) - 50);
  return (
    <div style={{ width: "100%", display: "flex", justifyContent: "center" }}>
      <div style={{ position: "relative", display: "flex", alignItems: "flex-end", gap: 56, height: H + 150, borderBottom: `4px solid ${PALETTE.border}`, padding: "0 50px" }}>
        {bars.map((b, i) => {
          const p = reveal(t, at(b, i), 0.8);
          const c = tone(b.status);
          const h = Math.max(8, (H * b.value) / vmax) * p;
          return (
            <div key={i} style={{ width: barW, display: "flex", flexDirection: "column", alignItems: "center", justifyContent: "flex-end", height: H + 80 }}>
              <div style={{ fontSize: 40, fontWeight: 900, color: c, marginBottom: 10, opacity: p > 0.05 ? 1 : 0, whiteSpace: "nowrap" }}>
                {fmt(b.value * p)}{unit ? ` ${unit}` : ""}
              </div>
              <div style={{ width: barW, height: h, borderRadius: "14px 14px 0 0", backgroundColor: `${c}33`, border: `4px solid ${c}`, borderBottom: "none" }} />
              <div style={{ position: "absolute", bottom: -78, width: barW + 40, textAlign: "center", fontSize: 28, fontWeight: 700, transform: `translateX(${0}px)` }} />
            </div>
          );
        })}
      </div>
      <div style={{ position: "absolute", display: "flex", gap: 56, bottom: 130, paddingLeft: 50 }}>
        {bars.map((b, i) => (
          <div key={i} style={{ width: barW, textAlign: "center", fontSize: 30, fontWeight: 700, opacity: reveal(t, at(b, i), 0.5) }}>
            {b.label}
          </div>
        ))}
      </div>
    </div>
  );
};

const LineChart: React.FC<LayoutProps> = ({ scene, t }) => {
  const series = scene.series ?? [];
  const xs = scene.xLabels ?? [];
  const n = Math.max(...series.map((s) => s.values.length), 2);
  const vmax = niceMax(Math.max(...series.flatMap((s) => s.values), 1));
  const W = 1500, H = 470, padL = 90, padB = 60, padT = 50;
  const px = (i: number) => padL + (i * (W - padL - 30)) / (n - 1);
  const py = (v: number) => padT + (H - padT - padB) * (1 - v / vmax);
  return (
    <div style={{ width: "100%", display: "flex", justifyContent: "center" }}>
      <svg width={W} height={H + 20}>
        {[0.25, 0.5, 0.75, 1].map((f) => (
          <g key={f}>
            <line x1={padL} x2={W - 30} y1={py(vmax * f)} y2={py(vmax * f)} stroke={PALETTE.border} strokeWidth={1.5} strokeDasharray="6 8" />
            <text x={padL - 14} y={py(vmax * f)} textAnchor="end" dominantBaseline="central" fontSize={22} fill={PALETTE.muted}>{fmt(vmax * f)}</text>
          </g>
        ))}
        <line x1={padL} x2={W - 30} y1={py(0)} y2={py(0)} stroke={PALETTE.border} strokeWidth={4} />
        {xs.slice(0, n).map((l, i) => (
          <text key={i} x={px(i)} y={H - 18} textAnchor="middle" fontSize={24} fill={PALETTE.muted}>{l}</text>
        ))}
        {series.map((s, si) => {
          const c = tone(s.status, (["red", "green", "blue", "yellow"] as const)[si % 4]);
          const pts = s.values.map((v, i) => [px(i), py(v)] as const);
          const len = pts.slice(1).reduce((acc, p, i) => acc + Math.hypot(p[0] - pts[i][0], p[1] - pts[i][1]), 0);
          const p = reveal(t, at(s, si), 1.3);
          return (
            <g key={si}>
              <polyline points={pts.map((q) => q.join(",")).join(" ")} fill="none" stroke={c} strokeWidth={6} strokeLinejoin="round"
                strokeLinecap="round" strokeDasharray={`${len} ${len}`} strokeDashoffset={len * (1 - p)} />
              {pts.map((q, i) => (
                <circle key={i} cx={q[0]} cy={q[1]} r={9} fill={c} opacity={p >= i / (pts.length - 1) ? 1 : 0} />
              ))}
              <g opacity={reveal(t, at(s, si), 0.5)} transform={`translate(${padL + 20 + si * 360}, 14)`}>
                <rect width={26} height={10} rx={5} fill={c} y={4} />
                <text x={38} y={9} dominantBaseline="central" fontSize={28} fontWeight={800} fill={c}>
                  {s.name}{scene.unit ? ` (${scene.unit})` : ""}
                </text>
              </g>
            </g>
          );
        })}
      </svg>
    </div>
  );
};
