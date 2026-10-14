"use client";
/* eslint-disable @next/next/no-img-element -- base64 frames from the API, not optimisable */
import type { AnalyzeSuccess } from "@/lib/api";
import { getPanels, keyFindings, type Panel } from "@/lib/panels";
import BarsView from "./views/BarsView";
import TimelineView from "./views/TimelineView";
import RegionsView from "./views/RegionsView";
import FrequencyTab from "./FrequencyTab";

function Mini({ panel }: { panel: Panel }) {
  switch (panel.type) {
    case "regions": return <RegionsView panel={panel} compact />;
    case "bars": return <BarsView panel={panel} compact limit={4} />;
    case "timeline": return <TimelineView panel={panel} compact />;
    case "heatmap": return <FrequencyTab panel={panel} compact />;
    case "frames": {
      const f = panel.frames.reduce((a, b) => (Math.abs(b.intensity) > Math.abs(a.intensity) ? b : a));
      return (
        <figure className="relative mx-auto aspect-square w-full max-w-[15rem] overflow-hidden rounded-xl bg-black">
          <img src={`data:image/jpeg;base64,${f.image}`} alt="Analysed image" className="absolute inset-0 h-full w-full object-cover" />
          <img src={`data:image/png;base64,${f.overlay}`} alt="" aria-hidden="true" className="absolute inset-0 h-full w-full object-cover opacity-70" />
        </figure>
      );
    }
    default: return null;
  }
}

const VERDICT_TEXT: Record<string, string> = {
  FAKE: "text-verdict-fake", REAL: "text-verdict-real", UNCERTAIN: "text-verdict-uncertain",
};

/** "Why this verdict" at a glance: the plugin's number-backed findings plus compact
 *  versions of the panels it marked `featured`. Every element links to a full tab. */
export default function WhyCard({ result }: { result: AnalyzeSuccess }) {
  const findings = keyFindings(result.details);
  const featured = getPanels(result.details).filter((p) => p.featured).slice(0, 3);
  if (!findings.length && !featured.length) return null;
  return (
    <section className="rounded-2xl border border-line bg-surface-muted/60 p-5" aria-labelledby="why-title">
      <h3 id="why-title" className="font-extrabold">
        Why <span className={VERDICT_TEXT[result.decision]}>{result.decision}</span>: the evidence at a glance
      </h3>
      {findings.length > 0 && (
        <ol className="mt-3 space-y-2">
          {findings.map((f, k) => (
            <li key={k} className="flex gap-3 text-sm leading-relaxed">
              <span className="num mt-0.5 flex h-5 w-5 shrink-0 items-center justify-center rounded-full bg-navy-900 text-[11px] font-bold text-white dark:bg-brand-orange">{k + 1}</span>
              <span>{f}</span>
            </li>
          ))}
        </ol>
      )}
      {featured.length > 0 && (
        <div className={`mt-5 grid gap-5 ${featured.length > 1 ? "md:grid-cols-2" : ""} ${featured.length > 2 ? "xl:grid-cols-3" : ""}`}>
          {featured.map((p, k) => (
            <div key={k} className="min-w-0 rounded-xl border border-line bg-[var(--surface)] p-4">
              <div className="mb-3 text-xs font-bold uppercase tracking-wide text-ink-muted">{p.title}</div>
              <Mini panel={p} />
            </div>
          ))}
        </div>
      )}
      <p className="mt-4 text-xs text-ink-muted">
        Each item is a measured counterfactual on this file (something was removed and the file re-scored), not
        generated text. The tabs below show every measurement in full.
      </p>
    </section>
  );
}
