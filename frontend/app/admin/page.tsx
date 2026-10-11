"use client";
import { useEffect, useState } from "react";
import ModelTable from "@/components/ModelTable";
import PageHeader from "@/components/site/PageHeader";
import WatermarkCard from "@/components/admin/WatermarkCard";
import {
  listModels,
  uploadModel,
  replaceModel,
  renameModel,
  patchModel,
  deleteModel,
  type ModelInfo,
} from "@/lib/api";

const INPUT = "focus-ring w-full rounded-lg border border-line bg-surface px-3 py-2";

export default function Admin() {
  const [pw, setPw] = useState("");
  const [authed, setAuthed] = useState(false);
  const [models, setModels] = useState<ModelInfo[]>([]);
  const [msg, setMsg] = useState("");
  const [newName, setNewName] = useState("");

  async function refresh() {
    setModels(await listModels());
  }
  useEffect(() => {
    if (authed) listModels().then(setModels).catch((e: Error) => setMsg(e.message));
  }, [authed]);

  async function act(fn: () => Promise<unknown>) {
    try {
      await fn();
      await refresh();
      setMsg("");
    } catch (e) {
      setMsg((e as Error).message);
    }
  }

  if (!authed) {
    return (
      <>
        <PageHeader eyebrow="Admin" title="Administration" />
        <div className="container-page py-12">
          <form
            className="card mx-auto max-w-sm space-y-3 p-6"
            onSubmit={(e) => {
              e.preventDefault();
              setAuthed(true);
            }}
          >
            <label htmlFor="pw" className="text-sm font-semibold">Admin password</label>
            <input id="pw" type="password" value={pw} onChange={(e) => setPw(e.target.value)} className={INPUT} />
            <button type="submit" className="btn-secondary focus-ring w-full">Enter</button>
          </form>
        </div>
      </>
    );
  }

  return (
    <>
      <PageHeader eyebrow="Admin" title="Model administration" />
      <div className="container-page space-y-8 py-12">
        {msg && <p role="alert" className="text-verdict-fake">{msg}</p>}
        <section className="card p-4">
          <ModelTable
            models={models}
            onToggle={(m) => act(() => patchModel(m.id, { enabled: !m.enabled }, pw))}
            onDefault={(m) => act(() => patchModel(m.id, { make_default: true }, pw))}
            onDelete={(m) => {
              // irreversible: removes the plugin directory and its row
              if (!confirm(`Delete "${m.name}"? This removes its files and cannot be undone.`)) return;
              act(() => deleteModel(m.id, pw));
            }}
            onRename={(m) => {
              const n = prompt("New name", m.name);
              if (n) act(() => renameModel(m.id, n, pw));
            }}
            onEdit={(m, file) => act(() => replaceModel(m.id, file, pw))}
          />
        </section>
        <section className="card space-y-3 p-6">
          <h3 className="text-lg font-extrabold">Add a model (.zip)</h3>
          <input
            value={newName}
            onChange={(e) => setNewName(e.target.value)}
            placeholder="Model name (optional — else uses manifest name)"
            className={INPUT}
          />
          <input
            type="file"
            accept=".zip"
            className={INPUT}
            onChange={(e) => {
              const f = e.target.files?.[0];
              e.target.value = ""; // so re-picking the same zip fires again
              if (f) {
                act(() => uploadModel(f, newName, pw));
                setNewName("");
              }
            }}
          />
          <p className="text-xs text-ink-muted">Package format: see docs/MODEL_PACKAGING_GUIDE.md</p>
        </section>
        <WatermarkCard pw={pw} />
      </div>
    </>
  );
}
