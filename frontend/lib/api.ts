export const API_BASE =
  process.env.NEXT_PUBLIC_API_BASE ?? ""; // "" = same origin, proxied by next.config.ts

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
export type ModelRun = {
  id: string;
  name: string;
  is_default: boolean;
  seconds: number;
  decision?: AnalyzeSuccess["decision"];
  score?: number;
  p_fake?: number | null;
  explanation?: string;
  error?: string;
};
export type Fusion = {
  decision: AnalyzeSuccess["decision"];
  score: number;              // share of answering models that back the decision
  p_fake: number | null;      // median across models; shown, never used to decide
  votes: Partial<Record<AnalyzeSuccess["decision"], number>>;
  answered: number;
  total: number;
  explanation: string;
};
/** /api/analyze-all: every enabled model for the media type, then a majority vote. */
export type AnalyzeAll = {
  mode: "all";
  media_type: string;
  models: ModelRun[];
  fusion: Fusion;
  primary: AnalyzeSuccess | null;   // the default model's full result, for the evidence tabs
};
export type AnalyzeResult = AnalyzeSuccess | AnalyzeAll | AnalyzeError;

export function isError(r: AnalyzeResult): r is AnalyzeError {
  return (r as AnalyzeError).error !== undefined;
}

export function isAll(r: AnalyzeResult): r is AnalyzeAll {
  return (r as AnalyzeAll).mode === "all";
}

async function postFile(path: string, file: File, jobId?: string): Promise<AnalyzeResult> {
  const fd = new FormData();
  fd.append("file", file);
  if (jobId) fd.append("job_id", jobId);
  const res = await fetch(`${API_BASE}${path}`, {
    method: "POST",
    body: fd,
  });
  return res.json();
}

export const analyze = (file: File, jobId?: string) => postFile("/api/analyze", file, jobId);
export const analyzeAll = (file: File, jobId?: string) => postFile("/api/analyze-all", file, jobId);

export type ModelInfo = {
  id: string;
  name: string;
  media_type: string;
  accepts: string[];
  enabled: boolean;
  is_default: boolean;
};

/** Turn a failed admin response into a message worth showing. Never returns normally. */
async function adminFail(r: Response, fallback: string): Promise<never> {
  if (r.status === 401) throw new Error("Wrong admin password.");
  let detail = "";
  try {
    detail = (await r.json())?.detail ?? "";
  } catch {
    /* non-JSON body */
  }
  throw new Error(detail || `${fallback} (HTTP ${r.status})`);
}

export async function listModels(): Promise<ModelInfo[]> {
  const r = await fetch(`${API_BASE}/api/models`);
  if (!r.ok) throw new Error(`Could not load models (HTTP ${r.status})`);
  return r.json();
}
export async function uploadModel(file: File, name: string, pw: string) {
  const fd = new FormData();
  fd.append("file", file);
  if (name) fd.append("name", name);
  const r = await fetch(`${API_BASE}/api/models`, {
    method: "POST",
    body: fd,
    headers: { "X-Admin-Password": pw },
  });
  if (!r.ok) return adminFail(r, "upload failed");
  return r.json();
}
export async function replaceModel(id: string, file: File, pw: string) {
  const fd = new FormData();
  fd.append("file", file);
  const r = await fetch(`${API_BASE}/api/models/${id}`, {
    method: "PUT",
    body: fd,
    headers: { "X-Admin-Password": pw },
  });
  if (!r.ok) return adminFail(r, "replace failed");
  return r.json();
}
export async function renameModel(id: string, name: string, pw: string) {
  const r = await fetch(`${API_BASE}/api/models/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", "X-Admin-Password": pw },
    body: JSON.stringify({ name }),
  });
  if (!r.ok) await adminFail(r, "rename failed");
}
export async function patchModel(
  id: string,
  body: { enabled?: boolean; make_default?: boolean },
  pw: string,
) {
  const r = await fetch(`${API_BASE}/api/models/${id}`, {
    method: "PATCH",
    headers: { "Content-Type": "application/json", "X-Admin-Password": pw },
    body: JSON.stringify(body),
  });
  if (!r.ok) await adminFail(r, "update failed");
}
export async function deleteModel(id: string, pw: string) {
  const r = await fetch(`${API_BASE}/api/models/${id}`, {
    method: "DELETE",
    headers: { "X-Admin-Password": pw },
  });
  if (!r.ok) await adminFail(r, "delete failed");
}

export type ResearchRow = Record<string, string | number | null>;
export type Research = {
  comparison: ResearchRow[];
  ablations: ResearchRow[];
  calibration: ResearchRow[];
  leakage: ResearchRow[];
  integrity: ResearchRow[];
  figures: string[];
};

export async function getResearch(): Promise<Research> {
  const r = await fetch(`${API_BASE}/api/research`);
  if (!r.ok) throw new Error(`Could not load research data (HTTP ${r.status})`);
  return r.json();
}

export const figureUrl = (name: string) =>
  `${API_BASE}/api/research/figures/${encodeURIComponent(name)}`;

// Must match backend/app/app_settings.py DEFAULT_WATERMARK.
export const DEFAULT_WATERMARK = "PESU C-ISFCR · Media Authenticity Verification";

export async function getSettings(): Promise<{ watermark_text: string }> {
  const r = await fetch(`${API_BASE}/api/settings`);
  if (!r.ok) throw new Error(`Could not load settings (HTTP ${r.status})`);
  return r.json();
}

export async function putSettings(text: string, pw: string): Promise<{ watermark_text: string }> {
  const r = await fetch(`${API_BASE}/api/settings`, {
    method: "PUT",
    headers: { "Content-Type": "application/json", "X-Admin-Password": pw },
    body: JSON.stringify({ watermark_text: text }),
  });
  if (r.status === 422) {
    // FastAPI validation error: surface the first message
    const body = await r.json().catch(() => null);
    const msg = body?.detail?.[0]?.msg ?? "Invalid watermark text.";
    throw new Error(String(msg).replace(/^Value error, /, ""));
  }
  if (!r.ok) return adminFail(r, "save failed");
  return r.json();
}

export type AIState =
  | { status: "idle" }
  | { status: "loading" }
  | { status: "ok"; text: string; model: string }
  | { status: "error"; message: string };

/** Plain-language summary from the backend's LLM. Heavy panels (images, maps) are not sent. */
export async function explainAI(result: AnalyzeSuccess): Promise<{ text: string; model: string }> {
  const d = result.details ?? {};
  const panels = Array.isArray(d.panels)
    ? (d.panels as { type?: string }[]).filter((p) => p?.type === "measurements")
    : undefined;
  const r = await fetch(`${API_BASE}/api/explain`, {
    method: "POST",
    headers: { "Content-Type": "application/json" },
    body: JSON.stringify({ result: { ...result, details: { ...d, panels } } }),
  });
  const body = await r.json().catch(() => null);
  if (!r.ok) throw new Error(body?.message ?? `AI explanation failed (HTTP ${r.status})`);
  return body;
}

export type Progress = {
  fraction: number | null;
  done: boolean;
  elapsed: number;
  lines: { t: number; msg: string }[];
};

/** Live progress of a running analysis; null until the server has registered the job. */
export async function getProgress(jobId: string): Promise<Progress | null> {
  const r = await fetch(`${API_BASE}/api/progress/${encodeURIComponent(jobId)}`, { cache: "no-store" });
  return r.ok ? r.json() : null;
}
