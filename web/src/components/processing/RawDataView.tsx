"use client";

import Link from "next/link";
import { useMemo, useState } from "react";
import { StepsButton } from "@/components/equation/StepsButton";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { PlotCard } from "@/components/plots/PlotCard";
import { RasterPlot } from "@/components/plots/RasterPlot";
import type { RawDataOut, RawDataView as View } from "@/lib/api/client";
import { toRawDataBody } from "@/lib/scenario/rawDataParams";
import { useScenario } from "@/lib/scenario/scenarioStore";
import { formatValue } from "@/lib/units";
import { useRawData } from "@/lib/useRawData";

const clamp = (value: number, low: number, high: number) => Math.min(high, Math.max(low, value));

const FOOTER =
  "The views show the magnitude, phase, real and imaginary parts. Matrices larger than 1024 samples per " +
  "axis are decimated (magnitude by block maximum, the others by subsampling); zoom in to see the range " +
  "chirp fringes and the azimuth phase pattern at full resolution.";

/** Axes of the rendered window: fast time in µs (horizontal) and slow time in s (vertical). */
function axes(raw: RawDataOut) {
  const t0 = (raw.first_sample + raw.view.range_start) / raw.sampling_rate;
  const t1 = t0 + raw.view.range_count / raw.sampling_rate;
  const e0 = (raw.first_pulse + raw.view.azimuth_start) / raw.prf;
  const e1 = e0 + raw.view.azimuth_count / raw.prf;
  return { fast: [t0 * 1e6, t1 * 1e6] as [number, number], slow: [e0, e1] as [number, number] };
}

/** Processing step 0: the raw (unprocessed) echo of the point targets placed in Scene. */
export function RawDataView() {
  const { signal, scene, targets } = useScenario();
  const baseKey = JSON.stringify(toRawDataBody(scene, signal, targets, null));
  const [zoom, setZoom] = useState<{ key: string; view: View } | null>(null);
  // A scenario change drops the zoom without an effect.
  const view = zoom?.key === baseKey ? zoom.view : null;
  const { raw, error, loading } = useRawData(toRawDataBody(scene, signal, targets, view));

  const plotAxes = useMemo(() => (raw ? axes(raw) : null), [raw]);

  const select = (x: [number, number], y: [number, number]) => {
    if (!raw) return;
    const fs = raw.sampling_rate;
    const rangeStart = clamp(Math.floor(x[0] * 1e-6 * fs) - raw.first_sample, 0, raw.num_samples - 1);
    const rangeEnd = Math.ceil(x[1] * 1e-6 * fs) - raw.first_sample;
    const azimuthStart = clamp(Math.floor(y[0] * raw.prf) - raw.first_pulse, 0, raw.num_pulses - 1);
    const azimuthEnd = Math.ceil(y[1] * raw.prf) - raw.first_pulse;
    setZoom({
      key: baseKey,
      view: {
        range_start: rangeStart,
        range_count: Math.max(8, rangeEnd - rangeStart),
        azimuth_start: azimuthStart,
        azimuth_count: Math.max(8, azimuthEnd - azimuthStart),
      },
    });
  };

  const images = raw
    ? ([
        ["Magnitude |s₀|", raw.magnitude_png, ["point_target_echo", "two_way_pattern", "beam_angles", "range_equation"]],
        ["Phase ∠s₀", raw.phase_png, ["point_target_echo"]],
        ["Real part", raw.real_png, ["point_target_echo", "chirp"]],
        ["Imaginary part", raw.imag_png, ["point_target_echo", "chirp"]],
      ] as const)
    : [];
  const decimated = raw !== undefined && (raw.azimuth_stride > 1 || raw.range_stride > 1);

  return (
    <div className="min-w-0 space-y-6">
      <GlassPanel radius={24} className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-sm font-semibold">Raw data s₀(τ, η)</h1>
            <p className="text-xs text-[var(--color-muted)]">
              Demodulated baseband echo of the point targets before any processing (handout eq. 5.41).
            </p>
          </div>
          <div className="flex items-center gap-4 text-xs">
            <Link href="/scene" className="text-sky-300 hover:underline">
              Edit targets in Scene
            </Link>
            <Link href="/signal" className="text-sky-300 hover:underline">
              Edit pulse in Signal
            </Link>
            <StepsButton stage="raw_data" title="How the raw data is generated" footer={FOOTER} />
          </div>
        </div>
        {raw && (
          <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 text-sm md:grid-cols-3 xl:grid-cols-6">
            {(
              [
                ["Matrix Na × Nr", `${raw.num_pulses} × ${raw.num_samples}`],
                ["PRF", `${formatValue(raw.prf, 1)} Hz`],
                ["Sampling rate fs", `${formatValue(raw.sampling_rate, 1e6)} MHz`],
                ["Targets", String(raw.targets.length)],
                ["Beam pattern", scene.beamPattern === "sinc2" ? "sinc²" : scene.beamPattern],
                ["View (rows × cols)", `${raw.view.azimuth_count} × ${raw.view.range_count}`],
              ] as const
            ).map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-[var(--color-muted)]">{label}</dt>
                <dd className="font-medium tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
        )}
        {raw && decimated && (
          <p className="mt-3 text-xs text-amber-300">
            Decimated ×{raw.azimuth_stride} (azimuth) × {raw.range_stride} (range): zoom in to see the phase pattern.
          </p>
        )}
        {view && (
          <button
            type="button"
            onClick={() => setZoom(null)}
            className="mt-3 rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white"
          >
            Reset zoom
          </button>
        )}
      </GlassPanel>

      {(error || loading) && (
        <GlassPanel radius={16} className="px-4 py-3 text-sm">
          {error ? (
            <span className="text-amber-300">
              {error} <span className="text-[var(--color-muted)]">Showing the last valid result.</span>
            </span>
          ) : (
            <span className="text-[var(--color-muted)]">Updating…</span>
          )}
        </GlassPanel>
      )}

      {raw && plotAxes ? (
        <>
          <div className="grid gap-6 xl:grid-cols-2">
            {images.map(([title, src, primitives]) => (
              <PlotCard key={title} title={title} primitives={[...primitives]}>
                <RasterPlot
                  src={src}
                  xDomain={plotAxes.fast}
                  yDomain={plotAxes.slow}
                  xLabel="Fast time τ (µs)"
                  yLabel="Slow time η (s)"
                  onSelect={select}
                />
              </PlotCard>
            ))}
          </div>
          <PlotCard
            title="Targets"
            primitives={[
              "target_position",
              "target_closest_range",
              "zero_doppler_time",
              "beam_center_crossing_time",
              "main_lobe_interval",
            ]}
          >
            <div className="overflow-x-auto">
              <table className="w-full text-left text-xs tabular-nums">
                <thead className="text-[var(--color-muted)]">
                  <tr>
                    {["#", "Δx (m)", "Δy (m)", "A0", "Ground range (km)", "R₀ (km)", "η_ca (s)", "η_c (s)", "Elevation weight (dB)"].map(
                      (heading) => (
                        <th key={heading} className="py-1 pr-4 font-medium">
                          {heading}
                        </th>
                      ),
                    )}
                  </tr>
                </thead>
                <tbody>
                  {raw.targets.map((target, index) => (
                    <tr key={index} className="border-t border-white/10">
                      <td className="py-1 pr-4">{index + 1}</td>
                      <td className="pr-4">{target.along_track}</td>
                      <td className="pr-4">{target.cross_track}</td>
                      <td className="pr-4">{target.amplitude}</td>
                      <td className="pr-4">{(target.ground_range / 1e3).toFixed(3)}</td>
                      <td className="pr-4">{(target.closest_range / 1e3).toFixed(3)}</td>
                      <td className="pr-4">{target.zero_doppler_time.toFixed(3)}</td>
                      <td className="pr-4">{target.beam_center_time.toFixed(3)}</td>
                      <td className="pr-4">{(20 * Math.log10(target.elevation_weight)).toFixed(2)}</td>
                    </tr>
                  ))}
                </tbody>
              </table>
            </div>
          </PlotCard>
        </>
      ) : (
        !error && <p className="text-sm text-[var(--color-muted)]">Computing…</p>
      )}
    </div>
  );
}
