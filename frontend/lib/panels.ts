export type FramesPanel = {
  type: "frames"; title: string; caption?: string;
  frames: { t: number | null; image: string; overlay: string; intensity: number }[];
};
export type HeatmapPanel = {
  type: "heatmap"; title: string; caption?: string;
  z: number[][]; x_label: string; y_label: string;
};
export type MeasurementItem = {
  name: string; value: number; p5: number | null; p95: number | null;
  percentile: number | null; meaning?: string; why?: string;
};
export type MeasurementsPanel = { type: "measurements"; title: string; caption?: string; items: MeasurementItem[] };
export type TextPanel = { type: "text"; title: string; caption?: string; paragraphs: string[] };
export type Panel = FramesPanel | HeatmapPanel | MeasurementsPanel | TextPanel;

const KNOWN = new Set(["frames", "heatmap", "measurements", "text"]);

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
