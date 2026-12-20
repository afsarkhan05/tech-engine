import React from "react";
import { Img, staticFile } from "remotion";
import { PALETTE, tone } from "../theme";
import { at, reveal } from "../anim";
import { LayoutProps } from "./common";

const isUrl = (s: string) => /^https?:\/\//.test(s);
const lerp = (a: number, b: number, p: number) => a + (b - a) * p;

type Stop = { at: number; s: number; tx: number; ty: number };

/**
 * A screenshot in a browser/window frame. Callouts highlight regions (percent coordinates of the image) when
 * their trigger phrase is spoken; `zoom: true` pans/zooms into the region, `reset: true` zooms back out.
 */
export const ScreenshotLayout: React.FC<LayoutProps> = ({ scene, t }) => {
  const callouts = scene.callouts ?? [];
  const frame = scene.frame ?? "browser";
  const bar = frame === "none" ? 0 : 46;
  const aspect = scene.imageWidth && scene.imageHeight ? scene.imageWidth / scene.imageHeight : 16 / 9;
  const maxW = 1560;
  const maxH = 650 - bar;
  const w = Math.min(maxW, maxH * aspect);
  const h = w / aspect;

  // camera stops: full view, then one per zoom / reset callout
  const stops: Stop[] = [{ at: 0, s: 1, tx: 0, ty: 0 }];
  callouts.forEach((c, i) => {
    if (c.reset) stops.push({ at: at(c, i), s: 1, tx: 0, ty: 0 });
    else if (c.zoom && c.w && c.h) {
      const s = Math.min(2.6, 0.84 * Math.min(100 / c.w, 100 / c.h));
      const cx = (((c.x ?? 0) + c.w / 2) / 100) * w;
      const cy = (((c.y ?? 0) + c.h / 2) / 100) * h;
      stops.push({ at: at(c, i), s, tx: w / 2 - cx * s, ty: h / 2 - cy * s });
    }
  });
  let k = 0;
  stops.forEach((st, i) => {
    if (t >= st.at) k = i;
  });
  const prev = stops[Math.max(0, k - 1)];
  const cur = stops[k];
  const p = k === 0 ? 1 : reveal(t, cur.at, 0.9);
  const cam = { s: lerp(prev.s, cur.s, p), tx: lerp(prev.tx, cur.tx, p), ty: lerp(prev.ty, cur.ty, p) };

  const shown = callouts.filter((c, i) => !c.reset && c.w && c.h && t >= at(c, i));
  const latest = callouts.reduce((acc, c, i) => (!c.reset && c.w && t >= at(c, i) ? i : acc), -1);
  const src = scene.image ? (isUrl(scene.image) ? scene.image : staticFile(scene.image)) : "";

  return (
    <div style={{ width: "100%", display: "flex", justifyContent: "center", opacity: reveal(t, 0, 0.5) }}>
      <div
        style={{
          width: w, borderRadius: frame === "none" ? 0 : 18, overflow: "hidden",
          border: frame === "none" ? "none" : `2px solid ${PALETTE.border}`, backgroundColor: PALETTE.terminal,
          boxShadow: `0 20px 50px ${PALETTE.shadow}`,
        }}
      >
        {frame !== "none" && (
          <div style={{ height: bar, display: "flex", alignItems: "center", gap: 9, padding: "0 16px", borderBottom: `1px solid ${PALETTE.border}` }}>
            {["#FF5F56", "#FFBD2E", "#27C93F"].map((c) => (
              <div key={c} style={{ width: 13, height: 13, borderRadius: "50%", backgroundColor: c }} />
            ))}
            {frame === "browser" && (
              <div
                style={{
                  marginLeft: 18, flex: 1, height: 28, borderRadius: 14, backgroundColor: PALETTE.card, color: PALETTE.muted,
                  fontSize: 16, display: "flex", alignItems: "center", padding: "0 16px", fontFamily: "JetBrains Mono, monospace",
                }}
              >
                {scene.url ?? ""}
              </div>
            )}
          </div>
        )}
        <div style={{ position: "relative", width: w, height: h, overflow: "hidden" }}>
          <div style={{ position: "absolute", left: 0, top: 0, width: w, height: h, transformOrigin: "0 0", transform: `translate(${cam.tx}px, ${cam.ty}px) scale(${cam.s})` }}>
            {src && <Img src={src} style={{ width: w, height: h, display: "block" }} />}
            {shown.map((c) => {
              const i = callouts.indexOf(c);
              const col = tone(c.status, "yellow");
              const rv = reveal(t, at(c, i), 0.4);
              const pulse = 0.5 + 0.5 * Math.sin(t * 4);
              const below = (c.y ?? 0) < 14;
              return (
                <React.Fragment key={i}>
                  <div
                    style={{
                      position: "absolute", left: `${c.x}%`, top: `${c.y}%`, width: `${c.w}%`, height: `${c.h}%`,
                      border: `${5 / cam.s}px solid ${col}`, borderRadius: 10 / cam.s, boxSizing: "border-box",
                      backgroundColor: `${col}${i === latest ? "1F" : "0F"}`, opacity: rv * (i === latest ? 1 : 0.6),
                      boxShadow: i === latest ? `0 0 ${26 * pulse}px ${col}` : "none",
                    }}
                  />
                  {c.label && (
                    <div
                      style={{
                        position: "absolute", left: `${c.x}%`, top: `${below ? (c.y ?? 0) + (c.h ?? 0) : c.y}%`,
                        transformOrigin: below ? "left top" : "left bottom",
                        transform: `${below ? "translateY(10px)" : "translateY(-100%) translateY(-10px)"} scale(${1 / cam.s})`,
                        display: "flex", alignItems: "center", gap: 10, padding: "6px 16px 6px 8px", borderRadius: 999,
                        backgroundColor: PALETTE.card, border: `3px solid ${col}`, whiteSpace: "nowrap", opacity: rv,
                        fontSize: 26, fontWeight: 700, color: PALETTE.text,
                      }}
                    >
                      <span style={{ width: 32, height: 32, borderRadius: "50%", backgroundColor: col, color: "#fff", display: "inline-flex", alignItems: "center", justifyContent: "center", fontSize: 19, fontWeight: 800 }}>
                        {i + 1}
                      </span>
                      {c.label}
                    </div>
                  )}
                </React.Fragment>
              );
            })}
          </div>
        </div>
      </div>
    </div>
  );
};
