import type { AnalyzeSuccess } from "@/lib/api";

function show(v: unknown): string {
  if (typeof v === "number") return Number.isInteger(v) ? String(v) : v.toFixed(4);
  if (typeof v === "string") return v;
  return JSON.stringify(v);
}

export default function TechnicalTab({ result }: { result: AnalyzeSuccess }) {
  const { panels, ...rest } = result.details ?? {};
  const rows = Object.entries({ decision: result.decision, score: result.score, model: result.model,
                                media_type: result.media_type, ...rest });
  const raw = { ...result, details: { ...rest, panels: Array.isArray(panels) ? `${panels.length} panel(s) omitted` : undefined } };
  return (
    <div className="space-y-6">
      <div className="overflow-x-auto">
        <table className="w-full text-sm">
          <tbody>
            {rows.map(([k, v]) => (
              <tr key={k} className="border-b border-line">
                <th scope="row" className="py-2 pr-4 text-left font-semibold text-ink-muted">{k}</th>
                <td className="num py-2 break-all">{show(v)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <details className="rounded-xl border border-line p-4">
        <summary className="cursor-pointer font-semibold">Raw JSON response</summary>
        <pre className="num mt-3 max-h-96 overflow-auto text-xs">{JSON.stringify(raw, null, 2)}</pre>
      </details>
    </div>
  );
}
