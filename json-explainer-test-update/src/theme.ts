import { ThemeColor } from "./types";

export type PaletteKey = ThemeColor | "bg" | "card" | "terminal" | "border" | "text" | "muted" | "shadow";

export const THEMES: Record<"dark" | "light", Record<PaletteKey, string>> = {
  dark: {
    bg: "#1A1D1F", card: "#24272B", terminal: "#131517", border: "#363A40", text: "#F3F4F6", muted: "#9CA3AF",
    shadow: "rgba(0,0,0,0.35)", default: "#363A40", green: "#4ADE80", yellow: "#FACC15", red: "#F87171", blue: "#60A5FA",
  },
  light: {
    bg: "#F8FAFC", card: "#FFFFFF", terminal: "#EEF2F7", border: "#CBD5E1", text: "#0F172A", muted: "#64748B",
    shadow: "rgba(15,23,42,0.12)", default: "#CBD5E1", green: "#16A34A", yellow: "#D97706", red: "#DC2626", blue: "#2563EB",
  },
};

// Mutable on purpose: the composition calls applyTheme() once per render, before any child renders.
export const PALETTE: Record<PaletteKey, string> = { ...THEMES.dark };

export const applyTheme = (name?: string) => {
  Object.assign(PALETTE, THEMES[name === "light" ? "light" : "dark"]);
};

/** Colour for a status; "default"/undefined falls back to `fallback` (new layouts want colour, not grey). */
export const tone = (status?: ThemeColor, fallback: ThemeColor = "blue") =>
  PALETTE[status && status !== "default" ? status : fallback];
