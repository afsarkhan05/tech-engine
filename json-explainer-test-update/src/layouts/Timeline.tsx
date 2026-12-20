import React from "react";
import { PALETTE, tone } from "../theme";
import { at, reveal } from "../anim";
import { LayoutProps } from "./common";

/** Lanes with bars that grow in: threads, locks, sagas, request waterfalls. */
export const TimelineLayout: React.FC<LayoutProps> = ({ scene, t }) => {
  const lanes = scene.lanes ?? [];
  const events = scene.events ?? [];
  const trackW = 1180;
  return (
    <div style={{ width: "100%", display: "flex", flexDirection: "column", gap: 44, alignItems: "center" }}>
      {lanes.map((ln) => (
        <div key={ln.id} style={{ display: "flex", alignItems: "center", gap: 34 }}>
          <div
            style={{
              width: 260, textAlign: "center", fontSize: 32, fontWeight: 800, padding: "18px 10px", borderRadius: 16,
              backgroundColor: PALETTE.card, border: `2px solid ${PALETTE.border}`,
            }}
          >
            {ln.label}
          </div>
          <div style={{ position: "relative", width: trackW, height: 78, borderBottom: `4px solid ${PALETTE.border}` }}>
            {events.map((ev, i) => {
              if (ev.lane !== ln.id) return null;
              const c = tone(ev.status, "green");
              const start = ev.start ?? 0.05;
              const width = ev.width ?? 0.25;
              const grow = reveal(t, at(ev, i), 0.55);
              return (
                <div
                  key={i}
                  style={{
                    position: "absolute", left: start * trackW, top: 8, width: width * trackW * grow, height: 62, borderRadius: 14,
                    backgroundColor: `${c}33`, border: `3px solid ${c}`, overflow: "hidden", whiteSpace: "nowrap",
                    display: "flex", alignItems: "center", justifyContent: "center", fontSize: 26, fontWeight: 700,
                  }}
                >
                  {grow > 0.6 ? ev.label : ""}
                </div>
              );
            })}
          </div>
        </div>
      ))}
    </div>
  );
};
