"use client";
import { useEffect, useState } from "react";
import { getSettings, putSettings } from "@/lib/api";

const MAX = 80;

export default function WatermarkCard({ pw }: { pw: string }) {
  const [text, setText] = useState("");
  const [saved, setSaved] = useState<string | null>(null);
  const [status, setStatus] = useState<{ ok: boolean; msg: string } | null>(null);
  const [busy, setBusy] = useState(false);

  useEffect(() => {
    getSettings()
      .then((s) => { setText(s.watermark_text); setSaved(s.watermark_text); })
      .catch((e: Error) => setStatus({ ok: false, msg: e.message }));
  }, []);

  async function save() {
    setBusy(true);
    try {
      const s = await putSettings(text, pw);
      setText(s.watermark_text);
      setSaved(s.watermark_text);
      setStatus({ ok: true, msg: s.watermark_text ? "Watermark saved." : "Watermark turned off." });
    } catch (e) {
      setStatus({ ok: false, msg: (e as Error).message });
    } finally {
      setBusy(false);
    }
  }

  return (
    <section className="card space-y-4 p-6">
      <div>
        <h3 className="text-lg font-extrabold">Report settings</h3>
        <p className="text-sm text-ink-muted">
          Text printed diagonally on every page of downloaded PDF reports. Leave empty to turn it off.
        </p>
      </div>
      <div className="grid gap-6 md:grid-cols-[1fr_12rem]">
        <div className="space-y-2">
          <label htmlFor="wm" className="text-sm font-semibold">Watermark text</label>
          <input
            id="wm"
            value={text}
            maxLength={MAX}
            onChange={(e) => { setText(e.target.value); setStatus(null); }}
            className="focus-ring w-full rounded-lg border border-line bg-surface px-3 py-2"
          />
          <div className="flex items-center justify-between text-xs text-ink-muted">
            <span>Latin characters only (PDF font limit).</span>
            <span className="num">{text.length}/{MAX}</span>
          </div>
          <div className="flex items-center gap-3 pt-1">
            <button type="button" onClick={save} disabled={busy || saved === null || text === saved}
                    className="btn-primary focus-ring">
              {busy ? "Saving…" : "Save"}
            </button>
            {status && (
              <span role="status" className={`text-sm ${status.ok ? "text-verdict-real" : "text-verdict-fake"}`}>
                {status.msg}
              </span>
            )}
          </div>
        </div>
        {/* live preview of a report page */}
        <div aria-hidden="true" className="relative aspect-[1/1.414] overflow-hidden rounded-md border border-line bg-white shadow-sm">
          <div className="space-y-1.5 p-3">
            <div className="h-2 w-2/3 rounded bg-slate-300" />
            <div className="h-1.5 w-full rounded bg-slate-200" />
            <div className="h-1.5 w-5/6 rounded bg-slate-200" />
            <div className="h-1.5 w-4/6 rounded bg-slate-200" />
          </div>
          {text.trim() && (
            <span className="absolute left-1/2 top-1/2 w-[140%] -translate-x-1/2 -translate-y-1/2 -rotate-[35deg] text-center text-[0.7rem] font-bold text-slate-400/60">
              {text.trim()}
            </span>
          )}
        </div>
      </div>
    </section>
  );
}
