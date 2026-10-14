"use client";
import type { Panel } from "@/lib/panels";
import HeatmapTab from "./HeatmapTab";
import FrequencyTab from "./FrequencyTab";
import MeasurementsTab from "./MeasurementsTab";
import ExplanationTab from "./ExplanationTab";
import BarsView from "./views/BarsView";
import TimelineView from "./views/TimelineView";
import RegionsView from "./views/RegionsView";

function Body({ panel }: { panel: Panel }) {
  switch (panel.type) {
    case "frames": return <HeatmapTab panel={panel} />;
    case "heatmap": return <FrequencyTab panel={panel} />;
    case "measurements": return <MeasurementsTab panel={panel} />;
    case "text": return <ExplanationTab panels={[panel]} />;
    case "bars": return <BarsView panel={panel} />;
    case "timeline": return <TimelineView panel={panel} />;
    case "regions": return <RegionsView panel={panel} />;
  }
}

/** One panel with its title. Panel types that print their own caption (the
 *  original four) keep doing so; the new ones get it here. */
export default function PanelView({ panel, showTitle }: { panel: Panel; showTitle: boolean }) {
  const ownCaption = panel.type === "bars" || panel.type === "timeline" || panel.type === "regions";
  return (
    <section className="space-y-4">
      {showTitle && panel.type !== "text" && <h3 className="text-lg font-extrabold">{panel.title}</h3>}
      <Body panel={panel} />
      {ownCaption && panel.caption && <p className="text-sm text-ink-muted">{panel.caption}</p>}
    </section>
  );
}
