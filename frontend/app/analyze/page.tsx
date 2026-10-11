"use client";
import { useEffect, useRef, useState } from "react";
import PageHeader from "@/components/site/PageHeader";
import UploadZone from "@/components/UploadZone";
import FilePreview from "@/components/analyze/FilePreview";
import StepTracker from "@/components/analyze/StepTracker";
import ResultHeader from "@/components/analyze/ResultHeader";
import ErrorCard from "@/components/analyze/ErrorCard";
import { analyze, explainAI, isError, type AIState, type AnalyzeResult } from "@/lib/api";
import AIExplanation from "@/components/analyze/AIExplanation";
import { takePendingFile } from "@/lib/pendingUpload";
import ResultTabs from "@/components/result/ResultTabs";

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
      res = await analyze(f, job);
    } catch {
      res = { error: "network", message: "Could not reach the analysis server. Is the backend running on port 8000?" };
    }
    setElapsed(performance.now() - t0);
    setFinishing(true);                                   // let the progress bar reach 100%
    await new Promise((r) => setTimeout(r, 700));
    setFinishing(false);
    setBusy(false);
    setResult(res);
    if (!isError(res)) {
      setAi({ status: "loading" });
      explainAI(res)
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
              {busy && <StepTracker jobId={jobId} done={finishing} />}
            </div>
            {file && <FilePreview file={file} />}
          </div>
        )}
        {result && (isError(result) ? (
          <ErrorCard title={ERROR_TITLE[result.error] ?? "No verdict"} message={result.message} onReset={reset} />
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
