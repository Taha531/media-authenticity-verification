"use client";
import { useEffect, useState } from "react";
import PageHeader from "@/components/site/PageHeader";
import Reveal from "@/components/site/Reveal";
import MetricChart, { type ChartRow } from "@/components/models/MetricChart";
import FigureGallery from "@/components/models/FigureGallery";
import { getResearch, listModels, type ModelInfo, type Research, type ResearchRow } from "@/lib/api";
import { MODEL_COPY, shortModelName } from "@/lib/content";

const n = (v: ResearchRow[string]) => (typeof v === "number" ? v : null);

function chartRows(r: Research): ChartRow[] {
  const brier = new Map(r.calibration.map((c) => [String(c.model), n(c.Brier)]));
  return r.comparison.map((c) => {
    const name = String(c.Model);
    return {
      name,
      short: shortModelName(name),
      values: { "ROC-AUC": n(c["ROC-AUC"]), "Balanced Acc.": n(c["Balanced Acc."]),
                ECE: n(c.ECE), Brier: brier.get(name) ?? null },
    };
  });
}

function Table({ rows }: { rows: ResearchRow[] }) {
  if (!rows.length) return null;
  const cols = Object.keys(rows[0]);
  return (
    <div className="overflow-x-auto">
      <table className="w-full text-sm">
        <thead><tr className="border-b border-line text-left text-ink-muted">
          {cols.map((c) => <th key={c} scope="col" className="py-2 pr-4 font-semibold">{c}</th>)}
        </tr></thead>
        <tbody>
          {rows.map((r, i) => (
            <tr key={i} className="border-b border-line">
              {cols.map((c) => (
                <td key={c} className={`py-2 pr-4 ${typeof r[c] === "number" ? "num" : ""}`}>
                  {typeof r[c] === "number" ? (r[c] as number).toFixed(4) : (r[c] ?? "—")}
                </td>
              ))}
            </tr>
          ))}
        </tbody>
      </table>
    </div>
  );
}

export default function ModelsPage() {
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [research, setResearch] = useState<Research | null>(null);
  const [error, setError] = useState("");

  useEffect(() => {
    listModels().then(setModels).catch((e: Error) => setError(e.message));
    getResearch().then(setResearch).catch((e: Error) => setError(e.message));
  }, []);

  const rows = research ? chartRows(research) : [];
  const b0 = rows.find((r) => r.short === "B0")?.values["ROC-AUC"];
  const c3 = rows.find((r) => r.short === "C3")?.values["ROC-AUC"];

  return (
    <>
      <PageHeader eyebrow="Models" title="Detection models"
        subtitle="What each installed model detects, how it was evaluated, and where it falls short." />
      <div className="container-page space-y-16 py-12">
        {error && <p role="alert" className="text-verdict-fake">{error}</p>}

        <section>
          <h2 className="text-2xl font-extrabold">Installed models</h2>
          <div className="mt-6 grid gap-6 md:grid-cols-3">
            {models.map((m, i) => {
              const copy = MODEL_COPY[m.media_type];
              return (
                <Reveal key={m.id} delay={i * 0.08} className="h-full">
                  <article className="card h-full space-y-3 p-6">
                    <div className="flex items-center justify-between gap-2">
                      <span className="chip bg-navy-900 text-white">{m.media_type}</span>
                      {m.is_default && <span className="chip bg-verdict-real/10 text-verdict-real">default</span>}
                    </div>
                    <h3 className="font-extrabold">{m.name}</h3>
                    {copy && (<>
                      <p className="text-sm">{copy.detects}</p>
                      <p className="text-sm text-ink-muted">{copy.input}</p>
                      <ul className="list-disc space-y-1 pl-5 text-sm text-ink-muted">
                        {copy.limits.map((l) => <li key={l}>{l}</li>)}
                      </ul>
                    </>)}
                    <p className="num text-xs text-ink-muted">accepts {m.accepts.join(" ")}</p>
                  </article>
                </Reveal>
              );
            })}
          </div>
        </section>

        {rows.length > 0 && (
          <section className="grid gap-8 lg:grid-cols-2">
            <Reveal>
              <h2 className="text-2xl font-extrabold">FSV-Net variants compared</h2>
              <p className="mt-2 text-ink-muted">
                B0 is the conventional baseline (spatial + frequency + SRM). C1 adds TSC, C2 adds LMF, and C3 is the
                proposed full model with both. All were tested on an identity-disjoint split of Celeb-DF-v2.
              </p>
              {typeof b0 === "number" && typeof c3 === "number" && (
                <p className="mt-4 rounded-xl border-l-4 border-brand-orange bg-brand-orange/10 p-4 text-sm">
                  <strong>Reported as a negative result:</strong> the proposed C3 reaches ROC-AUC{" "}
                  <span className="num">{c3.toFixed(3)}</span>, below the B0 baseline&rsquo;s{" "}
                  <span className="num">{b0.toFixed(3)}</span>. The added channels did not help on honest,
                  identity-disjoint test data, and the project says so rather than hiding it.
                </p>
              )}
              <p className="mt-4 text-sm text-ink-muted">
                At the default 0.5 threshold every variant labels nearly every test clip FAKE (balanced accuracy
                ≈ 0.50), so the threshold-free ROC-AUC is the fairer comparison.
              </p>
            </Reveal>
            <Reveal delay={0.1}><div className="card p-6"><MetricChart rows={rows} /></div></Reveal>
          </section>
        )}

        {research && research.ablations.length > 0 && (
          <Reveal>
            <section>
              <h2 className="text-2xl font-extrabold">Ablations: does each channel help?</h2>
              <p className="mt-2 text-ink-muted">
                Change in ROC-AUC between two variants, with its confidence interval. &ldquo;RESOLVED&rdquo; means
                the interval excludes zero.
              </p>
              <div className="card mt-6 p-4"><Table rows={research.ablations} /></div>
            </section>
          </Reveal>
        )}

        {research && (research.leakage.length > 0 || research.integrity.length > 0) && (
          <Reveal>
            <section>
              <h2 className="text-2xl font-extrabold">Honest evaluation: identity leakage</h2>
              <p className="mt-2 text-ink-muted">
                If the same person appears in training and test clips, a detector can memorise faces instead of
                artefacts, and its score is inflated. Common splits leak identities heavily; this project&rsquo;s
                split shares none.
              </p>
              <div className="mt-6 grid gap-6 lg:grid-cols-2">
                {research.integrity.length > 0 && <div className="card p-4"><Table rows={research.integrity} /></div>}
                {research.leakage.length > 0 && <div className="card p-4"><Table rows={research.leakage} /></div>}
              </div>
            </section>
          </Reveal>
        )}

        {research && research.figures.length > 0 && (
          <section>
            <h2 className="text-2xl font-extrabold">Result figures</h2>
            <p className="mt-2 text-ink-muted">From Surya&rsquo;s evaluation. Click a figure to enlarge it.</p>
            <div className="mt-6"><FigureGallery figures={research.figures} /></div>
          </section>
        )}
      </div>
    </>
  );
}
