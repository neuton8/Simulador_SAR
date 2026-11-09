"use client";

import { PlotCard } from "@/components/plots/PlotCard";
import type { PointTargetAnalysisOut } from "@/lib/api/client";

const GAP_DB = 3; // |measured − expected| above which a row is amber
const HEADINGS = ["#", "Ideal (dB)", "Expected (dB)", "Measured (dB)", "Measured − expected (dB)"];
const PRIMITIVES = ["image_snr", "matched_filter_snr_loss", "noise_floor", "measured_image_snr"];

const dash = "—";
const decibels = (value: number | null | undefined) => (value == null ? dash : value.toFixed(2));

/** Image SNR per target: the link budget's ideal, the expected after the processing losses, and the measured. */
export function ImageSnrCard({
  analysis,
  idealSnr,
}: {
  analysis: PointTargetAnalysisOut;
  idealSnr: (number | null)[];
}) {
  const lr = analysis.range_snr_loss;
  const la = analysis.azimuth_snr_loss;
  const losses = lr != null && la != null ? lr + la : null;
  const rows = analysis.targets.map((t) => {
    const ideal = idealSnr[t.index] ?? null;
    const expected = ideal != null && losses != null ? ideal + losses : null;
    const measured = t.measured_snr ?? null;
    const gap = measured != null && expected != null ? measured - expected : null;
    return { index: t.index, ideal, expected, measured, gap };
  });
  const anyAmber = rows.some((row) => row.gap != null && Math.abs(row.gap) > GAP_DB);

  return (
    <PlotCard
      title="Image SNR"
      subtitle={
        lr != null && la != null
          ? `Expected = ideal + L_r + L_a, with L_r = ${lr.toFixed(2)} dB (range window) and L_a = ${la.toFixed(2)} dB (azimuth window and beam taper).`
          : "Expected needs a range and an azimuth compression block (matched filter or correlation) in the chain."
      }
      primitives={PRIMITIVES}
    >
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs tabular-nums">
          <thead className="text-[var(--color-muted)]">
            <tr>
              {HEADINGS.map((heading) => (
                <th key={heading} className="py-1 pr-4 font-medium">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.index} className="border-t border-white/10">
                <td className="py-1 pr-4">{row.index + 1}</td>
                <td className="pr-4">{decibels(row.ideal)}</td>
                <td className="pr-4">{decibels(row.expected)}</td>
                <td className="pr-4">{decibels(row.measured)}</td>
                <td className={`pr-4 ${row.gap != null && Math.abs(row.gap) > GAP_DB ? "text-amber-300" : ""}`}>
                  {decibels(row.gap)}
                </td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
      <p className="mt-2 text-xs text-[var(--color-muted)]">
        Measured: peak power over the median noise floor within ±64 samples of the peak, without the bands through the
        targets. Expected leaves out a target cut by the flight (aperture under 100 %) and the RCMC interpolation.
      </p>
      {anyAmber && (
        <p className="mt-1 text-xs text-[var(--color-muted)]">
          Amber: more than 3 dB from expected. The floor box then holds processor sidelobes or a nearby target above
          the noise, so the measured SNR is a lower bound.
        </p>
      )}
    </PlotCard>
  );
}
