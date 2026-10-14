import type { AnalyzeSuccess } from "@/lib/api";
import CountUp from "@/components/ui/CountUp";
import WhyCard from "./WhyCard";

type Stat = { label: string; value: number; decimals: number; suffix?: string };

function stats(d: Record<string, unknown>): Stat[] {
  const out: Stat[] = [];
  const n = (k: string) => (typeof d[k] === "number" && Number.isFinite(d[k]) ? (d[k] as number) : null);
  if (n("p_fake") !== null) out.push({ label: d.calibration ? "P(manipulated), calibrated" : "P(manipulated)", value: n("p_fake")! * 100, decimals: 1, suffix: "%" });
  if (n("frames") !== null) out.push({ label: "Frames analysed", value: n("frames")!, decimals: 0 });
  if (n("face_ratio") !== null) out.push({ label: "Frames with a face", value: n("face_ratio")! * 100, decimals: 0, suffix: "%" });
  if (n("seconds_analysed") !== null) out.push({ label: "Seconds analysed", value: n("seconds_analysed")!, decimals: 1, suffix: " s" });
  if (n("clip_seconds") !== null) out.push({ label: "Clip length", value: n("clip_seconds")!, decimals: 1, suffix: " s" });
  return out;
}

export default function OverviewTab({ result }: { result: AnalyzeSuccess }) {
  const d = result.details ?? {};
  const s = stats(d);
  const faceRatio = typeof d.face_ratio === "number" ? d.face_ratio : null;
  const errors = Array.isArray(d.evidence_errors) ? (d.evidence_errors as string[]) : [];
  const limitations = typeof d.limitations === "string" ? d.limitations : null;
  return (
    <div className="space-y-6">
      {faceRatio !== null && faceRatio < 0.6 && (
        <p role="alert" className="rounded-xl border border-verdict-uncertain/40 bg-verdict-uncertain/10 px-4 py-3 text-sm">
          <strong>Low reliability:</strong> a face was found in only {Math.round(faceRatio * 100)}% of the sampled
          frames, so the model mostly saw centre crops. Treat this verdict as unreliable.
        </p>
      )}
      <WhyCard result={result} />
      {s.length > 0 && (
        <div className="grid grid-cols-2 gap-4 md:grid-cols-4">
          {s.map((x) => (
            <div key={x.label} className="rounded-xl border border-line p-4">
              <div className="text-2xl font-bold"><CountUp value={x.value} decimals={x.decimals} suffix={x.suffix} /></div>
              <div className="mt-1 text-xs font-semibold text-ink-muted">{x.label}</div>
            </div>
          ))}
        </div>
      )}
      <div>
        <h3 className="mb-2 font-extrabold">Summary</h3>
        <p className="leading-relaxed text-ink-muted">{result.explanation}</p>
      </div>
      {limitations && (
        <div>
          <h3 className="mb-2 font-extrabold">Limitations</h3>
          <p className="text-sm leading-relaxed text-ink-muted">{limitations}</p>
        </div>
      )}
      {errors.length > 0 && (
        <div>
          <h3 className="mb-2 font-extrabold">Evidence not available for this file</h3>
          <ul className="list-disc space-y-1 pl-5 text-sm text-ink-muted">
            {errors.map((e) => <li key={e}>{e}</li>)}
          </ul>
        </div>
      )}
      <p className="text-xs text-ink-muted">
        The percentage is the model&rsquo;s probability of manipulation for this input, not a certainty that the
        media is fake. A low score means no evidence of the artefacts this model measures; it is not a certificate
        of authenticity.
      </p>
    </div>
  );
}
