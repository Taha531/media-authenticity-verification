// Panel contract (backend/app/panels.py validates; unknown types are ignored here).
// Every panel may carry `tab` (which result tab it belongs to) and `featured`
// (also shown, compact, in the Overview "Why this verdict" card).
type Base = { title: string; caption?: string; tab?: string; featured?: boolean };

export type FramesPanel = Base & {
  type: "frames";
  frames: { t: number | null; image: string; overlay: string; intensity: number; score?: number | null }[];
  colormap?: "magma" | "diverging";
  legend?: [string, string];
  intensity_label?: string;
};
export type HeatmapPanel = Base & {
  type: "heatmap";
  z: number[][]; x_label: string; y_label: string;
  colormap?: "magma" | "diverging";
  x_ticks?: string[]; y_ticks?: string[];
  x_name?: string; y_name?: string; value_name?: string;
};
export type MeasurementItem = {
  name: string; value: number; p5: number | null; p95: number | null;
  percentile: number | null; meaning?: string; why?: string;
};
export type MeasurementsPanel = Base & { type: "measurements"; items: MeasurementItem[]; reference_label?: string };
export type TextPanel = Base & {
  type: "text"; paragraphs: string[];
  headings?: string[];                         // one per paragraph ("" = none)
  register?: "technical" | "plain";            // the two explanation tabs
  evidence_ids?: string[];
};
export type BarItem = { label: string; value: number; detail?: string };
export type BarsPanel = Base & { type: "bars"; items: BarItem[]; value_label?: string; signed?: boolean };
export type TimelinePoint = { x: number; y: number; label?: string };
export type TimelinePanel = Base & {
  type: "timeline"; points: TimelinePoint[]; x_label: string; y_label: string;
  signed?: boolean; y_range?: [number, number];
  bands?: { from: number; to: number; label?: string }[];
  highlight?: number[];
};
export type Region = { label: string; box: [number, number, number, number]; value: number; detail?: string; outside?: boolean };
export type RegionsPanel = Base & {
  type: "regions"; image: string; overlay?: string; regions: Region[];
  scale?: "ratio" | "signed"; value_label?: string;
};
export type Panel = FramesPanel | HeatmapPanel | MeasurementsPanel | TextPanel | BarsPanel | TimelinePanel | RegionsPanel;

const KNOWN = new Set(["frames", "heatmap", "measurements", "text", "bars", "timeline", "regions"]);

/** Panels the backend validated; unknown types are ignored, never rendered. */
export function getPanels(details: Record<string, unknown> | undefined): Panel[] {
  const p = details?.panels;
  if (!Array.isArray(p)) return [];
  return p.filter((x): x is Panel => !!x && typeof x === "object" && KNOWN.has((x as Panel).type));
}

export function findPanel<T extends Panel["type"]>(
  details: Record<string, unknown> | undefined, type: T,
): Extract<Panel, { type: T }> | undefined {
  return getPanels(details).find((p) => p.type === type) as Extract<Panel, { type: T }> | undefined;
}

export function isAnomalous(i: MeasurementItem): boolean {
  return i.p5 !== null && i.p95 !== null && (i.value < i.p5 || i.value > i.p95);
}

// Default tab per panel type, for plugins that do not set `tab` (older ones).
const DEFAULT_TAB: Record<Panel["type"], string> = {
  frames: "Heatmap", heatmap: "Frequency evidence", measurements: "Measurements",
  text: "Explanation", bars: "Signals", timeline: "Timeline", regions: "Face regions",
};
// Display order; tabs not listed go after these, in first-seen order.
const TAB_ORDER = ["Explanation (plain English)", "Explanation (technical)", "Face regions", "Heatmap", "Signals", "Timeline", "Time-frequency",
  "Frequency", "Frequency evidence", "Measurements", "Explanation"];

export function tabOf(p: Panel): string {
  return p.tab && p.tab.trim() ? p.tab : DEFAULT_TAB[p.type];
}

export function groupByTab(panels: Panel[]): { label: string; panels: Panel[] }[] {
  const m = new Map<string, Panel[]>();
  for (const p of panels) {
    const t = tabOf(p);
    if (!m.has(t)) m.set(t, []);
    m.get(t)!.push(p);
  }
  const rank = (t: string) => {
    const i = TAB_ORDER.indexOf(t);
    return i === -1 ? TAB_ORDER.length : i;
  };
  return [...m.entries()]
    .map(([label, ps]) => ({ label, panels: ps }))
    .sort((a, b) => rank(a.label) - rank(b.label));
}

export function keyFindings(details: Record<string, unknown> | undefined): string[] {
  const k = details?.key_findings;
  return Array.isArray(k) ? k.filter((s): s is string => typeof s === "string") : [];
}
