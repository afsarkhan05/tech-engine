export type ThemeColor = "default" | "green" | "yellow" | "red" | "blue";

export type TableRow = {
  text: string;
  state: "pending" | "committed" | "rolledback" | "info";
};

export type DiagramNode = {
  id: string;
  title: string;
  subtitle?: string;
  badge?: string;
  icon?: "globe" | "server" | "db" | "queue" | "cloud" | "lock" | "code" | "shield";
  col: number; // 0, 1, 2
  row: number; // 0, 1, 2
  status?: ThemeColor;
  methods?: string[];
  annotation?: string;
  table?: {
    name: string;
    rows: TableRow[];
  };
};

export type DiagramEdge = {
  id: string;
  from: string;
  to: string;
  label?: string;
  status?: ThemeColor;
  dashed?: boolean;
  pulse?: boolean;
};

export type DiagramGroup = {
  id: string;
  label: string;
  nodeIds: string[];
  color?: ThemeColor;
  stepsTotal?: number;
  stepsActive?: number[];
};

export type MatrixRow = {
  label: string;
  trigger?: string; // phrase in the narration that reveals this row (default: spread evenly)
  atSec?: number; // filled in by pipeline.py
  cells: {
    text: string;
    tone?: "allows" | "prevents" | "neutral" | "warn";
  }[];
};

export type SceneStep = {
  trigger?: string;       // Phrase in narration to auto-sync this step!
  atSec?: number;         // Populated automatically by pipeline.py
  code?: string[];
  highlightLines?: number[];
  highlightColor?: ThemeColor;
  highlightLinesAfter?: number[];  // diff: lines to highlight in the After code
  showAfter?: boolean;             // diff: reveal the After panel at this step
  note?: string;                   // code / diff / state: caption for this step (empty string clears it)
  ops?: StateOp[];                 // state: changes applied at this step
  logs?: string[];
  nodeUpdates?: Record<
    string,
    {
      status?: ThemeColor;
      badge?: string;
      rows?: TableRow[];
    }
  >;
  edgeUpdates?: Record<
    string,
    {
      status?: ThemeColor;
      dashed?: boolean;
      pulse?: boolean;
      label?: string;
    }
  >;
  groupUpdates?: Record<string, { stepsActive?: number[] }>;
};

export type Timed = { trigger?: string; atSec?: number };
export type StatCard = Timed & { value: string; label?: string; before?: string; delta?: string; deltaGood?: boolean; status?: ThemeColor };
export type Actor = { id: string; label: string; icon?: DiagramNode["icon"]; status?: ThemeColor };
export type Message = Timed & { from: string; to: string; label?: string; status?: ThemeColor; dashed?: boolean };
export type Bar = Timed & { label: string; value: number; status?: ThemeColor };
export type Series = Timed & { name: string; values: number[]; status?: ThemeColor };
export type Point = Timed & { text: string };
export type Column = { heading: string; status?: ThemeColor; items: Point[] };
export type Lane = { id: string; label: string };
export type TimelineEvent = Timed & { lane: string; label: string; start?: number; width?: number; status?: ThemeColor };

export type Callout = Timed & {
  x?: number; y?: number; w?: number; h?: number; // percent of the image (0-100)
  label?: string;
  status?: ThemeColor;
  zoom?: boolean; // zoom into this region when it appears
  reset?: boolean; // zoom back out (no highlight drawn)
};

export type Scene = {
  id: string;
  chapterId: string;
  layout:
    | "chapter" | "split" | "diagram" | "matrix"
    | "screenshot" | "title" | "stats" | "sequence" | "chart" | "bullets" | "comparison" | "timeline" | "outro"
    | "code" | "diff" | "terminal" | "callout" | "state";
  narration: string;
  audio?: string;   // your own recording for this scene; default voice/<topic>/<id>.mp3 if present
  startSec?: number;
  endSec?: number;
  // Layout-specific data
  chapterNumber?: string;
  chapterTitle?: string;
  chapterSubtitle?: string;
  filename?: string;
  initialCode?: string[];
  initialLogs?: string[];
  nodes?: DiagramNode[];
  edges?: DiagramEdge[];
  groups?: DiagramGroup[];
  matrixColumns?: string[];
  matrixRows?: MatrixRow[];
  steps?: SceneStep[];
  // title / outro / generic
  title?: string;
  subtitle?: string;
  tags?: string[];
  icons?: DiagramNode["icon"][];
  footer?: string;
  footerTrigger?: string;
  footerAtSec?: number;
  // screenshot
  image?: string; // file under public/, e.g. "images/grafana.png"
  frame?: "browser" | "window" | "none";
  url?: string;
  callouts?: Callout[];
  imageWidth?: number; // filled in by pipeline.py
  imageHeight?: number;
  // stats, sequence, chart, bullets, comparison, timeline
  stats?: StatCard[];
  actors?: Actor[];
  messages?: Message[];
  mode?: "bar" | "line";
  bars?: Bar[];
  series?: Series[];
  xLabels?: string[];
  unit?: string;
  points?: Point[];
  columns?: Column[];
  lanes?: Lane[];
  events?: TimelineEvent[];
  // code: initialCode + steps (highlightLines / note).  diff: initialCode = before, afterCode = after
  afterCode?: string[];
  beforeTitle?: string;   // default "Before"
  afterTitle?: string;    // default "After"
  // terminal: typed commands and their output, revealed one by one
  terminal?: TermLine[];
  prompt?: string;        // default "$"
  // callout: one big statement, or a myth-vs-fact pair (points[0] = myth, points[1] = fact)
  variant?: "statement" | "mythfact";
  statement?: string;     // wrap words in *asterisks* to colour them
  // state: cells and pointers that change step by step (Kafka partitions, pools, queues, rings ...)
  tracks?: StateTrack[];
  pointers?: StatePointer[];
};

export type TermLine = {
  text: string;           // "$ kafka-topics ..." is typed as a command; anything else appears as output
  kind?: "cmd" | "out" | "err" | "warn" | "ok" | "dim";
  mark?: boolean;         // draw attention to this line
  trigger?: string;
  atSec?: number;
};

export type StateCell = { text: string; sub?: string; status?: ThemeColor };
export type StateTrack = {
  id: string;
  label?: string;
  shape?: "row" | "ring";         // default row
  indices?: boolean;              // numbers under the cells (default true for rows)
  cells: (string | StateCell)[];  // initial cells
};
export type StatePointer = { id: string; label: string; track: string; index: number; status?: ThemeColor };
export type StateOp =
  | { op: "set"; track: string; index: number; text?: string; sub?: string; status?: ThemeColor }
  | { op: "push"; track: string; text: string; sub?: string; status?: ThemeColor }
  | { op: "pop"; track: string }
  | { op: "shift"; track: string }
  | { op: "move"; pointer: string; index: number; track?: string }
  | { op: "pointer"; id: string; label: string; track: string; index: number; status?: ThemeColor }
  | { op: "unpointer"; id: string };

export type CaptionWord = { text: string; start: number; end: number };
export type CaptionSegment = { startSec: number; endSec: number; words: CaptionWord[] };

export type VideoProject = {
  topic: string;
  channelName?: string;
  theme?: "dark" | "light";
  showCaptions?: boolean; // default false; the .srt file is always written
  kokoroSpeed?: number;
  kokoroPause?: number;
  voiceTrim?: boolean;       // trim silence at the ends of your recordings (default true)
  voiceNormalize?: boolean;  // level + gently compress each recording (default true)
  voiceDenoise?: number;     // noise reduction in dB, 0 = off (default 12)
  includeOutro?: boolean;
  fps?: number;
  tts?: "auto" | "kokoro" | "edge" | "none" | "recorded";
  kokoroVoice?: string;
  bgMusic?: string;
  meta?: { title?: string; description?: string; tags?: string[]; thumbnailText?: string };
  voice?: string;
  audioFile?: string;
  durationSec: number;
  chapters: { id: string; title: string }[];
  scenes: Scene[];
  captions: CaptionSegment[];
};
