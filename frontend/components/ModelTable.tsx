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
    return <p className="text-ink-muted">No models installed yet.</p>;
  return (
    <div className="overflow-x-auto">
    <table className="w-full text-sm">
      <thead className="text-left text-ink-muted">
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
    </div>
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
    <tr className="border-b border-line">
      <td className="py-3 pr-3 font-semibold">{m.name}</td>
      <td>{m.media_type}</td>
      <td>
        {m.is_default ? (
          <span className="chip bg-verdict-real/10 text-verdict-real">default</span>
        ) : (
          <button
            onClick={() => onDefault(m)}
            className="btn-ghost focus-ring px-2.5 py-1 text-xs"
          >
            make default
          </button>
        )}
      </td>
      <td>
        <button onClick={() => onToggle(m)} className="btn-ghost focus-ring px-2.5 py-1 text-xs">
          {m.enabled ? "disable" : "enable"}
        </button>
      </td>
      <td className="space-x-2 whitespace-nowrap py-2">
        <button onClick={() => onRename(m)} className="btn-ghost focus-ring px-2.5 py-1 text-xs">
          rename
        </button>
        <button onClick={() => fileRef.current?.click()} className="btn-ghost focus-ring px-2.5 py-1 text-xs">
          edit zip
        </button>
        <button onClick={() => onDelete(m)} className="btn-ghost focus-ring px-2.5 py-1 text-xs text-verdict-fake">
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
