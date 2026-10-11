import type { TextPanel } from "@/lib/panels";

export default function ExplanationTab({ panels }: { panels: TextPanel[] }) {
  return (
    <div className="space-y-8">
      {panels.map((p) => (
        <article key={p.title} className="space-y-3">
          <h3 className="text-lg font-extrabold">{p.title}</h3>
          {p.paragraphs.map((s, k) => (
            <p key={k} className={k === 0 ? "text-base font-semibold leading-relaxed" : "leading-relaxed text-ink-muted"}>{s}</p>
          ))}
          {p.caption && <p className="text-xs text-ink-muted">{p.caption}</p>}
        </article>
      ))}
    </div>
  );
}
