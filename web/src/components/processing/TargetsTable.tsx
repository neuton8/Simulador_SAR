"use client";

import { PlotCard } from "@/components/plots/PlotCard";
import type { RawTargetOut } from "@/lib/api/client";

/** Geometry of every simulated target (Raw data block). */
export function TargetsTable({ targets }: { targets: RawTargetOut[] }) {
  return (
    <PlotCard
      title="Targets"
      primitives={[
        "target_position",
        "target_closest_range",
        "zero_doppler_time",
        "beam_center_crossing_time",
        "main_lobe_interval",
        "flight_pulse_window",
        "platform_position",
      ]}
    >
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs tabular-nums">
          <thead className="text-[var(--color-muted)]">
            <tr>
              {["#", "Δx (m)", "Δy (m)", "A0", "Ground range (km)", "R₀ (km)", "η_ca (s)", "η_c (s)", "Main lobe x (km)", "Aperture (%)", "Elevation weight (dB)"].map(
                (heading) => (
                  <th key={heading} className="py-1 pr-4 font-medium">
                    {heading}
                  </th>
                ),
              )}
            </tr>
          </thead>
          <tbody>
            {targets.map((target, index) => (
              <tr key={index} className="border-t border-white/10">
                <td className="py-1 pr-4">{index + 1}</td>
                <td className="pr-4">{target.along_track}</td>
                <td className="pr-4">{target.cross_track}</td>
                <td className="pr-4">{target.amplitude}</td>
                <td className="pr-4">{(target.ground_range / 1e3).toFixed(3)}</td>
                <td className="pr-4">{(target.closest_range / 1e3).toFixed(3)}</td>
                <td className="pr-4">{target.zero_doppler_time.toFixed(3)}</td>
                <td className="pr-4">{target.beam_center_time.toFixed(3)}</td>
                <td className="pr-4">
                  {`${(target.illumination_start / 1e3).toFixed(3)} to ${(target.illumination_end / 1e3).toFixed(3)}`}
                </td>
                <td className="pr-4">{(target.aperture_fraction * 100).toFixed(1)}</td>
                <td className="pr-4">{(20 * Math.log10(target.elevation_weight)).toFixed(2)}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </PlotCard>
  );
}
