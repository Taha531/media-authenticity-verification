"use client";
import { useEffect, useRef } from "react";

export default function FilePreview({ file }: { file: File }) {
  const videoRef = useRef<HTMLVideoElement>(null);
  const imgRef = useRef<HTMLImageElement>(null);
  const audioRef = useRef<HTMLAudioElement>(null);
  const canvasRef = useRef<HTMLCanvasElement>(null);
  const kind = file.type.split("/")[0];

  // Point the element at an object URL directly (no state: the lint rule
  // react-hooks/set-state-in-effect forbids a synchronous setState here).
  useEffect(() => {
    const el = videoRef.current ?? imgRef.current ?? audioRef.current;
    if (!el) return;
    const u = URL.createObjectURL(file);
    el.src = u;
    return () => URL.revokeObjectURL(u);
  }, [file, kind]);

  // Audio: draw the waveform (peak per pixel column) from the decoded samples.
  useEffect(() => {
    if (kind !== "audio") return;
    let cancelled = false;
    (async () => {
      try {
        const ctx = new AudioContext();
        const buf = await ctx.decodeAudioData(await file.arrayBuffer());
        void ctx.close();
        const canvas = canvasRef.current;
        if (cancelled || !canvas) return;
        const g = canvas.getContext("2d");
        if (!g) return;
        const data = buf.getChannelData(0);
        const { width: w, height: h } = canvas;
        const step = Math.max(1, Math.floor(data.length / w));
        g.clearRect(0, 0, w, h);
        g.fillStyle = "#2d80a6";
        for (let x = 0; x < w; x++) {
          let peak = 0;
          for (let i = x * step; i < Math.min((x + 1) * step, data.length); i++) {
            peak = Math.max(peak, Math.abs(data[i]));
          }
          const bar = Math.max(1, peak * h);
          g.fillRect(x, (h - bar) / 2, 1, bar);
        }
      } catch {
        /* undecodable in this browser: the <audio> player below still shows */
      }
    })();
    return () => { cancelled = true; };
  }, [file, kind]);

  return (
    <div className="card overflow-hidden">
      {kind === "video" && <video ref={videoRef} controls muted playsInline className="max-h-80 w-full bg-black object-contain" />}
      {kind === "image" && (
        // eslint-disable-next-line @next/next/no-img-element -- local object URL, not optimisable
        <img ref={imgRef} alt={`Preview of ${file.name}`} className="max-h-80 w-full bg-black/5 object-contain" />
      )}
      {kind === "audio" && (
        <div className="space-y-3 p-4">
          <canvas ref={canvasRef} width={800} height={120} className="h-24 w-full" aria-label="Audio waveform" />
          <audio ref={audioRef} controls className="w-full" />
        </div>
      )}
      <div className="flex items-center justify-between gap-3 border-t border-line px-4 py-2 text-sm">
        <span className="truncate font-semibold">{file.name}</span>
        <span className="num shrink-0 text-ink-muted">{(file.size / 1024 / 1024).toFixed(2)} MB</span>
      </div>
    </div>
  );
}
