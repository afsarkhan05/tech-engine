import React from "react";
import { AbsoluteFill } from "remotion";
import { NodeIcon } from "./icons";
import { VideoProject } from "./types";

// 1280x720 YouTube thumbnail, rendered with:  npx remotion still src/index.ts Thumbnail out/thumb.png --props=build/compiled.json
// Text comes from meta.thumbnailText (2-4 punchy words), falling back to the topic.
const GREEN = "#4ADE80";
const BLUE = "#60A5FA";
const YELLOW = "#FACC15";

export const Thumbnail: React.FC<VideoProject> = (data) => {
  const title = (data.meta?.thumbnailText ?? data.topic).toUpperCase();
  const subtitle = data.meta?.title ?? data.chapters.map((c) => c.title).slice(0, 3).join("  /  ");
  const icons: [string, string][] = [
    ["server", GREEN],
    ["queue", YELLOW],
    ["db", BLUE],
  ];
  return (
    <AbsoluteFill
      style={{
        backgroundColor: "#1A1D1F",
        color: "#F3F4F6",
        fontFamily: 'Inter, -apple-system, "Segoe UI", Roboto, sans-serif',
        backgroundImage:
          "radial-gradient(circle at 85% 20%, rgba(96,165,250,0.18), transparent 45%), radial-gradient(circle at 10% 90%, rgba(74,222,128,0.14), transparent 40%)",
        padding: "70px 80px",
        flexDirection: "row",
        alignItems: "center",
        justifyContent: "space-between",
      }}
    >
      <div style={{ maxWidth: 700 }}>
        <div style={{ width: 120, height: 10, borderRadius: 5, backgroundColor: GREEN, marginBottom: 34 }} />
        <div style={{ fontSize: title.length > 14 ? 104 : 128, fontWeight: 900, lineHeight: 1.02, letterSpacing: -2 }}>
          {title}
        </div>
        <div style={{ fontSize: 36, color: "#9CA3AF", marginTop: 30, lineHeight: 1.3 }}>{subtitle}</div>
      </div>
      <div style={{ display: "flex", flexDirection: "column", gap: 28, alignItems: "center" }}>
        {icons.map(([kind, color], i) => (
          <div
            key={kind}
            style={{
              width: 180,
              height: 180,
              borderRadius: 36,
              border: `4px solid ${color}`,
              backgroundColor: "#24272B",
              display: "flex",
              alignItems: "center",
              justifyContent: "center",
              marginLeft: i === 1 ? -90 : 0,
              boxShadow: `0 0 40px ${color}44`,
            }}
          >
            <NodeIcon kind={kind} color={color} size={96} />
          </div>
        ))}
      </div>
    </AbsoluteFill>
  );
};
