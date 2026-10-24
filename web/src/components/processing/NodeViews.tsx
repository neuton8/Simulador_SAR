"use client";

import { PlotCard } from "@/components/plots/PlotCard";
import { RasterPlot } from "@/components/plots/RasterPlot";
import type { NodeView } from "@/lib/api/client";
import type { NodePhase } from "@/lib/useNodePhase";
import { axisDisplay } from "./axes";

/** Static dB-magnitude and phase images of a node's matrix (no zoom). */
export function NodeViews({ view, phase, primitives }: { view: NodeView; phase: NodePhase; primitives: string[] }) {
  const x = axisDisplay(view.range_axis, "range");
  const y = axisDisplay(view.azimuth_axis, "azimuth");
  const decimated = view.row_stride > 1 || view.col_stride > 1;
  return (
    <div className="grid gap-6 xl:grid-cols-2">
      <PlotCard
        title="Magnitude (dB)"
        subtitle={`0 to −${view.dynamic_range_db} dB from the peak; decimated by block maximum`}
        primitives={primitives}
      >
        <RasterPlot
          src={view.magnitude_png}
          xDomain={x.domain}
          yDomain={y.domain}
          xLabel={x.label}
          yLabel={y.label}
        />
      </PlotCard>
      <PlotCard
        title="Phase"
        subtitle={`−π to π${decimated ? `; subsampled ×${view.row_stride} × ${view.col_stride}` : ""}`}
        primitives={primitives}
      >
        {phase.png ? (
          <RasterPlot src={phase.png} xDomain={x.domain} yDomain={y.domain} xLabel={x.label} yLabel={y.label} />
        ) : (
          <div className="flex h-[320px] items-center justify-center rounded-xl bg-[var(--color-canvas)] text-sm text-[var(--color-muted)]">
            {phase.error ?? (phase.loading ? "Loading phase…" : "Phase shows once this block has run.")}
          </div>
        )}
      </PlotCard>
    </div>
  );
}
