"use client";
import { useState } from "react";
import type { TimelinePanel } from "@/lib/panels";

const W = 640;
const H = 220;
const M = { l: 44, r: 12, t: 12, b: 34 };

function niceTicks(lo: number, hi: number, n = 4): number[] {
  const span = hi - lo || 1;
  const step0 = span / n;
  const mag = 10 ** Math.floor(Math.log10(step0));
  const step = [1, 2, 2.5, 5, 10].map((m) => m * mag).find((s) => span / s <= n) ?? step0;
  const out: number[] = [];
  for (let v = Math.ceil(lo / step) * step; v <= hi + 1e-9; v += step) out.push(Number(v.toFixed(6)));
  return out;
}

/** Evidence over time. Signed series (frame influence) are bars from a zero line;
 *  unsigned ones (P(synthetic) per window) are a line with dots and shaded bands. */
export default function TimelineView({ panel, compact = false }: { panel: TimelinePanel; compact?: boolean }) {
  const pts = panel.points;
  const [hover, setHover] = useState<number | null>(null);
  const signed = !!panel.signed;
  const xs = pts.map((p) => p.x);
  const ys = pts.map((p) => p.y);
  const x0 = Math.min(...xs);
  const x1 = Math.max(...xs) === x0 ? x0 + 1 : Math.max(...xs);
  let [y0, y1] = panel.y_range ?? [Math.min(0, ...ys), Math.max(0, ...ys)];
  if (signed) {
    const a = Math.max(Math.abs(y0), Math.abs(y1), 1e-6) * 1.1;
    [y0, y1] = [-a, a];
  }
  const iw = W - M.l - M.r;
  const ih = H - M.t - M.b;
  const step = pts.length > 1 ? iw / pts.length : iw;
  const X = (x: number) => M.l + step / 2 + ((x - x0) / (x1 - x0)) * (iw - step);
  const Y = (y: number) => M.t + (1 - (y - y0) / (y1 - y0)) * ih;
  const bw = Math.max(3, Math.min(28, step * 0.62));
  const yt = signed ? [y0 * 0.9, 0, y1 * 0.9].map((v) => Number(v.toFixed(2))) : niceTicks(y0, y1);
  const xt = pts.length <= 10 ? xs : niceTicks(x0, x1, 6);
  const hi = new Set(panel.highlight ?? []);
  const h = hover !== null ? pts[hover] : null;

  return (
    <div className="space-y-2">
      <div className="relative">
        <svg viewBox={`0 0 ${W} ${H}`} className={`w-full ${compact ? "h-36" : "h-56"}`} role="img"
             aria-label={`${panel.title}: ${pts.length} points`} onMouseLeave={() => setHover(null)}>
          {(panel.bands ?? []).map((b, i) => (
            <g key={i}>
              <rect x={M.l} width={iw} y={Y(Math.min(b.to, y1))} height={Math.max(0, Y(Math.max(b.from, y0)) - Y(Math.min(b.to, y1)))}
                    className="fill-verdict-uncertain/10" />
              {b.label && !compact && <text x={W - M.r - 4} y={Y(Math.min(b.to, y1)) + 12} textAnchor="end"
                                            className="fill-ink-muted text-[11px]">{b.label}</text>}
            </g>
          ))}
          {yt.map((v) => (
            <g key={v}>
              <line x1={M.l} x2={W - M.r} y1={Y(v)} y2={Y(v)} className={v === 0 ? "stroke-ink-muted/60" : "stroke-line"} strokeWidth={1} />
              <text x={M.l - 6} y={Y(v) + 4} textAnchor="end" className="num fill-ink-muted text-[11px]">{v}</text>
            </g>
          ))}
          {xt.map((v) => (
            <text key={v} x={X(v)} y={H - M.b + 16} textAnchor="middle" className="num fill-ink-muted text-[11px]">
              {xt.every(Number.isInteger) ? v : v.toFixed(1)}
            </text>
          ))}
          {!compact && <text x={M.l + iw / 2} y={H - 4} textAnchor="middle" className="fill-ink-muted text-[11px]">{panel.x_label}</text>}

          {signed ? pts.map((p, i) => {
            const top = Y(Math.max(p.y, 0));
            const bot = Y(Math.min(p.y, 0));
            return (
              <rect key={i} x={X(p.x) - bw / 2} y={top} width={bw} height={Math.max(1, bot - top)} rx={2}
                    className={`${p.y >= 0 ? "fill-evid-fake" : "fill-evid-real"} ${hover === i ? "opacity-100" : "opacity-85"}`} />
            );
          }) : (
            <>
              <polyline fill="none" strokeWidth={2} className="stroke-brand-teal"
                        points={pts.map((p) => `${X(p.x)},${Y(p.y)}`).join(" ")} />
              {pts.map((p, i) => (
                <circle key={i} cx={X(p.x)} cy={Y(p.y)} r={hi.has(i) ? 6 : 4.5} strokeWidth={2}
                        className={`stroke-[var(--surface)] ${hi.has(i) ? "fill-brand-orange" : "fill-brand-teal"}`} />
              ))}
            </>
          )}
          {/* hit targets wider than the marks */}
          {pts.map((p, i) => (
            <rect key={`h${i}`} x={X(p.x) - step / 2} y={M.t} width={step} height={ih} fill="transparent"
                  onMouseEnter={() => setHover(i)} onClick={() => setHover(i)} />
          ))}
          {hover !== null && <line x1={X(pts[hover].x)} x2={X(pts[hover].x)} y1={M.t} y2={M.t + ih} className="stroke-ink-muted/40" strokeDasharray="3 3" />}
        </svg>
        {h && (
          <div className="pointer-events-none absolute top-1 rounded-lg border border-line bg-[var(--surface)] px-3 py-1.5 text-xs shadow-lg"
               style={{ left: `${(X(h.x) / W) * 100}%`, transform: `translateX(${X(h.x) > W * 0.7 ? "-105%" : "8px"})` }}>
            <div className="font-semibold">{h.label ?? h.x}</div>
            <div className="num">
              {panel.y_label}: {signed && h.y > 0 ? "+" : ""}{h.y.toFixed(signed ? 2 : 3)}
              {signed && <span className="font-sans text-ink-muted"> ({h.y >= 0 ? "towards FAKE" : "towards REAL"})</span>}
            </div>
          </div>
        )}
      </div>
      {!compact && (
        <div className="flex flex-wrap gap-x-5 gap-y-1 text-xs text-ink-muted">
          {signed ? (
            <>
              <span><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-sm bg-evid-fake align-middle" />pushed towards FAKE</span>
              <span><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-sm bg-evid-real align-middle" />pushed towards REAL</span>
            </>
          ) : (
            <>
              <span><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-full bg-brand-teal align-middle" />{panel.y_label}</span>
              {hi.size > 0 && <span><span className="mr-1.5 inline-block h-2.5 w-2.5 rounded-full bg-brand-orange align-middle" />window used for the verdict</span>}
            </>
          )}
          <span>Hover a bar or point for its value.</span>
        </div>
      )}
    </div>
  );
}
