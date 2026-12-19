// Edge routing for the grid diagram: edges leave from the SIDES of nodes (not their centres),
// parallel edges are fanned out along a side, and every edge gets a polyline we can animate along.

export type Rect = { x: number; y: number; w: number; h: number };
export type Point = [number, number];
export type Routed = {
  id: string;
  points: Point[];
  segLens: number[];
  length: number;
  label: Point; // middle of the longest segment
};

type Side = "left" | "right" | "top" | "bottom";
type EdgeLike = { id: string; from: string; to: string };

const SPREAD = 26;

const center = (r: Rect): Point => [r.x + r.w / 2, r.y + r.h / 2];

function sidesFor(a: Rect, b: Rect): [Side, Side] {
  const [ax, ay] = center(a);
  const [bx, by] = center(b);
  const dx = bx - ax;
  const dy = by - ay;
  if (Math.abs(dx) >= Math.abs(dy)) return dx >= 0 ? ["right", "left"] : ["left", "right"];
  return dy >= 0 ? ["bottom", "top"] : ["top", "bottom"];
}

function sidePoint(r: Rect, side: Side, offset: number): Point {
  const [cx, cy] = center(r);
  switch (side) {
    case "right":
      return [r.x + r.w, cy + offset];
    case "left":
      return [r.x, cy + offset];
    case "top":
      return [cx + offset, r.y];
    default:
      return [cx + offset, r.y + r.h];
  }
}

export function routeEdges(edges: EdgeLike[], rects: Map<string, Rect>): Map<string, Routed> {
  type Use = { edgeId: string; role: "s" | "e"; other: Rect };
  const info = new Map<string, { sides: [Side, Side]; from: Rect; to: Rect }>();
  const groups = new Map<string, Use[]>();

  for (const e of edges) {
    const from = rects.get(e.from);
    const to = rects.get(e.to);
    if (!from || !to) continue;
    const sides = sidesFor(from, to);
    info.set(e.id, { sides, from, to });
    const k1 = `${e.from}:${sides[0]}`;
    const k2 = `${e.to}:${sides[1]}`;
    groups.set(k1, [...(groups.get(k1) ?? []), { edgeId: e.id, role: "s", other: to }]);
    groups.set(k2, [...(groups.get(k2) ?? []), { edgeId: e.id, role: "e", other: from }]);
  }

  const offsets = new Map<string, number>(); // `${edgeId}:${s|e}` -> offset along the side
  for (const [key, uses] of groups) {
    const side = key.split(":")[1] as Side;
    const vertical = side === "left" || side === "right"; // offset runs along y for left/right sides
    uses.sort((p, q) => (vertical ? center(p.other)[1] - center(q.other)[1] : center(p.other)[0] - center(q.other)[0]));
    uses.forEach((u, i) => {
      offsets.set(`${u.edgeId}:${u.role}`, (i - (uses.length - 1) / 2) * SPREAD);
    });
  }

  const out = new Map<string, Routed>();
  edges.forEach((e, idx) => {
    const r = info.get(e.id);
    if (!r) return;
    const [sA, sB] = r.sides;
    const clampOff = (rect: Rect, side: Side, off: number) => {
      const limit = (side === "left" || side === "right" ? rect.h : rect.w) / 2 - 16;
      return Math.max(-limit, Math.min(limit, off));
    };
    const start = sidePoint(r.from, sA, clampOff(r.from, sA, offsets.get(`${e.id}:s`) ?? 0));
    const end = sidePoint(r.to, sB, clampOff(r.to, sB, offsets.get(`${e.id}:e`) ?? 0));
    const jitter = ((idx % 3) - 1) * 16; // keeps unrelated elbows from sharing one vertical/horizontal run
    let points: Point[];
    if (sA === "left" || sA === "right") {
      if (Math.abs(start[1] - end[1]) < 3) points = [start, [end[0], start[1]]];
      else {
        const mid = (start[0] + end[0]) / 2 + jitter;
        points = [start, [mid, start[1]], [mid, end[1]], end];
      }
    } else if (Math.abs(start[0] - end[0]) < 3) points = [start, [start[0], end[1]]];
    else {
      const mid = (start[1] + end[1]) / 2 + jitter;
      points = [start, [start[0], mid], [end[0], mid], end];
    }
    const segLens = points.slice(1).map((p, i) => Math.hypot(p[0] - points[i][0], p[1] - points[i][1]));
    const longest = segLens.indexOf(Math.max(...segLens));
    const a = points[longest];
    const b = points[longest + 1];
    out.set(e.id, {
      id: e.id,
      points,
      segLens,
      length: segLens.reduce((s, v) => s + v, 0),
      label: [(a[0] + b[0]) / 2, (a[1] + b[1]) / 2],
    });
  });
  return out;
}

export const toPath = (pts: Point[]) => pts.map((p, i) => `${i ? "L" : "M"} ${p[0]} ${p[1]}`).join(" ");

/** Point at distance `d` along the polyline. */
export function pointAt(r: Routed, d: number): Point {
  let left = Math.max(0, Math.min(r.length, d));
  for (let i = 0; i < r.segLens.length; i++) {
    if (left <= r.segLens[i] || i === r.segLens.length - 1) {
      const t = r.segLens[i] === 0 ? 0 : left / r.segLens[i];
      const a = r.points[i];
      const b = r.points[i + 1];
      return [a[0] + (b[0] - a[0]) * t, a[1] + (b[1] - a[1]) * t];
    }
    left -= r.segLens[i];
  }
  return r.points[r.points.length - 1];
}

/** Arrow-head polygon (triangle) at the end of the polyline. */
export function arrowHead(r: Routed, size = 11): string {
  const p = r.points[r.points.length - 1];
  const q = r.points[r.points.length - 2];
  const ang = Math.atan2(p[1] - q[1], p[0] - q[0]);
  const pt = (a: number, d: number): Point => [p[0] - Math.cos(ang + a) * d, p[1] - Math.sin(ang + a) * d];
  const l = pt(0.45, size);
  const rr = pt(-0.45, size);
  return `${p[0]},${p[1]} ${l[0]},${l[1]} ${rr[0]},${rr[1]}`;
}
