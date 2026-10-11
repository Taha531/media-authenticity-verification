import PageHeader from "@/components/site/PageHeader";
import Reveal from "@/components/site/Reveal";
import { CAN_CANNOT, CREDITS, SITE } from "@/lib/content";

export default function AboutPage() {
  return (
    <>
      <PageHeader eyebrow="About" title="About this project"
        subtitle="A capstone project at PES University, built with the Center for Information Security, Forensics and Cyber Resilience." />
      <div className="container-page space-y-16 py-12">
        <Reveal>
          <section className="grid gap-8 lg:grid-cols-2">
            <div>
              <h2 className="text-2xl font-extrabold">Why it exists</h2>
              <p className="mt-3 leading-relaxed text-ink-muted">
                Generated and manipulated media are now easy to make and hard to spot. This tool gives a fast,
                explainable first opinion on whether an image, video or audio clip has been manipulated, and
                shows the measurements behind that opinion so it can be checked rather than trusted blindly.
              </p>
            </div>
            <div>
              <h2 className="text-2xl font-extrabold">{SITE.org}</h2>
              <p className="mt-3 leading-relaxed text-ink-muted">{SITE.address}</p>
            </div>
          </section>
        </Reveal>

        <Reveal>
          <section>
            <h2 className="text-2xl font-extrabold">What this tool can and cannot tell you</h2>
            <div className="mt-6 grid gap-6 md:grid-cols-2">
              <div className="card border-t-4 border-t-verdict-real p-6">
                <h3 className="font-extrabold text-verdict-real">It can</h3>
                <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">{CAN_CANNOT.can.map((c) => <li key={c}>{c}</li>)}</ul>
              </div>
              <div className="card border-t-4 border-t-verdict-fake p-6">
                <h3 className="font-extrabold text-verdict-fake">It cannot</h3>
                <ul className="mt-3 list-disc space-y-2 pl-5 text-sm">{CAN_CANNOT.cannot.map((c) => <li key={c}>{c}</li>)}</ul>
              </div>
            </div>
          </section>
        </Reveal>

        <Reveal>
          <section>
            <h2 className="text-2xl font-extrabold">Credits</h2>
            <div className="mt-6 grid gap-4 sm:grid-cols-2 lg:grid-cols-4">
              {CREDITS.map((c) => (
                <div key={c.role} className="card p-5">
                  <p className="text-xs font-extrabold uppercase tracking-wider text-brand-orange">{c.role}</p>
                  <p className="mt-2 text-lg font-extrabold">{c.name}</p>
                </div>
              ))}
            </div>
          </section>
        </Reveal>
      </div>
    </>
  );
}
