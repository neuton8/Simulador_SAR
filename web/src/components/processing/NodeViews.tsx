"use client";

import { PlotCard } from "@/components/plots/PlotCard";
import { RasterPlot } from "@/components/plots/RasterPlot";
import type { NodeView } from "@/lib/api/client";
import { axisDisplay } from "./axes";

/** Static dB-magnitude and phase images of a node's matrix (no zoom). */
export function NodeViews({ view, primitives }: { view: NodeView; primitives: string[] }) {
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
        <RasterPlot
          src={view.phase_png}
          xDomain={x.domain}
          yDomain={y.domain}
          xLabel={x.label}
          yLabel={y.label}
        />
      </PlotCard>
    </div>
  );
}
