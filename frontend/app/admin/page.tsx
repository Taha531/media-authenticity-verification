"use client";
import { useEffect, useState } from "react";
import ModelTable from "@/components/ModelTable";
import {
  listModels,
  uploadModel,
  replaceModel,
  renameModel,
  patchModel,
  deleteModel,
  type ModelInfo,
} from "@/lib/api";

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
      <div className="container-page max-w-sm space-y-3 py-10">
        <h2 className="text-lg font-semibold">Admin</h2>
        <input
          type="password"
          value={pw}
          onChange={(e) => setPw(e.target.value)}
          placeholder="Admin password"
          className="w-full rounded border border-slate-300 px-3 py-2"
        />
        <button
          onClick={() => setAuthed(true)}
          className="w-full rounded bg-slate-800 px-4 py-2 text-white"
        >
          Enter
        </button>
      </div>
    );
  }

  return (
    <div className="container-page space-y-6 py-10">
      <h2 className="text-lg font-semibold">Model administration</h2>
      {msg && <p className="text-red-600">{msg}</p>}
      <ModelTable
        models={models}
        onToggle={(m) =>
          act(() => patchModel(m.id, { enabled: !m.enabled }, pw))
        }
        onDefault={(m) =>
          act(() => patchModel(m.id, { make_default: true }, pw))
        }
        onDelete={(m) => {
          // irreversible: removes the plugin directory and its row
          if (
            !confirm(
              `Delete "${m.name}"? This removes its files and cannot be undone.`,
            )
          )
            return;
          act(() => deleteModel(m.id, pw));
        }}
        onRename={(m) => {
          const n = prompt("New name", m.name);
          if (n) act(() => renameModel(m.id, n, pw));
        }}
        onEdit={(m, file) => act(() => replaceModel(m.id, file, pw))}
      />
      <div className="space-y-3 rounded-lg border border-slate-200 bg-white p-4">
        <h3 className="font-medium">Add a model (.zip)</h3>
        <input
          value={newName}
          onChange={(e) => setNewName(e.target.value)}
          placeholder="Model name (optional — else uses manifest name)"
          className="w-full rounded border border-slate-300 px-3 py-2"
        />
        <input
          type="file"
          accept=".zip"
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = ""; // so re-picking the same zip fires again
            if (f) {
              act(() => uploadModel(f, newName, pw));
              setNewName("");
            }
          }}
        />
        <p className="text-xs text-slate-500">
          Package format: see docs/MODEL_PACKAGING_GUIDE.md
        </p>
      </div>
    </div>
  );
}
