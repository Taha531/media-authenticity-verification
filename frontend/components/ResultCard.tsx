"use client";
import type { AnalyzeSuccess } from "@/lib/api";
import { downloadReportPdf } from "@/lib/pdf";

const COLOR: Record<string, string> = {
  FAKE: "border-red-500 bg-red-50 text-red-700",
  REAL: "border-emerald-600 bg-emerald-50 text-emerald-700",
  UNCERTAIN: "border-amber-500 bg-amber-50 text-amber-700",
};

export default function ResultCard({
  result,
  fileName,
}: {
  result: AnalyzeSuccess;
  fileName?: string;
}) {
  const pct = Math.round(result.score * 100);
  return (
    <div
      id="result-card"
      className="space-y-5 rounded-xl border border-slate-200 bg-white p-6"
    >
      <div
        className={`rounded-lg border-l-4 px-4 py-3 ${COLOR[result.decision]}`}
      >
        <div className="text-2xl font-bold">{result.decision}</div>
        <div className="text-sm opacity-80">
          {result.media_type} · {result.model}
        </div>
      </div>

      <div>
        <div className="mb-1 flex justify-between text-sm text-slate-600">
          <span>Certainty</span>
          <span>{pct}%</span>
        </div>
        <div className="h-2 w-full overflow-hidden rounded bg-slate-100">
          <div className="h-full bg-slate-700" style={{ width: `${pct}%` }} />
        </div>
      </div>

      <div>
        <h3 className="mb-1 text-sm font-semibold text-slate-700">
          Explanation
        </h3>
        <p className="text-sm leading-relaxed text-slate-600">
          {result.explanation}
        </p>
      </div>

      <button
        type="button"
        onClick={() => {
          void downloadReportPdf(result, fileName ?? "file");
        }}
        className="rounded-lg bg-slate-800 px-4 py-2 text-sm font-medium text-white hover:bg-slate-700"
      >
        Download PDF
      </button>
    </div>
  );
}
