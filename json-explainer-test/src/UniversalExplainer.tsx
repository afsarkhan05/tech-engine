import React from "react";
import { Audio } from "@remotion/media";
import {
  AbsoluteFill,
  interpolate,
  spring,
  staticFile,
  useCurrentFrame,
  useVideoConfig,
} from "remotion";
import {
  DiagramEdge,
  DiagramGroup,
  DiagramNode,
  Scene,
  ThemeColor,
  VideoProject,
} from "./types";

const PALETTE: Record<ThemeColor | "bg" | "card" | "terminal" | "border" | "text" | "muted", string> = {
  bg: "#1A1D1F",
  card: "#24272B",
  terminal: "#131517",
  border: "#363A40",
  text: "#F3F4F6",
  muted: "#9CA3AF",
  default: "#363A40",
  green: "#4ADE80",
  yellow: "#FACC15",
  red: "#F87171",
  blue: "#60A5FA",
};

const ICON_MAP: Record<string, string> = {
  globe: "🌐",
  server: "⚙️",
  db: "🗄️",
  queue: "📨",
  cloud: "☁️",
  lock: "🔒",
  code: "💻",
  shield: "🛡️",
};

const highlightSyntax = (line: string): React.ReactNode[] => {
  const regex =
    /(@\w+|\b(?:public|private|class|interface|void|throws|return|async|await|def|SELECT|FROM|WHERE|BEGIN|COMMIT|ROLLBACK|INSERT|UPDATE|CREATE|TABLE)\b|"[^"]*"|'[^']*')/g;
  const parts = line.split(regex);
  return parts.map((part, i) => {
    if (!part) return null;
    if (part.startsWith("@")) {
      return (
        <span
          key={i}
          style={{
            backgroundColor: "rgba(74, 222, 128, 0.16)",
            color: PALETTE.green,
            padding: "1px 5px",
            borderRadius: 4,
            fontWeight: 600,
          }}
        >
          {part}
        </span>
      );
    }
    if (part.startsWith('"') || part.startsWith("'")) {
      return (
        <span key={i} style={{ color: PALETTE.green }}>
          {part}
        </span>
      );
    }
    if (
      /^(public|private|class|interface|void|throws|return|async|await|def|SELECT|FROM|WHERE|BEGIN|COMMIT|ROLLBACK|INSERT|UPDATE|CREATE|TABLE)$/.test(
        part
      )
    ) {
      return (
        <span key={i} style={{ color: "#C084FC", fontWeight: 600 }}>
          {part}
        </span>
      );
    }
    return <span key={i}>{part}</span>;
  });
};

const DiagramCanvas: React.FC<{
  nodes: DiagramNode[];
  edges: DiagramEdge[];
  groups: DiagramGroup[];
  stepSpring: number;
  fullWidth?: boolean;
}> = ({ nodes, edges, groups, stepSpring, fullWidth }) => {
  const width = fullWidth ? 1660 : 800;
  const height = 610;
  const maxCol = Math.max(1, ...nodes.map((n) => n.col));
  const maxRow = Math.max(1, ...nodes.map((n) => n.row));

  const nodeW = fullWidth ? 320 : 230;
  const padX = fullWidth ? 100 : 35;
  const padY = 45;
  const colSpan = maxCol === 0 ? 0 : (width - padX * 2 - nodeW) / maxCol;
  const rowSpan = maxRow === 0 ? 0 : (height - padY * 2 - 140) / maxRow;

  const getNodePos = (n: DiagramNode) => ({
    x: padX + n.col * colSpan,
    y: padY + n.row * rowSpan,
    w: nodeW,
    h: n.table ? 165 : 108,
  });

  const nodeMap = new Map(nodes.map((n) => [n.id, getNodePos(n)]));

  return (
    <div style={{ position: "relative", width, height, margin: "0 auto" }}>
      {/* Groups (Bounding Containers) */}
      {groups.map((g) => {
        const boxes = g.nodeIds
          .map((id) => nodeMap.get(id))
          .filter(Boolean) as { x: number; y: number; w: number; h: number }[];
        if (boxes.length === 0) return null;
        const minX = Math.min(...boxes.map((b) => b.x)) - 18;
        const minY = Math.min(...boxes.map((b) => b.y)) - 38;
        const maxX = Math.max(...boxes.map((b) => b.x + b.w)) + 18;
        const maxY = Math.max(...boxes.map((b) => b.y + b.h)) + 18;
        const gColor = PALETTE[g.color ?? "blue"];

        return (
          <div
            key={g.id}
            style={{
              position: "absolute",
              left: minX,
              top: minY,
              width: maxX - minX,
              height: maxY - minY,
              border: `2px solid ${gColor}`,
              backgroundColor: `${gColor}12`,
              borderRadius: 16,
              padding: "8px 14px",
              zIndex: 0,
            }}
          >
            <div
              style={{
                display: "flex",
                justifyContent: "space-between",
                alignItems: "center",
              }}
            >
              <span style={{ color: gColor, fontWeight: 700, fontSize: 14 }}>
                {g.label}
              </span>
              {g.stepsTotal && (
                <div style={{ display: "flex", gap: 5 }}>
                  {Array.from({ length: g.stepsTotal }, (_, i) => i + 1).map(
                    (num) => {
                      const active = g.stepsActive?.includes(num);
                      return (
                        <span
                          key={num}
                          style={{
                            width: 22,
                            height: 22,
                            borderRadius: "50%",
                            display: "inline-flex",
                            alignItems: "center",
                            justifyContent: "center",
                            fontSize: 12,
                            fontWeight: 700,
                            backgroundColor: active ? gColor : PALETTE.card,
                            color: active ? "#0F172A" : PALETTE.muted,
                            border: `1px solid ${active ? gColor : PALETTE.border}`,
                          }}
                        >
                          {num}
                        </span>
                      );
                    }
                  )}
                </div>
              )}
            </div>
          </div>
        );
      })}

      {/* SVG Edges */}
      <svg
        width={width}
        height={height}
        style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 1 }}
      >
        {edges.map((e) => {
          const from = nodeMap.get(e.from);
          const to = nodeMap.get(e.to);
          if (!from || !to) return null;

          const x1 = from.x + from.w / 2;
          const y1 = from.y + from.h / 2;
          const x2 = to.x + to.w / 2;
          const y2 = to.y + to.h / 2;
          const midX = (x1 + x2) / 2;
          const color = PALETTE[e.status ?? "default"];
          const pathD =
            Math.abs(x1 - x2) < 10 || Math.abs(y1 - y2) < 10
              ? `M ${x1} ${y1} L ${x2} ${y2}`
              : `M ${x1} ${y1} L ${midX} ${y1} L ${midX} ${y2} L ${x2} ${y2}`;

          const px = interpolate(stepSpring, [0, 1], [x1, x2]);
          const py = interpolate(stepSpring, [0, 1], [y1, y2]);

          return (
            <g key={e.id}>
              <path
                d={pathD}
                stroke={color}
                strokeWidth={3}
                strokeDasharray={e.dashed ? "8 6" : "none"}
                fill="none"
              />
              {e.pulse && <circle cx={px} cy={py} r={6} fill={color} />}
              {e.label && (
                <g transform={`translate(${(x1 + x2) / 2}, ${(y1 + y2) / 2 - 14})`}>
                  <rect
                    x={-65}
                    y={-12}
                    width={130}
                    height={24}
                    rx={6}
                    fill={PALETTE.terminal}
                    stroke={color}
                  />
                  <text
                    textAnchor="middle"
                    dominantBaseline="central"
                    fill={color === PALETTE.default ? PALETTE.muted : color}
                    fontSize={12}
                    fontFamily="JetBrains Mono, monospace"
                  >
                    {e.label}
                  </text>
                </g>
              )}
            </g>
          );
        })}
      </svg>

      {/* Nodes */}
      {nodes.map((n) => {
        const pos = getNodePos(n);
        const borderColor = PALETTE[n.status ?? "default"];
        return (
          <div
            key={n.id}
            style={{
              position: "absolute",
              left: pos.x,
              top: pos.y,
              width: pos.w,
              backgroundColor: PALETTE.card,
              border: `2px solid ${borderColor}`,
              borderRadius: 12,
              padding: "12px 14px",
              zIndex: 2,
              boxShadow: "0 10px 25px rgba(0,0,0,0.35)",
            }}
          >
            {n.badge && (
              <div
                style={{
                  position: "absolute",
                  top: -12,
                  right: 10,
                  fontSize: 11,
                  fontWeight: 700,
                  padding: "2px 8px",
                  borderRadius: 6,
                  backgroundColor: PALETTE.terminal,
                  border: `1px solid ${borderColor}`,
                  color:
                    n.status && n.status !== "default"
                      ? borderColor
                      : PALETTE.muted,
                }}
              >
                {n.badge}
              </div>
            )}

            <div style={{ display: "flex", alignItems: "center", gap: 8 }}>
              {n.icon && <span style={{ fontSize: 18 }}>{ICON_MAP[n.icon]}</span>}
              <div style={{ fontSize: 17, fontWeight: 700 }}>{n.title}</div>
            </div>

            {n.subtitle && (
              <div style={{ fontSize: 12, color: PALETTE.muted, marginTop: 2 }}>
                {n.subtitle}
              </div>
            )}

            {n.annotation && (
              <div
                style={{
                  display: "inline-block",
                  marginTop: 6,
                  fontSize: 12,
                  fontFamily: "JetBrains Mono, monospace",
                  color: PALETTE.green,
                  backgroundColor: "rgba(74, 222, 128, 0.14)",
                  padding: "2px 7px",
                  borderRadius: 5,
                }}
              >
                {n.annotation}
              </div>
            )}

            {n.methods && (
              <div
                style={{
                  marginTop: 6,
                  fontSize: 13,
                  color: PALETTE.muted,
                  fontFamily: "JetBrains Mono, monospace",
                }}
              >
                {n.methods.join(", ")}
              </div>
            )}

            {n.table && (
              <div
                style={{
                  marginTop: 8,
                  backgroundColor: PALETTE.terminal,
                  border: `1px solid ${PALETTE.border}`,
                  borderRadius: 8,
                  padding: "8px 10px",
                }}
              >
                <div
                  style={{
                    fontSize: 11,
                    color: PALETTE.muted,
                    marginBottom: 6,
                    fontFamily: "JetBrains Mono, monospace",
                  }}
                >
                  ▤ {n.table.name}
                </div>
                <div style={{ display: "flex", flexDirection: "column", gap: 4 }}>
                  {n.table.rows.map((r, idx) => {
                    const colorMap = {
                      pending: PALETTE.yellow,
                      committed: PALETTE.green,
                      rolledback: PALETTE.red,
                      info: PALETTE.blue,
                    };
                    const rc = colorMap[r.state];
                    return (
                      <div
                        key={idx}
                        style={{
                          fontSize: 12,
                          padding: "3px 7px",
                          borderRadius: 5,
                          border: `1px solid ${rc}`,
                          backgroundColor: `${rc}1A`,
                          color: rc,
                          textDecoration:
                            r.state === "rolledback" ? "line-through" : "none",
                          fontFamily: "JetBrains Mono, monospace",
                        }}
                      >
                        {r.text}
                      </div>
                    );
                  })}
                </div>
              </div>
            )}
          </div>
        );
      })}
    </div>
  );
};

export const UniversalExplainer: React.FC<VideoProject> = (data) => {
  const frame = useCurrentFrame();
  const { fps } = useVideoConfig();
  const timeSec = frame / fps;

  // Find active scene
  const currentScene: Scene =
    data.scenes.find(
      (s) =>
        timeSec >= (s.startSec ?? 0) &&
        timeSec < (s.endSec ?? data.durationSec)
    ) ?? data.scenes[data.scenes.length - 1];

  const sceneTime = timeSec - (currentScene.startSec ?? 0);
  const sceneStartFrame = Math.round((currentScene.startSec ?? 0) * fps);
  const sceneFade = interpolate(frame - sceneStartFrame, [0, 12], [0, 1], {
    extrapolateLeft: "clamp",
    extrapolateRight: "clamp",
  });

  // Reduce active steps inside current scene
  const steps = currentScene.steps ?? [];
  const activeSteps = steps.filter((s) => (s.atSec ?? 0) <= sceneTime);
  const latestStep = activeSteps[activeSteps.length - 1];
  const stepStartFrame = latestStep
    ? Math.round(((currentScene.startSec ?? 0) + (latestStep.atSec ?? 0)) * fps)
    : sceneStartFrame;

  const stepSpring = spring({
    frame: Math.max(0, frame - stepStartFrame),
    fps,
    config: { damping: 18, stiffness: 150 },
  });

  // Compute merged code, logs, nodes, edges, groups
  let code = currentScene.initialCode ?? [];
  let logs = currentScene.initialLogs ?? [];
  let highlightLines: number[] = [];
  let highlightColor: ThemeColor = "green";

  const nodes = (currentScene.nodes ?? []).map((n) => ({
    ...n,
    table: n.table ? { ...n.table, rows: [...n.table.rows] } : undefined,
  }));
  const edges = (currentScene.edges ?? []).map((e) => ({ ...e }));
  const groups = (currentScene.groups ?? []).map((g) => ({ ...g }));

  for (const st of activeSteps) {
    if (st.code) code = st.code;
    if (st.logs) logs = st.logs;
    if (st.highlightLines) highlightLines = st.highlightLines;
    if (st.highlightColor) highlightColor = st.highlightColor;

    if (st.nodeUpdates) {
      for (const [id, upd] of Object.entries(st.nodeUpdates)) {
        const node = nodes.find((n) => n.id === id);
        if (node) {
          if (upd.status) node.status = upd.status;
          if (upd.badge !== undefined) node.badge = upd.badge;
          if (upd.rows && node.table) node.table.rows = upd.rows;
        }
      }
    }
    if (st.edgeUpdates) {
      for (const [id, upd] of Object.entries(st.edgeUpdates)) {
        const edge = edges.find((e) => e.id === id);
        if (edge) {
          if (upd.status) edge.status = upd.status;
          if (upd.dashed !== undefined) edge.dashed = upd.dashed;
          if (upd.pulse !== undefined) edge.pulse = upd.pulse;
          if (upd.label !== undefined) edge.label = upd.label;
        }
      }
    }
    if (st.groupUpdates) {
      for (const [id, upd] of Object.entries(st.groupUpdates)) {
        const grp = groups.find((g) => g.id === id);
        if (grp && upd.stepsActive) grp.stepsActive = upd.stepsActive;
      }
    }
  }

  const activeChapterIdx = data.chapters.findIndex(
    (c) => c.id === currentScene.chapterId
  );

  const currentCaption = data.captions.find(
    (c) => timeSec >= c.startSec && timeSec <= c.endSec
  );

  return (
    <AbsoluteFill
      style={{
        backgroundColor: PALETTE.bg,
        color: PALETTE.text,
        fontFamily:
          'Inter, -apple-system, BlinkMacSystemFont, "Segoe UI", Roboto, sans-serif',
        padding: "36px 64px",
        display: "flex",
        flexDirection: "column",
        justifyContent: "space-between",
      }}
    >
      {/* AUDIO TRACK */}
      {data.audioFile ? <Audio src={staticFile(data.audioFile)} /> : null}

      {/* TOP CHAPTER STEPPER */}
      <div style={{ display: "flex", alignItems: "center", gap: 28, height: 44 }}>
        <div
          style={{
            color: PALETTE.muted,
            fontSize: 20,
            fontWeight: 600,
            fontFamily: "JetBrains Mono, monospace",
          }}
        >
          {data.topic}
        </div>
        <div
          style={{
            flex: 1,
            display: "flex",
            alignItems: "center",
            position: "relative",
          }}
        >
          <div
            style={{
              position: "absolute",
              left: 0,
              right: 0,
              height: 2,
              backgroundColor: PALETTE.border,
            }}
          />
          <div
            style={{
              display: "flex",
              justifyContent: "space-between",
              width: "100%",
              zIndex: 1,
            }}
          >
            {data.chapters.map((ch, idx) => {
              const isActive = idx === activeChapterIdx;
              const isDone = idx < activeChapterIdx;
              return (
                <div
                  key={ch.id}
                  style={{
                    display: "flex",
                    flexDirection: "column",
                    alignItems: "center",
                  }}
                >
                  <div
                    style={{
                      width: isActive ? 16 : 10,
                      height: isActive ? 16 : 10,
                      borderRadius: "50%",
                      backgroundColor:
                        isActive || isDone ? PALETTE.green : PALETTE.border,
                      boxShadow: isActive ? `0 0 12px ${PALETTE.green}` : "none",
                      border: isActive ? `3px solid ${PALETTE.bg}` : "none",
                    }}
                  />
                  {isActive && (
                    <span
                      style={{
                        position: "absolute",
                        top: 22,
                        fontSize: 15,
                        color: PALETTE.muted,
                        whiteSpace: "nowrap",
                      }}
                    >
                      {ch.title}
                    </span>
                  )}
                </div>
              );
            })}
          </div>
        </div>
      </div>

      {/* BODY BY LAYOUT */}
      <div style={{ flex: 1, display: "flex", alignItems: "center", opacity: sceneFade }}>
        {currentScene.layout === "chapter" && (
          <div style={{ width: "100%", paddingLeft: 80 }}>
            <div
              style={{
                fontSize: 20,
                fontWeight: 700,
                letterSpacing: 3,
                color: PALETTE.green,
                marginBottom: 14,
              }}
            >
              {currentScene.chapterNumber ?? "CHAPTER"}
            </div>
            <div style={{ fontSize: 82, fontWeight: 800, lineHeight: 1.1 }}>
              {currentScene.chapterTitle}
            </div>
            {currentScene.chapterSubtitle && (
              <div style={{ fontSize: 28, color: PALETTE.muted, marginTop: 18 }}>
                {currentScene.chapterSubtitle}
              </div>
            )}
          </div>
        )}

        {currentScene.layout === "split" && (
          <div
            style={{
              width: "100%",
              display: "grid",
              gridTemplateColumns: "1.05fr 0.95fr",
              gap: 44,
              alignItems: "center",
            }}
          >
            {/* LEFT CODE + LOGS */}
            <div style={{ display: "flex", flexDirection: "column", gap: 16 }}>
              <div
                style={{
                  backgroundColor: PALETTE.terminal,
                  border: `1px solid ${PALETTE.border}`,
                  borderRadius: 14,
                  overflow: "hidden",
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    padding: "12px 18px",
                    borderBottom: `1px solid ${PALETTE.border}`,
                    position: "relative",
                  }}
                >
                  <div style={{ display: "flex", gap: 8 }}>
                    <div style={{ width: 12, height: 12, borderRadius: "50%", backgroundColor: "#FF5F56" }} />
                    <div style={{ width: 12, height: 12, borderRadius: "50%", backgroundColor: "#FFBD2E" }} />
                    <div style={{ width: 12, height: 12, borderRadius: "50%", backgroundColor: "#27C93F" }} />
                  </div>
                  <div
                    style={{
                      position: "absolute",
                      left: "50%",
                      transform: "translateX(-50%)",
                      fontSize: 15,
                      color: PALETTE.muted,
                      fontFamily: "JetBrains Mono, monospace",
                    }}
                  >
                    {currentScene.filename ?? "Example.java"}
                  </div>
                </div>
                <div
                  style={{
                    padding: "18px 0",
                    fontFamily: "JetBrains Mono, monospace",
                    fontSize: 21,
                    lineHeight: 1.6,
                  }}
                >
                  {code.map((line, idx) => {
                    const ln = idx + 1;
                    const hl = highlightLines.includes(ln);
                    const hlHex = PALETTE[highlightColor];
                    return (
                      <div
                        key={idx}
                        style={{
                          display: "flex",
                          padding: "2px 20px",
                          backgroundColor: hl ? `${hlHex}1A` : "transparent",
                          borderLeft: hl
                            ? `4px solid ${hlHex}`
                            : "4px solid transparent",
                        }}
                      >
                        <span
                          style={{
                            width: 34,
                            color: "#525866",
                            fontSize: 17,
                          }}
                        >
                          {ln}
                        </span>
                        <span style={{ whiteSpace: "pre" }}>
                          {highlightSyntax(line)}
                        </span>
                      </div>
                    );
                  })}
                </div>
              </div>

              {logs.length > 0 && (
                <div
                  style={{
                    backgroundColor: PALETTE.terminal,
                    border: `1px solid ${PALETTE.border}`,
                    borderRadius: 12,
                    padding: "14px 18px",
                    minHeight: 110,
                  }}
                >
                  <div
                    style={{
                      fontSize: 12,
                      fontWeight: 700,
                      letterSpacing: 1.2,
                      color: PALETTE.muted,
                      marginBottom: 8,
                    }}
                  >
                    REAL RUN
                  </div>
                  <div
                    style={{
                      fontFamily: "JetBrains Mono, monospace",
                      fontSize: 14,
                      lineHeight: 1.5,
                    }}
                  >
                    {logs.map((l, i) => (
                      <div
                        key={i}
                        style={{
                          color:
                            l.includes("ERROR") || l.includes("rollback")
                              ? PALETTE.red
                              : "#A1A1AA",
                        }}
                      >
                        {l}
                      </div>
                    ))}
                  </div>
                </div>
              )}
            </div>

            {/* RIGHT DIAGRAM */}
            <DiagramCanvas
              nodes={nodes}
              edges={edges}
              groups={groups}
              stepSpring={stepSpring}
            />
          </div>
        )}

        {currentScene.layout === "diagram" && (
          <DiagramCanvas
            nodes={nodes}
            edges={edges}
            groups={groups}
            stepSpring={stepSpring}
            fullWidth
          />
        )}

        {currentScene.layout === "matrix" && (
          <div
            style={{
              width: "100%",
              maxWidth: 1380,
              margin: "0 auto",
              backgroundColor: PALETTE.card,
              border: `1px solid ${PALETTE.border}`,
              borderRadius: 16,
              padding: 28,
            }}
          >
            <div
              style={{
                display: "grid",
                gridTemplateColumns: `280px repeat(${
                  (currentScene.matrixColumns ?? []).length
                }, 1fr)`,
                gap: 14,
                marginBottom: 14,
              }}
            >
              <div />
              {(currentScene.matrixColumns ?? []).map((col, idx) => (
                <div
                  key={idx}
                  style={{
                    textAlign: "center",
                    fontSize: 20,
                    fontWeight: 700,
                    padding: "10px 12px",
                    backgroundColor: PALETTE.terminal,
                    borderRadius: 10,
                    border: `1px solid ${PALETTE.border}`,
                  }}
                >
                  {col}
                </div>
              ))}
            </div>
            {(currentScene.matrixRows ?? []).map((r, rIdx) => (
              <div
                key={rIdx}
                style={{
                  display: "grid",
                  gridTemplateColumns: `280px repeat(${r.cells.length}, 1fr)`,
                  gap: 14,
                  marginTop: 12,
                }}
              >
                <div
                  style={{
                    display: "flex",
                    alignItems: "center",
                    padding: "14px 18px",
                    backgroundColor: PALETTE.terminal,
                    border: `1px solid ${PALETTE.border}`,
                    borderRadius: 10,
                    fontWeight: 700,
                    fontSize: 18,
                    fontFamily: "JetBrains Mono, monospace",
                  }}
                >
                  {r.label}
                </div>
                {r.cells.map((c, cIdx) => {
                  const toneColors = {
                    allows: PALETTE.red,
                    prevents: PALETTE.green,
                    warn: PALETTE.yellow,
                    neutral: PALETTE.blue,
                  };
                  const color = toneColors[c.tone ?? "neutral"];
                  return (
                    <div
                      key={cIdx}
                      style={{
                        display: "flex",
                        alignItems: "center",
                        justifyContent: "center",
                        padding: "14px 12px",
                        borderRadius: 10,
                        border: `1px solid ${color}`,
                        backgroundColor: `${color}1A`,
                        color,
                        fontWeight: 700,
                        fontSize: 17,
                      }}
                    >
                      {c.text}
                    </div>
                  );
                })}
              </div>
            ))}
          </div>
        )}
      </div>

      {/* WORD-BY-WORD CAPTIONS */}
      <div
        style={{
          height: 80,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          textAlign: "center",
        }}
      >
        {currentCaption && (
          <div
            style={{
              fontSize: 34,
              fontWeight: 700,
              lineHeight: 1.35,
              maxWidth: 1150,
            }}
          >
            {currentCaption.words.map((w, i) => {
              const isSpoken = timeSec >= w.start && timeSec <= w.end;
              return (
                <span
                  key={i}
                  style={{
                    color: isSpoken ? PALETTE.yellow : PALETTE.text,
                    marginRight: 10,
                  }}
                >
                  {w.text}
                </span>
              );
            })}
          </div>
        )}
      </div>
    </AbsoluteFill>
  );
};
