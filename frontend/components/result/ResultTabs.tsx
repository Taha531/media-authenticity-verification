"use client";
import { useState } from "react";
import { AnimatePresence, motion } from "motion/react";
import type { AnalyzeSuccess } from "@/lib/api";
import OverviewTab from "./OverviewTab";
import TechnicalTab from "./TechnicalTab";
import PanelView from "./PanelView";
import { getPanels, groupByTab } from "@/lib/panels";

export type TabDef = {
  id: string;
  label: string;
  render: (r: AnalyzeSuccess) => React.ReactNode;
};

/** Overview, then one tab per panel group (the plugin names the group with
 *  `panel.tab`; older panels fall back to a tab per type), then Raw data.
 *  A tab exists only when it has data. The raw key/value view is "Raw data", so it
 *  is not confused with "Explanation (technical)". */
export function buildTabs(r: AnalyzeSuccess): TabDef[] {
  const groups = groupByTab(getPanels(r.details)).filter(
    (g) => !g.panels.every((p) => p.type === "measurements" && p.items.length === 0));
  return [
    { id: "overview", label: "Overview", render: (x) => <OverviewTab result={x} /> },
    ...groups.map((g) => ({
      id: `tab-${g.label.toLowerCase().replace(/[^a-z0-9]+/g, "-")}`,
      label: g.label,
      render: () => (
        <div className="space-y-12">
          {g.panels.map((p, k) => <PanelView key={`${p.type}-${k}`} panel={p} showTitle />)}
        </div>
      ),
    })),
    { id: "raw", label: "Raw data", render: (x) => <TechnicalTab result={x} /> },
  ];
}

export default function ResultTabs({ result }: { result: AnalyzeSuccess }) {
  const tabs = buildTabs(result);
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
