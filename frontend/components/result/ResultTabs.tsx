"use client";
import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { AnalyzeSuccess } from "@/lib/api";
import OverviewTab from "./OverviewTab";
import TechnicalTab from "./TechnicalTab";
import { findPanel, getPanels, type TextPanel } from "@/lib/panels";
import HeatmapTab from "./HeatmapTab";
import FrequencyTab from "./FrequencyTab";
import MeasurementsTab from "./MeasurementsTab";
import ExplanationTab from "./ExplanationTab";

export type TabDef = {
  id: string;
  label: string;
  available: (r: AnalyzeSuccess) => boolean;
  render: (r: AnalyzeSuccess) => React.ReactNode;
};

// Order = display order. A tab shows only when its data exists.
export const TABS: TabDef[] = [
  { id: "overview", label: "Overview", available: () => true, render: (r) => <OverviewTab result={r} /> },
  {
    id: "heatmap", label: "Heatmap",
    available: (r) => !!findPanel(r.details, "frames"),
    render: (r) => <HeatmapTab panel={findPanel(r.details, "frames")!} />,
  },
  {
    id: "frequency", label: "Frequency evidence",
    available: (r) => !!findPanel(r.details, "heatmap"),
    render: (r) => <FrequencyTab panel={findPanel(r.details, "heatmap")!} />,
  },
  {
    id: "measurements", label: "Measurements",
    available: (r) => (findPanel(r.details, "measurements")?.items.length ?? 0) > 0,
    render: (r) => <MeasurementsTab panel={findPanel(r.details, "measurements")!} />,
  },
  {
    id: "explanation", label: "Explanation",
    available: (r) => !!findPanel(r.details, "text"),
    render: (r) => <ExplanationTab panels={getPanels(r.details).filter((p): p is TextPanel => p.type === "text")} />,
  },
  { id: "technical", label: "Technical", available: () => true, render: (r) => <TechnicalTab result={r} /> },
];

export default function ResultTabs({ result }: { result: AnalyzeSuccess }) {
  const tabs = TABS.filter((t) => t.available(result));
  const [active, setActive] = useState(tabs[0].id);
  const current = tabs.find((t) => t.id === active) ?? tabs[0];
  return (
    <section className="card overflow-hidden">
      <div role="tablist" aria-label="Result details" className="flex gap-1 overflow-x-auto border-b border-line px-2 pt-2">
        {tabs.map((t) => (
          <button
            key={t.id}
            role="tab"
            id={`tab-${t.id}`}
            aria-selected={t.id === current.id}
            aria-controls={`panel-${t.id}`}
            onClick={() => setActive(t.id)}
            className={`focus-ring relative shrink-0 rounded-t-lg px-4 py-3 text-sm font-bold transition-colors ${
              t.id === current.id ? "text-ink" : "text-ink-muted hover:text-ink"
            }`}
          >
            {t.label}
            {t.id === current.id && (
              <motion.span layoutId="result-tab" className="absolute inset-x-2 bottom-0 h-0.5 rounded-full bg-brand-orange" />
            )}
          </button>
        ))}
      </div>
      <AnimatePresence mode="wait">
        <motion.div
          key={current.id}
          id={`panel-${current.id}`}
          role="tabpanel"
          aria-labelledby={`tab-${current.id}`}
          initial={{ opacity: 0, y: 8 }}
          animate={{ opacity: 1, y: 0 }}
          exit={{ opacity: 0, y: -8 }}
          transition={{ duration: 0.2 }}
          className="p-6"
        >
          {current.render(result)}
        </motion.div>
      </AnimatePresence>
    </section>
  );
}
