import PageHeader from "@/components/site/PageHeader";
import Reveal from "@/components/site/Reveal";
import PersonCard from "@/components/about/PersonCard";
import { GUIDE, SITE, TEAM } from "@/lib/content";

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

        <section className="space-y-10">
          <Reveal>
            <h2 className="text-center text-2xl font-extrabold">Project guide</h2>
            <div className="mx-auto mt-6 max-w-xs">
              <PersonCard name={GUIDE.name} photo={GUIDE.photo} large />
            </div>
          </Reveal>
          <div>
            <Reveal><h2 className="text-center text-2xl font-extrabold">Team</h2></Reveal>
            <div className="mt-6 grid gap-6 sm:grid-cols-2 lg:grid-cols-4">
              {TEAM.map((m, i) => (
                <Reveal key={m.name} delay={i * 0.08} className="h-full">
                  <PersonCard name={m.name} photo={m.photo} />
                </Reveal>
              ))}
            </div>
          </div>
        </section>
      </div>
    </>
  );
}
