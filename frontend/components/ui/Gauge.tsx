"use client";
import { motion } from "motion/react";

const R = 70;
const C = 2 * Math.PI * R;

export default function Gauge({
  value, label, marks = [], color,
}: { value: number; label: string; marks?: number[]; color: string }) {
  const v = Math.min(Math.max(value, 0), 1);
  return (
    <div className="relative grid h-44 w-44 place-items-center">
      <svg viewBox="0 0 180 180" className="absolute inset-0 -rotate-90" aria-hidden="true">
        <circle cx="90" cy="90" r={R} fill="none" stroke="var(--line)" strokeWidth="14" />
        <motion.circle
          cx="90" cy="90" r={R} fill="none" stroke={color} strokeWidth="14" strokeLinecap="round"
          strokeDasharray={C}
          initial={{ strokeDashoffset: C }}
          animate={{ strokeDashoffset: C * (1 - v) }}
          transition={{ duration: 1.2, ease: [0.22, 1, 0.36, 1] }}
        />
        {marks.map((m) => {
          const a = 2 * Math.PI * m;
          return (
            <line
              key={m}
              x1={90 + (R - 11) * Math.cos(a)} y1={90 + (R - 11) * Math.sin(a)}
              x2={90 + (R + 11) * Math.cos(a)} y2={90 + (R + 11) * Math.sin(a)}
              stroke="var(--ink)" strokeWidth="2"
            />
          );
        })}
      </svg>
      <div className="text-center" role="img" aria-label={`${label} ${Math.round(v * 100)} percent`}>
        <div className="num text-4xl font-bold">{Math.round(v * 100)}%</div>
        <div className="text-xs font-semibold text-ink-muted">{label}</div>
      </div>
    </div>
  );
}
