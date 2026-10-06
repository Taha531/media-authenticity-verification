"use client";
import { useRef } from "react";
import type { ModelInfo } from "@/lib/api";

type Actions = {
  onToggle: (m: ModelInfo) => void;
  onDefault: (m: ModelInfo) => void;
  onDelete: (m: ModelInfo) => void;
  onRename: (m: ModelInfo) => void;
  onEdit: (m: ModelInfo, file: File) => void;
};

export default function ModelTable({
  models,
  ...a
}: { models: ModelInfo[] } & Actions) {
  if (!models.length)
    return <p className="text-slate-500">No models installed yet.</p>;
  return (
    <table className="w-full text-sm">
      <thead className="text-left text-slate-500">
        <tr>
          <th className="py-2">Name</th>
          <th>Type</th>
          <th>Default</th>
          <th>Enabled</th>
          <th>Actions</th>
        </tr>
      </thead>
      <tbody>
        {models.map((m) => (
          <Row key={m.id} m={m} {...a} />
        ))}
      </tbody>
    </table>
  );
}

function Row({
  m,
  onToggle,
  onDefault,
  onDelete,
  onRename,
  onEdit,
}: { m: ModelInfo } & Actions) {
  const fileRef = useRef<HTMLInputElement>(null);
  return (
    <tr className="border-t border-slate-100">
      <td className="py-2 font-medium">{m.name}</td>
      <td>{m.media_type}</td>
      <td>
        {m.is_default ? (
          <span className="text-emerald-600">default</span>
        ) : (
          <button
            onClick={() => onDefault(m)}
            className="text-slate-500 underline"
          >
            make default
          </button>
        )}
      </td>
      <td>
        <button onClick={() => onToggle(m)} className="underline">
          {m.enabled ? "disable" : "enable"}
        </button>
      </td>
      <td className="space-x-3">
        <button onClick={() => onRename(m)} className="underline">
          rename
        </button>
        <button onClick={() => fileRef.current?.click()} className="underline">
          edit zip
        </button>
        <button onClick={() => onDelete(m)} className="text-red-600 underline">
          delete
        </button>
        <input
          ref={fileRef}
          type="file"
          accept=".zip"
          hidden
          onChange={(e) => {
            const f = e.target.files?.[0];
            e.target.value = ""; // so re-picking the same zip fires again
            if (f) onEdit(m, f);
          }}
        />
      </td>
    </tr>
  );
}
