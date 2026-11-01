"use client";

import { useState } from "react";
import * as d3 from "d3";
import { PlotCard } from "@/components/plots/PlotCard";
import { RasterPlot, type ColorbarSpec } from "@/components/plots/RasterPlot";
import type { ImageOut, NodeView } from "@/lib/api/client";
import { useNodeImage, type NodeImage, type SampleWindow } from "@/lib/useNodeImage";
import { axisDisplay, sampleIndex } from "./axes";

const BUTTON =
  "rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white";

const IMAGE_CAPTION: Record<string, string> = {
  raw_data: "Range chirps and azimuth phase history",
  range_fft: "Range spectrum of every pulse",
  range_compression: "Range spectrum times the matched filter",
  squint_correction: "Range walk and Doppler centroid removed (range frequency)",
  range_ifft: "Back in fast time: compressed targets trace their range migration",
  azimuth_fft: "Range-Doppler domain: targets at the same range fall on one curve",
  rcmc: "Migration removed: curves straightened into vertical lines",
  azimuth_compression: "Azimuth matched filter applied in the range-Doppler domain",
  azimuth_ifft: "Back in slow time: the focused image",
};

const GRAY = d3.interpolateRgb("black", "white");
const PI_LABELS = new Map([
  [-Math.PI, "−π"],
  [-Math.PI / 2, "−π/2"],
  [0, "0"],
  [Math.PI / 2, "π/2"],
  [Math.PI, "π"],
]);

interface NodeViewsProps {
  view: NodeView;
  block: string;
  nodeId: string;
  runKey: string | undefined;
  enabled: boolean;
  /** Drag-to-zoom on; false for background results, which are static. */
  interactive: boolean;
  /** Platform speed V_r (m/s), for the azimuth position axis. */
  velocity: number;
  primitives: string[];
}

function stride(rowStride: number, colStride: number, verb: string): string {
  return rowStride > 1 || colStride > 1 ? `; ${verb} ×${rowStride} × ${colStride}` : "";
}

function Placeholder({ image, text }: { image: NodeImage; text: string }) {
  return (
    <div className="flex h-[320px] items-center justify-center rounded-xl bg-[var(--color-canvas)] text-sm text-[var(--color-muted)]">
      {image.error ?? (image.loading ? "Loading…" : text)}
    </div>
  );
}

/** dB magnitude, phase and (raw data only) real part of a node's matrix; drag a rectangle on any plot to zoom. */
export function NodeViews({
  view,
  block,
  nodeId,
  runKey,
  enabled,
  interactive,
  velocity,
  primitives,
}: NodeViewsProps) {
  const [window, setWindow] = useState<SampleWindow | null>(null);
  const mag = useNodeImage(runKey, nodeId, "magnitude", window, enabled && window !== null);
  const phase = useNodeImage(runKey, nodeId, "phase", window, enabled);
  const real = useNodeImage(runKey, nodeId, "real", window, enabled && block === "raw_data");

  const full: ImageOut = {
    png: view.magnitude_png,
    row_start: 0,
    row_stop: view.num_rows,
    col_start: 0,
    col_stop: view.num_cols,
    row_stride: view.row_stride,
    col_stride: view.col_stride,
    image_width: view.image_width,
    image_height: view.image_height,
    limit: view.peak_magnitude,
  };
  const magnitude = window && mag.image ? mag.image : full;

  const domains = (image: ImageOut) => ({
    x: axisDisplay(view.range_axis, "range", velocity, [image.col_start, image.col_stop]),
    y: axisDisplay(view.azimuth_axis, "azimuth", velocity, [image.row_start, image.row_stop]),
  });

  const select = (xr: [number, number], yr: [number, number]) => {
    const c0 = sampleIndex(view.range_axis, "range", velocity, xr[0]);
    const c1 = Math.min(view.num_cols, sampleIndex(view.range_axis, "range", velocity, xr[1]) + 1);
    const r0 = sampleIndex(view.azimuth_axis, "azimuth", velocity, yr[0]);
    const r1 = Math.min(view.num_rows, sampleIndex(view.azimuth_axis, "azimuth", velocity, yr[1]) + 1);
    if (c1 - c0 < 2 || r1 - r0 < 2) return;
    setWindow({ rows: [r0, r1], cols: [c0, c1] });
  };

  const magnitudeBar: ColorbarSpec = {
    domain: [-view.dynamic_range_db, 0],
    interpolate: d3.interpolateViridis,
    label: "dB",
    ticks: d3.range(-view.dynamic_range_db, 1, 5),
  };
  const phaseBar: ColorbarSpec = {
    domain: [-Math.PI, Math.PI],
    interpolate: GRAY,
    label: "rad",
    ticks: [...PI_LABELS.keys()],
    tickFormat: (value) => PI_LABELS.get(value) ?? String(value),
  };

  const m = domains(magnitude);
  const phaseImage = phase.image;
  const realImage = real.image;
  const showReal = block === "raw_data";
  return (
    <div className="space-y-4">
      {interactive && window && (
        <div className="flex flex-wrap items-center gap-3 text-xs text-[var(--color-muted)]">
          <button type="button" className={BUTTON} onClick={() => setWindow(null)}>
            Reset zoom
          </button>
          <span>
            Rows {window.rows[0]}–{window.rows[1]} of {view.num_rows}, columns {window.cols[0]}–{window.cols[1]} of{" "}
            {view.num_cols}
          </span>
        </div>
      )}
      <div className="grid gap-6 xl:grid-cols-2">
        <PlotCard
          title="Magnitude (dB)"
          subtitle={`${IMAGE_CAPTION[block] ?? "dB from the peak"}${stride(magnitude.row_stride, magnitude.col_stride, "decimated by block maximum")}${interactive ? "" : " · static (background run)"}`}
          primitives={primitives}
        >
          <RasterPlot
            src={magnitude.png}
            xDomain={m.x.domain}
            yDomain={m.y.domain}
            xLabel={m.x.label}
            yLabel={m.y.label}
            onSelect={interactive ? select : undefined}
            colorbar={magnitudeBar}
          />
        </PlotCard>
        <PlotCard
          title="Phase"
          subtitle={`−π to π${phaseImage ? stride(phaseImage.row_stride, phaseImage.col_stride, "subsampled") : ""}`}
          primitives={primitives}
        >
          {phaseImage ? (
            <RasterPlot
              src={phaseImage.png}
              xDomain={domains(phaseImage).x.domain}
              yDomain={domains(phaseImage).y.domain}
              xLabel={m.x.label}
              yLabel={m.y.label}
              onSelect={interactive ? select : undefined}
              colorbar={phaseBar}
            />
          ) : (
            <Placeholder image={phase} text="Phase shows once this block has run." />
          )}
        </PlotCard>
        {showReal && (
          <PlotCard
            title="Real part"
            subtitle={`Real part of the baseband echo${realImage ? stride(realImage.row_stride, realImage.col_stride, "subsampled") : ""}`}
            primitives={primitives}
          >
            {realImage ? (
              <RasterPlot
                src={realImage.png}
                xDomain={domains(realImage).x.domain}
                yDomain={domains(realImage).y.domain}
                xLabel={m.x.label}
                yLabel={m.y.label}
                onSelect={interactive ? select : undefined}
                colorbar={{
                  domain: [-realImage.limit, realImage.limit],
                  interpolate: GRAY,
                  label: "Amplitude",
                }}
              />
            ) : (
              <Placeholder image={real} text="The real part shows once this block has run." />
            )}
          </PlotCard>
        )}
      </div>
    </div>
  );
}
