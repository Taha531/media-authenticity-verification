"use client";
import { useRef, useState } from "react";

export default function UploadZone({
  onPick, disabled = false, tone = "light",
}: { onPick: (f: File) => void; disabled?: boolean; tone?: "light" | "dark" }) {
  const inputRef = useRef<HTMLInputElement>(null);
  const [over, setOver] = useState(false);

  function handle(f?: File | null) {
    if (!f || disabled) return;
    onPick(f);
  }

  const dark = tone === "dark";
  return (
    <>
      <button
        type="button"
        disabled={disabled}
        onDragOver={(e) => { e.preventDefault(); if (!disabled) setOver(true); }}
        onDragLeave={() => setOver(false)}
        onDrop={(e) => { e.preventDefault(); setOver(false); handle(e.dataTransfer.files?.[0]); }}
        onClick={() => inputRef.current?.click()}
        className={`focus-ring group relative w-full overflow-hidden rounded-2xl border-2 border-dashed px-6 py-12 text-center transition
          disabled:cursor-not-allowed disabled:opacity-60
          ${dark ? "border-white/30 bg-white/5 text-white hover:border-brand-orange hover:bg-white/10"
                 : "border-line bg-surface text-ink hover:border-brand-orange"}
          ${over ? "scale-[1.01] border-brand-orange" : ""}`}
      >
        <span className="relative mx-auto mb-4 grid h-14 w-14 place-items-center">
          <span className="absolute inset-0 animate-pulse-ring rounded-full bg-brand-orange/40" aria-hidden="true" />
          <span className="relative grid h-14 w-14 place-items-center rounded-full bg-brand-orange text-white">
            <svg viewBox="0 0 24 24" className="h-6 w-6" fill="none" stroke="currentColor" strokeWidth="2" aria-hidden="true">
              <path d="M12 16V4M7 9l5-5 5 5M4 20h16" />
            </svg>
          </span>
        </span>
        <p className="font-bold">{disabled ? "Analysis in progress…" : "Drop a file here, or click to choose"}</p>
        <p className={`mt-1 text-sm ${dark ? "text-slate-300" : "text-ink-muted"}`}>
          Image (JPG, PNG, WebP) · Video (MP4, MOV, WebM) · Audio (WAV, MP3, FLAC)
        </p>
      </button>
      <input
        ref={inputRef}
        type="file"
        hidden
        accept="image/*,video/*,audio/*"
        onChange={(e) => {
          const f = e.target.files?.[0];
          e.target.value = ""; // re-picking the same file fires again
          handle(f);
        }}
      />
    </>
  );
}
