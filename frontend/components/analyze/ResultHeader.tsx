"use client";
import { motion } from "motion/react";
import type { AnalyzeSuccess } from "@/lib/api";
import { downloadReportPdf } from "@/lib/pdf";
import { gaugeValue, thresholdMarks, VERDICT_STYLE } from "@/lib/result";
import Gauge from "@/components/ui/Gauge";

export default function ResultHeader({
  result, file, fileName, elapsedMs, aiText, onReset,
}: { result: AnalyzeSuccess; file: File | null; fileName: string; elapsedMs: number; aiText?: string; onReset: () => void }) {
  const style = VERDICT_STYLE[result.decision];
  const g = gaugeValue(result);
  const frames = result.details?.frames;
  return (
    <motion.section
      initial={{ opacity: 0, y: 16 }}
      animate={{ opacity: 1, y: 0 }}
      className="card grid gap-6 p-6 md:grid-cols-[auto_1fr] md:items-center"
    >
      <div className="mx-auto">
        <Gauge value={g.value} label={g.label} marks={thresholdMarks(result)} color={style.ring} />
      </div>
      <div className="space-y-3">
        <div className="flex flex-wrap items-center gap-3">
          <motion.span
            initial={{ scale: 0.8, opacity: 0 }}
            animate={{ scale: 1, opacity: 1 }}
            transition={{ delay: 0.3, type: "spring", stiffness: 300 }}
            className={`chip ${style.bg} px-4 py-1.5 text-base text-white`}
          >
            {result.decision}
          </motion.span>
          <span className={`font-bold ${style.text}`}>{style.label}</span>
        </div>
        <p className="leading-relaxed">{result.explanation}</p>
        <dl className="flex flex-wrap gap-x-6 gap-y-1 text-sm text-ink-muted">
          <div><dt className="inline">Model: </dt><dd className="inline font-semibold text-ink">{result.model}</dd></div>
          <div><dt className="inline">Media: </dt><dd className="inline font-semibold text-ink">{result.media_type}</dd></div>
          {typeof frames === "number" && (
            <div><dt className="inline">Frames analysed: </dt><dd className="num inline text-ink">{frames}</dd></div>
          )}
          <div><dt className="inline">Time taken: </dt><dd className="num inline text-ink">{(elapsedMs / 1000).toFixed(1)} s</dd></div>
        </dl>
        <div className="flex flex-wrap gap-3 pt-1">
          <button type="button" className="btn-primary focus-ring" onClick={() => void downloadReportPdf(result, fileName, elapsedMs, file, aiText)}>
            Download PDF report
          </button>
          <button type="button" className="btn-ghost focus-ring" onClick={onReset}>Analyze another</button>
        </div>
      </div>
    </motion.section>
  );
}
