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
import { NodeIcon } from "./icons";
import { PALETTE, applyTheme } from "./theme";
import { reveal } from "./anim";
import { TitleLayout } from "./layouts/Title";
import { StatsLayout } from "./layouts/Stats";
import { SequenceLayout } from "./layouts/Sequence";
import { ChartLayout } from "./layouts/Chart";
import { BulletsLayout } from "./layouts/Bullets";
import { ComparisonLayout } from "./layouts/Comparison";
import { TimelineLayout } from "./layouts/Timeline";
import { OutroLayout } from "./layouts/Outro";
import { ScreenshotLayout } from "./layouts/Screenshot";
import { CodeLayout } from "./layouts/Code";
import { DiffLayout } from "./layouts/Diff";
import { TerminalLayout } from "./layouts/Terminal";
import { CalloutLayout } from "./layouts/Callout";
import { StateLayout } from "./layouts/State";
import { arrowHead, pointAt, routeEdges, toPath } from "./diagram";
import {
  DiagramEdge,
  DiagramGroup,
  DiagramNode,
  Scene,
  ThemeColor,
  VideoProject,
} from "./types";

// When (scene seconds) a node / edge last changed, so state changes can animate (glow, colour wipe, pulse).
type Changes = {
  node: Record<string, number>;
  edgeStatus: Record<string, number>;
  edgePulse: Record<string, number>;
};

const clamp01 = { extrapolateLeft: "clamp", extrapolateRight: "clamp" } as const;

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
  sceneTime: number;
  changes: Changes;
  fullWidth?: boolean;
}> = ({ nodes, edges, groups, sceneTime, changes, fullWidth }) => {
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
  const routes = routeEdges(edges, nodeMap);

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

      {/* SVG Edges: routed from node sides, colour wipes along the line, arrow heads, travelling pulse */}
      <svg
        width={width}
        height={height}
        style={{ position: "absolute", inset: 0, pointerEvents: "none", zIndex: 1 }}
      >
        {edges.map((e) => {
          const route = routes.get(e.id);
          if (!route) return null;
          const status = e.status ?? "default";
          const color = PALETTE[status];
          const active = status !== "default";
          const d = toPath(route.points);
          const progress = active
            ? interpolate(sceneTime - (changes.edgeStatus[e.id] ?? -99), [0, 0.55], [0, 1], clamp01)
            : 0;
          const pulseStart = changes.edgePulse[e.id];
          const showPulse = e.pulse && pulseStart !== undefined && sceneTime >= pulseStart;
          const phase = showPulse ? ((sceneTime - pulseStart) % 1.4) / 1.4 : 0;
          const labelW = e.label ? e.label.length * 7.8 + 24 : 0;
          return (
            <g key={e.id}>
              <path d={d} stroke={PALETTE.default} strokeWidth={3} fill="none" strokeLinejoin="round" strokeDasharray={e.dashed ? "8 6" : undefined} />
              {active && (
                <path
                  d={d}
                  stroke={color}
                  strokeWidth={3.5}
                  fill="none"
                  strokeLinejoin="round"
                  strokeDasharray={e.dashed ? "8 6" : `${route.length} ${route.length}`}
                  strokeDashoffset={e.dashed ? 0 : route.length * (1 - progress)}
                  opacity={e.dashed ? progress : 1}
                />
              )}
              <polygon points={arrowHead(route)} fill={progress > 0.9 ? color : PALETTE.default} />
              {showPulse &&
                [0, 1, 2].map((k) => {
                  const t = phase - k * 0.06;
                  if (t < 0) return null;
                  const [px, py] = pointAt(route, t * route.length);
                  return <circle key={k} cx={px} cy={py} r={8 - k * 2} fill={color} opacity={1 - k * 0.3} />;
                })}
              {e.label && (
                <g transform={`translate(${route.label[0]}, ${route.label[1]})`}>
                  <rect
                    x={-labelW / 2}
                    y={-14}
                    width={labelW}
                    height={28}
                    rx={7}
                    fill={PALETTE.terminal}
                    stroke={active ? color : PALETTE.border}
                    strokeWidth={1.5}
                  />
                  <text
                    textAnchor="middle"
                    dominantBaseline="central"
                    fill={active ? color : PALETTE.muted}
                    fontSize={13}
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
        const glow = interpolate(sceneTime - (changes.node[n.id] ?? -99), [0, 0.9], [1, 0], clamp01);
        const glowHex = Math.round(glow * 150).toString(16).padStart(2, "0");
        return (
          <div
            key={n.id}
            style={{
              transform: `scale(${1 + 0.03 * glow})`,
              position: "absolute",
              left: pos.x,
              top: pos.y,
              width: pos.w,
              backgroundColor: PALETTE.card,
              border: `2px solid ${borderColor}`,
              borderRadius: 12,
              padding: "12px 14px",
              zIndex: 2,
              boxShadow: `0 10px 25px ${PALETTE.shadow}, 0 0 ${30 * glow}px ${borderColor}${glowHex}`,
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
              {n.icon && (
                <NodeIcon
                  kind={n.icon}
                  color={n.status && n.status !== "default" ? borderColor : PALETTE.muted}
                />
              )}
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
  applyTheme(data.theme);
  const showCaptions = data.showCaptions ?? false; // captions are still exported as out/<name>.srt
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
  const sceneEndFrame = Math.round((currentScene.endSec ?? data.durationSec) * fps);
  const fadeFrames = Math.max(2, Math.round(0.25 * fps));
  const sceneFade = Math.min(
    interpolate(frame - sceneStartFrame, [0, fadeFrames], [0, 1], clamp01),
    interpolate(frame, [sceneEndFrame - fadeFrames, sceneEndFrame], [1, 0], clamp01)
  );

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

  const changes: Changes = { node: {}, edgeStatus: {}, edgePulse: {} };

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
      for (const id of Object.keys(st.nodeUpdates)) changes.node[id] = st.atSec ?? 0;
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
        if (upd.status !== undefined) changes.edgeStatus[id] = st.atSec ?? 0;
        if (upd.pulse) changes.edgePulse[id] = st.atSec ?? 0;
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
      <div
        style={{
          display: "flex", alignItems: "center", gap: 28, height: 44,
          visibility: currentScene.layout === "title" ? "hidden" : "visible",
        }}
      >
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
                            color: PALETTE.muted,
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
                              : PALETTE.muted,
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
              sceneTime={sceneTime}
              changes={changes}
            />
          </div>
        )}

        {currentScene.layout === "diagram" && (
          <DiagramCanvas
            nodes={nodes}
            edges={edges}
            groups={groups}
            sceneTime={sceneTime}
              changes={changes}
            fullWidth
          />
        )}

        {currentScene.layout === "title" && <TitleLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "stats" && <StatsLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "sequence" && <SequenceLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "chart" && <ChartLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "bullets" && <BulletsLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "comparison" && <ComparisonLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "timeline" && <TimelineLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "screenshot" && <ScreenshotLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "code" && <CodeLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "diff" && <DiffLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "terminal" && <TerminalLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "callout" && <CalloutLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "state" && <StateLayout scene={currentScene} t={sceneTime} data={data} />}
        {currentScene.layout === "outro" && <OutroLayout scene={currentScene} t={sceneTime} data={data} />}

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
                  opacity: interpolate(sceneTime - (r.atSec ?? 0), [0, 0.4], [0, 1], clamp01),
                  transform: `translateY(${interpolate(sceneTime - (r.atSec ?? 0), [0, 0.4], [14, 0], clamp01)}px)`,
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

      {/* TAKEAWAY FOOTER (scene.footer, shown when footerTrigger is spoken) */}
      {currentScene.footer && (
        <div
          style={{
            position: "absolute", left: 0, right: 0, bottom: showCaptions ? 158 : 36, display: "flex", justifyContent: "center",
            opacity: reveal(sceneTime, currentScene.footerAtSec ?? 2, 0.5) * sceneFade,
            transform: `translateY(${(1 - reveal(sceneTime, currentScene.footerAtSec ?? 2, 0.5)) * 18}px)`,
          }}
        >
          <div
            style={{
              fontSize: 30, fontWeight: 700, color: PALETTE.blue, backgroundColor: `${PALETTE.blue}18`,
              border: `2px solid ${PALETTE.blue}`, padding: "10px 34px", borderRadius: 16,
            }}
          >
            {currentScene.footer}
          </div>
        </div>
      )}

      {showCaptions && (
        <>
      {/* WORD-BY-WORD CAPTIONS. Words are inline-blocks separated by real spaces so long phrases WRAP
          (bare adjacent inline spans have no break opportunity and ran off the right edge of the frame). */}
      <div
        style={{
          height: 118,
          display: "flex",
          alignItems: "center",
          justifyContent: "center",
          textAlign: "center",
        }}
      >
        {currentCaption && (
          <div style={{ fontSize: 36, fontWeight: 700, lineHeight: 1.3, maxWidth: 1500 }}>
            {currentCaption.words.map((w, i) => {
              const isSpoken = timeSec >= w.start && timeSec <= w.end;
              return (
                <React.Fragment key={i}>
                  <span
                    style={{
                      display: "inline-block",
                      color: isSpoken ? PALETTE.yellow : PALETTE.text,
                      transform: isSpoken ? "translateY(-2px)" : "none",
                    }}
                  >
                    {w.text}
                  </span>{" "}
                </React.Fragment>
              );
            })}
          </div>
        )}
      </div>
        </>
      )}
    </AbsoluteFill>
  );
};
