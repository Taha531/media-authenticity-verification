import type { TextPanel } from "@/lib/panels";

export default function ExplanationTab({ panels }: { panels: TextPanel[] }) {
  return (
    <div className="space-y-8">
      {panels.map((p) => {
        const plain = p.register === "plain";
        const tech = p.register === "technical";
        return (
          <article key={p.title} className={`space-y-4 ${plain ? "max-w-3xl" : ""}`}>
            <div className="flex flex-wrap items-center gap-2">
              <h3 className="text-lg font-extrabold">{p.title}</h3>
              {p.register && (
                <span className={`chip ${plain ? "bg-brand-orange/10 text-brand-orange" : "bg-navy-900/10 text-navy-900 dark:bg-white/10 dark:text-white"}`}>
                  {plain ? "everyday words" : "exact numbers & methods"}
                </span>
              )}
            </div>
            {p.paragraphs.map((s, k) => {
              const h = p.headings?.[k];
              return (
                <div key={k} className={h ? "border-l-2 border-line pl-4" : ""}>
                  {h && <h4 className={`mb-1 text-sm font-bold ${plain ? "" : "uppercase tracking-wide text-ink-muted"}`}>{h}</h4>}
                  <p className={
                    tech ? "num text-[13px] leading-relaxed"
                      : k === 0 ? "text-base font-semibold leading-relaxed"
                      : plain ? "text-[15px] leading-relaxed" : "leading-relaxed text-ink-muted"}>
                    {s}
                  </p>
                </div>
              );
            })}
            {p.caption && <p className="text-xs text-ink-muted">{p.caption}</p>}
          </article>
        );
      })}
    </div>
  );
}
