"use client";
import { useRef, useState } from "react";

export default function UploadZone({ onPick }: { onPick: (f: File) => void }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [name, setName] = useState<string>("");

  function handle(f?: File | null) {
    if (!f) return;
    setName(f.name);
    onPick(f);
  }

  return (
    <>
      <button
        type="button"
        onDragOver={(e) => e.preventDefault()}
        onDrop={(e) => {
          e.preventDefault();
          handle(e.dataTransfer.files?.[0]);
        }}
        onClick={() => inputRef.current?.click()}
        className="w-full cursor-pointer rounded-xl border-2 border-dashed border-slate-300
                 bg-white px-6 py-12 text-center transition hover:border-slate-400
                 focus:outline-none focus-visible:ring-2 focus-visible:ring-slate-400"
      >
        <p className="text-slate-600">
          {name ? `Selected: ${name}` : "Drag a file here, or click to choose"}
        </p>
        <p className="mt-1 text-xs text-slate-400">Image, video, or audio</p>
      </button>
      <input
        ref={inputRef}
        type="file"
        hidden
        accept="image/*,video/*,audio/*"
        onChange={(e) => handle(e.target.files?.[0])}
      />
    </>
  );
}
