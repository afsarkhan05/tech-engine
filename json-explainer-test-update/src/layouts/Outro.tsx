import React from "react";
import { PALETTE, tone } from "../theme";
import { pop, reveal } from "../anim";
import { LayoutProps } from "./common";

const Heart = ({ c }: { c: string }) => (
  <svg width={64} height={64} viewBox="0 0 24 24" fill={c}>
    <path d="M12 21s-7.5-4.6-9.6-9.2C.9 8.4 2.7 5 6 5c2 0 3.4 1.1 4 2.2h4C14.6 6.1 16 5 18 5c3.3 0 5.1 3.400 3.600 6.800C19.500 16.400 12 21 12 21Z" />
  </svg>
);
const Play = ({ c }: { c: string }) => (
  <svg width={64} height={64} viewBox="0 0 24 24" fill={c}>
    <path d="M7 4.5v15l13-7.500z" />
  </svg>
);
const Share = ({ c }: { c: string }) => (
  <svg width={64} height={64} viewBox="0 0 24 24" fill="none" stroke={c} strokeWidth={2.600} strokeLinecap="round" strokeLinejoin="round">
    <path d="M7 17 17 7M9 7h8v8" />
  </svg>
);

export const OutroLayout: React.FC<LayoutProps> = ({ t, data }) => {
  const items = [
    { label: "LIKE", sub: "Helps more engineers find it", c: tone("blue"), Icon: Heart },
    { label: "SUBSCRIBE", sub: "A new deep dive every week", c: tone("red"), Icon: Play },
    { label: "SHARE", sub: "Send it to a teammate", c: tone("green"), Icon: Share },
  ];
  return (
    <div style={{ width: "100%", textAlign: "center" }}>
      <div style={{ fontSize: 44, fontWeight: 700, color: PALETTE.muted, marginBottom: 56, opacity: reveal(t, 0, 0.5) }}>
        Enjoyed this deep dive? Support {data.channelName ?? "the channel"}
      </div>
      <div style={{ display: "flex", gap: 40, justifyContent: "center" }}>
        {items.map(({ label, sub, c, Icon }, i) => (
          <div
            key={label}
            style={{
              width: 470, padding: "42px 30px", borderRadius: 28, border: `3px solid ${c}`, backgroundColor: `${c}14`,
              display: "flex", alignItems: "center", gap: 28, boxShadow: `0 14px 34px ${PALETTE.shadow}`,
              opacity: reveal(t, 0.5 + i * 0.35, 0.4), transform: `scale(${pop(t, 0.5 + i * 0.35)})`,
            }}
          >
            <Icon c={c} />
            <div style={{ textAlign: "left" }}>
              <div style={{ fontSize: 42, fontWeight: 900 }}>{label}</div>
              <div style={{ fontSize: 24, color: PALETTE.muted, marginTop: 6 }}>{sub}</div>
            </div>
          </div>
        ))}
      </div>
    </div>
  );
};
