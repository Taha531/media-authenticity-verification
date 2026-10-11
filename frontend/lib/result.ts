import type { AnalyzeSuccess } from "@/lib/api";

type Decision = AnalyzeSuccess["decision"];

export const VERDICT_STYLE: Record<Decision, { text: string; bg: string; ring: string; label: string }> = {
  REAL: { text: "text-verdict-real", bg: "bg-verdict-real", ring: "#2b7a78", label: "Likely authentic" },
  FAKE: { text: "text-verdict-fake", bg: "bg-verdict-fake", ring: "#e21f25", label: "Likely manipulated" },
  UNCERTAIN: { text: "text-verdict-uncertain", bg: "bg-verdict-uncertain", ring: "#d97706", label: "Undecided" },
};

const num = (v: unknown): v is number => typeof v === "number" && Number.isFinite(v);

/** P(manipulated) when the plugin reports it; otherwise the plugin's own score. */
export function gaugeValue(r: AnalyzeSuccess): { value: number; label: string } {
  const p = r.details?.p_fake;
  return num(p) ? { value: p, label: "P(manipulated)" } : { value: r.score, label: "Model score" };
}

/** Real/fake cut-offs to mark on the gauge, only when the plugin states them and p_fake is shown. */
export function thresholdMarks(r: AnalyzeSuccess): number[] {
  const d = r.details ?? {};
  if (!num(d.p_fake)) return [];
  const band = d.uncertain_band;
  if (Array.isArray(band) && band.length === 2 && band.every(num)) return band as number[];
  if (num(d.real_threshold) && num(d.fake_threshold)) return [d.real_threshold, d.fake_threshold];
  return [];
}
