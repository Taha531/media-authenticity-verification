export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE || "http://localhost:8000";

export type AnalyzeSuccess = {
  media_type: string;
  model: string;
  decision: "FAKE" | "REAL" | "UNCERTAIN";
  score: number;
  explanation: string;
  details?: Record<string, unknown>;
};
export type AnalyzeError = {
  error: string;
  message: string;
  media_type?: string;
};
export type AnalyzeResult = AnalyzeSuccess | AnalyzeError;

export function isError(r: AnalyzeResult): r is AnalyzeError {
  return (r as AnalyzeError).error !== undefined;
}

export async function analyze(file: File): Promise<AnalyzeResult> {
  const fd = new FormData();
  fd.append("file", file);
  const res = await fetch(`${API_BASE}/api/analyze`, {
    method: "POST",
    body: fd,
  });
  return res.json();
}
