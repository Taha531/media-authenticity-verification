"use client";
import { useState } from "react";
import UploadZone from "@/components/UploadZone";
import ResultCard from "@/components/ResultCard";
import { analyze, isError, type AnalyzeResult } from "@/lib/api";

export default function Home() {
  const [busy, setBusy] = useState(false);
  const [fileName, setFileName] = useState<string>("");
  const [result, setResult] = useState<AnalyzeResult | null>(null);

  async function onPick(file: File) {
    setBusy(true);
    setResult(null);
    setFileName(file.name);
    try {
      setResult(await analyze(file));
    } catch {
      setResult({
        error: "network",
        message: "Could not reach the analysis server.",
      });
    } finally {
      setBusy(false);
    }
  }

  return (
    <div className="container-page space-y-6 py-10">
      <p className="text-center text-slate-600">
        Please upload your file here.
      </p>
      <UploadZone onPick={onPick} />
      {busy && <p className="text-center text-slate-500">Running analysis…</p>}
      {result &&
        !busy &&
        (isError(result) ? (
          <div className="rounded-lg border border-amber-300 bg-amber-50 px-4 py-3 text-amber-800">
            {result.message}
          </div>
        ) : (
          <ResultCard result={result} fileName={fileName} />
        ))}
    </div>
  );
}
