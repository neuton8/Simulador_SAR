"use client";

import { PlotCard } from "@/components/plots/PlotCard";
import type { RawTargetOut } from "@/lib/api/client";
import type { TargetUi } from "@/lib/scenario/targets";

const dbw = (watts: number) => (10 * Math.log10(watts)).toFixed(1);

/** "—" where a geometry field is null (a curved track has no zero-Doppler time, beam-centre crossing or illumination interval). */
const seconds = (value: number | null) => (value === null ? "—" : value.toFixed(3));
const interval = (start: number | null, end: number | null) =>
  start === null || end === null ? "—" : `${(start / 1e3).toFixed(3)} to ${(end / 1e3).toFixed(3)}`;

/** Geometry of every simulated target (Raw data block); in the radar-equation radiometry also its σ, P_r and SNR. The z column reads the scenario targets by index (R-TGT-39). */
export function TargetsTable({ targets, scenarioTargets }: { targets: RawTargetOut[]; scenarioTargets: TargetUi[] }) {
  // The run's own result says which radiometry it used.
  const radar = targets.some((target) => target.snr_in !== null);
  const headings = [
    "#",
    "Δx (m)",
    "Δy (m)",
    "z (m)",
    radar ? "σ (dBsm)" : "A0",
    "Ground range (km)",
    "R₀ (km)",
    "η_ca (s)",
    "η_c (s)",
    "Main lobe x (km)",
    "Aperture (%)",
    "Elevation weight (dB)",
    ...(radar ? ["P_r (dBW)", "SNR_in (dB)", "Image SNR (dB)"] : []),
  ];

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
        ...(radar ? ["received_power", "pulse_snr", "image_snr"] : []),
      ]}
    >
      <div className="overflow-x-auto">
        <table className="w-full text-left text-xs tabular-nums">
          <thead className="text-[var(--color-muted)]">
            <tr>
              {headings.map((heading) => (
                <th key={heading} className="py-1 pr-4 font-medium">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {targets.map((target, index) => (
              <tr key={index} className="border-t border-white/10">
                <td className="py-1 pr-4">{index + 1}</td>
                <td className="pr-4">{target.along_track}</td>
                <td className="pr-4">{target.cross_track}</td>
                <td className="pr-4">{scenarioTargets[index]?.heightM ?? 0}</td>
                <td className="pr-4">{radar ? (10 * Math.log10(target.rcs)).toFixed(1) : target.amplitude}</td>
                <td className="pr-4">{(target.ground_range / 1e3).toFixed(3)}</td>
                <td className="pr-4">{(target.closest_range / 1e3).toFixed(3)}</td>
                <td className="pr-4">{seconds(target.zero_doppler_time)}</td>
                <td className="pr-4">{seconds(target.beam_center_time)}</td>
                <td className="pr-4">{interval(target.illumination_start, target.illumination_end)}</td>
                <td className="pr-4">{(target.aperture_fraction * 100).toFixed(1)}</td>
                <td className="pr-4">{(20 * Math.log10(target.elevation_weight)).toFixed(2)}</td>
                {radar && (
                  <>
                    <td className="pr-4">
                      {target.received_power === null ? "…" : dbw(target.received_power)}
                    </td>
                    <td className="pr-4">{target.snr_in?.toFixed(2)}</td>
                    <td className="pr-4">{target.image_snr?.toFixed(2)}</td>
                  </>
                )}
              </tr>
            ))}
          </tbody>
        </table>
      </div>
    </PlotCard>
  );
}
