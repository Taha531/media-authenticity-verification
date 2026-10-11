import PageHeader from "@/components/site/PageHeader";
import Reveal from "@/components/site/Reveal";
import ArchitectureDiagram from "@/components/how/ArchitectureDiagram";
import { GLOSSARY, HOW_STEPS } from "@/lib/content";

export default function HowItWorksPage() {
  return (
    <>
      <PageHeader eyebrow="How it works" title="How the detection works"
        subtitle="From upload to verdict, and what each part of the video model looks for." />
      <div className="container-page space-y-16 py-12">
        <section>
          <h2 className="text-2xl font-extrabold">The pipeline</h2>
          <ol className="mt-6 grid gap-4 md:grid-cols-4">
            {HOW_STEPS.map((s, i) => (
              <li key={s.title} className="card p-5">
                <span className="num text-2xl font-bold text-brand-orange">0{i + 1}</span>
                <h3 className="mt-1 font-extrabold">{s.title}</h3>
                <p className="mt-1 text-sm text-ink-muted">{s.text}</p>
              </li>
            ))}
          </ol>
          <p className="mt-4 text-sm text-ink-muted">
            Each model runs in its own isolated process. The uploaded file is written to a temporary location,
            analysed, and deleted in the same request.
          </p>
        </section>

        <Reveal>
          <section>
            <h2 className="text-2xl font-extrabold">Inside FSV-Net (video)</h2>
            <p className="mt-2 text-ink-muted">Click a branch to see what it measures and why it is there.</p>
            <div className="mt-6"><ArchitectureDiagram /></div>
          </section>
        </Reveal>

        <Reveal>
          <section>
            <h2 className="text-2xl font-extrabold">Glossary</h2>
            <div className="mt-6 grid gap-3 md:grid-cols-2">
              {GLOSSARY.map((g) => (
                <details key={g.term} className="card group p-4">
                  <summary className="focus-ring cursor-pointer list-none font-bold">
                    <span className="mr-2 inline-block text-brand-orange transition group-open:rotate-90" aria-hidden="true">›</span>
                    {g.term}
                  </summary>
                  <p className="mt-2 text-sm text-ink-muted">{g.text}</p>
                </details>
              ))}
            </div>
          </section>
        </Reveal>
      </div>
    </>
  );
}
