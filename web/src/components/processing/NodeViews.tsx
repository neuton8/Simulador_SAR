"use client";

import { useState } from "react";
import { PlotCard } from "@/components/plots/PlotCard";
import { RasterPlot } from "@/components/plots/RasterPlot";
import type { NodeView } from "@/lib/api/client";
import { useNodeImage, type NodeImage, type SampleWindow } from "@/lib/useNodeImage";
import { sampleIndex } from "./axes";
import {
  fullMagnitude,
  magnitudeColorbar,
  PHASE_COLORBAR,
  realColorbar,
  saveViewImage,
  viewFigure,
  type FigureSource,
} from "./figures";

const BUTTON =
  "rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white";

const IMAGE_CAPTION: Record<string, string> = {
  raw_data: "Range chirps and azimuth phase history",
  real_data: "Stored echoes: range chirps and azimuth phase history",
  range_fft: "Range spectrum of every pulse",
  range_compression: "Range spectrum times the matched filter",
  range_correlation: "Every range line correlated with the windowed chirp replica",
  squint_correction: "Range walk and Doppler centroid removed (range frequency)",
  range_ifft: "Back in fast time: compressed targets trace their range migration",
  azimuth_fft: "Range-Doppler domain: targets at the same range fall on one curve",
  rcmc: "Migration removed: curves straightened into vertical lines",
  azimuth_compression: "Azimuth matched filter applied in the range-Doppler domain",
  azimuth_correlation: "Every range column correlated with its azimuth replica: the focused image",
  backprojection: "Every pixel summed over its exposure at the exact range: the focused image (no FFT)",
  azimuth_ifft: "Back in slow time: the focused image",
};

interface NodeViewsProps {
  view: NodeView;
  block: string;
  /** Catalog title of the block, for the saved figures. */
  blockTitle: string;
  nodeId: string;
  runKey: string | undefined;
  /** Request (JSON) that produced the full magnitude image (`view`). */
  requestKey: string | undefined;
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
  blockTitle,
  nodeId,
  runKey,
  requestKey,
  enabled,
  interactive,
  velocity,
  primitives,
}: NodeViewsProps) {
  const [window, setWindow] = useState<SampleWindow | null>(null);
  const showReal = block === "raw_data" || block === "real_data";
  const mag = useNodeImage(runKey, nodeId, "magnitude", window, enabled && window !== null);
  const phase = useNodeImage(runKey, nodeId, "phase", window, enabled);
  const real = useNodeImage(runKey, nodeId, "real", window, enabled && showReal);

  const full = fullMagnitude(view);
  const magnitude = window && mag.image ? mag.image : full;
  const source = (key: string | undefined): FigureSource => ({ nodeId, block, blockTitle, requestKey: key });

  const select = (xr: [number, number], yr: [number, number]) => {
    const c0 = sampleIndex(view.range_axis, "range", velocity, xr[0]);
    const c1 = Math.min(view.num_cols, sampleIndex(view.range_axis, "range", velocity, xr[1]) + 1);
    const r0 = sampleIndex(view.azimuth_axis, "azimuth", velocity, yr[0]);
    const r1 = Math.min(view.num_rows, sampleIndex(view.azimuth_axis, "azimuth", velocity, yr[1]) + 1);
    if (c1 - c0 < 2 || r1 - r0 < 2) return;
    setWindow({ rows: [r0, r1], cols: [c0, c1] });
  };

  const magnitudeBar = magnitudeColorbar(view.dynamic_range_db);

  const phaseImage = phase.image;
  const realImage = real.image;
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
          onSave={() =>
            saveViewImage({
              source: source(magnitude === full ? requestKey : mag.requestKey),
              view,
              image: magnitude,
              component: "magnitude",
              colorbar: magnitudeBar,
              velocity,
            })
          }
        >
          <RasterPlot
            {...viewFigure(view, magnitude, velocity, magnitudeBar)}
            onSelect={interactive ? select : undefined}
          />
        </PlotCard>
        <PlotCard
          title="Phase"
          subtitle={`−π to π${phaseImage ? stride(phaseImage.row_stride, phaseImage.col_stride, "subsampled") : ""}`}
          primitives={primitives}
          onSave={
            phaseImage
              ? () =>
                  saveViewImage({
                    source: source(phase.requestKey),
                    view,
                    image: phaseImage,
                    component: "phase",
                    colorbar: PHASE_COLORBAR,
                    velocity,
                  })
              : undefined
          }
        >
          {phaseImage ? (
            <RasterPlot
              {...viewFigure(view, phaseImage, velocity, PHASE_COLORBAR)}
              onSelect={interactive ? select : undefined}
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
            onSave={
              realImage
                ? () =>
                    saveViewImage({
                      source: source(real.requestKey),
                      view,
                      image: realImage,
                      component: "real",
                      colorbar: realColorbar(realImage.limit),
                      velocity,
                    })
                : undefined
            }
          >
            {realImage ? (
              <RasterPlot
                {...viewFigure(view, realImage, velocity, realColorbar(realImage.limit))}
                onSelect={interactive ? select : undefined}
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
