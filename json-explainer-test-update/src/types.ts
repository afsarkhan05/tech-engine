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

export type Scene = {
  id: string;
  chapterId: string;
  layout: "chapter" | "split" | "diagram" | "matrix";
  narration: string;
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
};

export type CaptionWord = { text: string; start: number; end: number };
export type CaptionSegment = { startSec: number; endSec: number; words: CaptionWord[] };

export type VideoProject = {
  topic: string;
  fps?: number;
  tts?: "auto" | "kokoro" | "edge" | "none";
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
