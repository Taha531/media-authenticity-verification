"use client";
import { useEffect, useRef, useState } from "react";
import PageHeader from "@/components/site/PageHeader";
import UploadZone from "@/components/UploadZone";
import FilePreview from "@/components/analyze/FilePreview";
import StepTracker from "@/components/analyze/StepTracker";
import ResultHeader from "@/components/analyze/ResultHeader";
import ErrorCard from "@/components/analyze/ErrorCard";
import { analyze, analyzeAll, explainAI, isAll, isError, type AIState, type AnalyzeResult } from "@/lib/api";
import AIExplanation from "@/components/analyze/AIExplanation";
import { takePendingFile } from "@/lib/pendingUpload";
import ResultTabs from "@/components/result/ResultTabs";
import ModelComparison, { fusionAsResult } from "@/components/analyze/ModelComparison";

const ERROR_TITLE: Record<string, string> = {
  unsupported_type: "Unsupported file type",
  no_model: "No model installed for this media type",
  model_failed: "The model could not analyse this file",
  network: "Analysis server unreachable",
};

export default function AnalyzePage() {
  const [file, setFile] = useState<File | null>(null);
  const [busy, setBusy] = useState(false);
  const [result, setResult] = useState<AnalyzeResult | null>(null);
  const [elapsed, setElapsed] = useState(0);
  const [finishing, setFinishing] = useState(false);
  const [jobId, setJobId] = useState("");
  const [ai, setAi] = useState<AIState>({ status: "idle" });
  const [everyModel, setEveryModel] = useState(false);   // run all models + fusion
  const runId = useRef(0);            // ignores an AI reply that arrives after a newer run
  const started = useRef(false);

  async function run(f: File) {
    if (busy) return;                 // one analysis at a time
    setFile(f);
    setResult(null);
    setAi({ status: "idle" });
    const id = ++runId.current;
    const job = typeof crypto.randomUUID === "function"
      ? crypto.randomUUID() : `job-${Date.now()}-${Math.random().toString(36).slice(2)}`;
    setJobId(job);
    setBusy(true);
    const t0 = performance.now();
    let res: AnalyzeResult;
    try {
      res = await (everyModel ? analyzeAll : analyze)(f, job);
    } catch {
      res = { error: "network", message: "Could not reach the analysis server. Is the backend running on port 8000?" };
    }
    setElapsed(performance.now() - t0);
    setFinishing(true);                                   // let the progress bar reach 100%
    await new Promise((r) => setTimeout(r, 700));
    setFinishing(false);
    setBusy(false);
    setResult(res);
    // the AI summary explains one model's evidence: the default model's, in every-model mode
    const forAI = isError(res) ? null : isAll(res) ? res.primary : res;
    if (forAI) {
      setAi({ status: "loading" });
      explainAI(forAI)
        .then((r) => { if (runId.current === id) setAi({ status: "ok", ...r }); })
        .catch((e: Error) => { if (runId.current === id) setAi({ status: "error", message: e.message }); });
    }
  }

  useEffect(() => {
    if (started.current) return;      // StrictMode runs effects twice in dev
    started.current = true;
    const f = takePendingFile();
    // started from a microtask: a synchronous setState inside an effect fails
    // the react-hooks/set-state-in-effect lint rule
    if (f) queueMicrotask(() => void run(f));
    // eslint-disable-next-line react-hooks/exhaustive-deps -- run once on mount
  }, []);

  function reset() {
    runId.current++;
    setAi({ status: "idle" });
    setFile(null);
    setResult(null);
  }

  return (
    <>
      <PageHeader
        eyebrow="Analyze"
        title="Analyze media"
        subtitle="Upload an image, video or audio file. It is routed to the matching model, analysed locally, and deleted straight after."
      />
      <div className="container-page space-y-6 py-10">
        {!result && (
          <div className="grid gap-6 lg:grid-cols-2">
            <div className="space-y-6">
              <UploadZone onPick={run} disabled={busy} />
              <label className="flex cursor-pointer items-start gap-3 text-sm">
                <input type="checkbox" className="mt-1 h-4 w-4 accent-brand-orange" checked={everyModel}
                       disabled={busy} onChange={(e) => setEveryModel(e.target.checked)} />
                <span>
                  <span className="font-semibold">Run every model and fuse the verdicts</span>
                  <span className="block text-ink-muted">
                    Each installed model for this media type runs in turn, then a majority vote gives one
                    verdict. Slower: the time adds up across models.
                  </span>
                </span>
              </label>
              {busy && <StepTracker jobId={jobId} done={finishing} />}
            </div>
            {file && <FilePreview file={file} />}
          </div>
        )}
        {result && (isError(result) ? (
          <ErrorCard title={ERROR_TITLE[result.error] ?? "No verdict"} message={result.message} onReset={reset} />
        ) : isAll(result) ? (
          <>
            <ResultHeader result={fusionAsResult(result)} file={file} fileName={file?.name ?? "file"} elapsedMs={elapsed}
              aiText={ai.status === "ok" ? ai.text : undefined} onReset={reset} />
            <ModelComparison result={result} />
            {result.primary && (
              <>
                <h2 className="pt-4 text-xl font-extrabold">Evidence from the default model: {result.primary.model}</h2>
                <AIExplanation state={ai} />
                <ResultTabs result={result.primary} />
              </>
            )}
          </>
        ) : (
          <>
            <ResultHeader result={result} file={file} fileName={file?.name ?? "file"} elapsedMs={elapsed}
              aiText={ai.status === "ok" ? ai.text : undefined} onReset={reset} />
            <AIExplanation state={ai} />
            <ResultTabs result={result} />
          </>
        ))}
      </div>
    </>
  );
}
