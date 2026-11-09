"use client";

import { useMemo } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { DerivedValues } from "@/components/params/DerivedValues";
import { ParameterPanel } from "@/components/params/ParameterPanel";
import { LinePlot, type Series } from "@/components/plots/LinePlot";
import { PlotCard } from "@/components/plots/PlotCard";
import { setSignalParams, useHydrated, useScenario, useScenarioRevision } from "@/lib/scenario/scenarioStore";
import { useDebouncedValue } from "@/lib/useDebouncedValue";
import { useSignalWorkspace } from "@/lib/useSignalWorkspace";
import { formatPhase, formatValue } from "@/lib/units";

const SKY = "#38bdf8";
const ROSE = "#f472b6";
const AMBER = "#fbbf24";
const GREEN = "#34d399";
const VIOLET = "#a78bfa";

/** One row of the matched filter versus QPE comparison table. */
interface QualityRow {
  label: string;
  ideal: string;
  idealNote?: string;
  qpe: string;
  qpeNote?: string;
}

const orDash = (v: number | null, show: (x: number) => string) => (v === null ? "—" : show(v));

export function SignalWorkspace() {
  const ui = useScenario().signal;
  const hydrated = useHydrated();
  const revision = useScenarioRevision();
  const debounced = useDebouncedValue(ui, 300);
  const { signal, pointTarget, phaseError, error, loading } = useSignalWorkspace(debounced);

  const plots = useMemo(() => {
    if (!signal) return null;
    const t = signal.time;
    const f = signal.frequency;
    const line = (label: string, color: string, x: number[], y: (number | null)[], dashed = false): Series => ({
      label,
      color,
      x,
      y,
      dashed,
    });
    return {
      chirp: [line("Re", SKY, t, signal.chirp_real), line("Im", ROSE, t, signal.chirp_imag)],
      phase: [line("φ(t)", VIOLET, t, signal.phase)],
      frequency: [line("f_i(t)", GREEN, t, signal.instantaneous_frequency)],
      window: [line("w(t)", AMBER, t, signal.window)],
      magnitude: [
        line("DFT", SKY, f, signal.spectrum_magnitude),
        line("POSP", AMBER, f, signal.posp_magnitude, true),
      ],
      spectrumPhase: [
        line("DFT", SKY, f, signal.spectrum_phase),
        line("POSP", AMBER, f, signal.posp_phase, true),
      ],
    };
  }, [signal]);

  const point = useMemo(() => {
    if (!pointTarget) return null;
    const halfMain = (pointTarget.main_lobe_factor * pointTarget.irw) / 2;
    return {
      compressed: [
        { label: "|s_out|", color: SKY, x: pointTarget.time, y: pointTarget.compressed_db } satisfies Series,
      ],
      chip: [{ label: "|chip|", color: GREEN, x: pointTarget.chip_time, y: pointTarget.chip_db } satisfies Series],
      vLines: [
        { x: pointTarget.peak_position - halfMain, label: "main lobe" },
        { x: pointTarget.peak_position + halfMain, label: "" },
      ],
    };
  }, [pointTarget]);

  const qpeView = useMemo(() => {
    if (!phaseError) return null;
    const x = phaseError.sweep_qpe.map(Math.abs);
    return {
      marker: [{ x: Math.abs(phaseError.qpe), label: "QPE" }],
      chip: [
        { label: "QPE = 0", color: GREEN, x: phaseError.ideal_chip_time, y: phaseError.ideal_chip_db } satisfies Series,
        { label: "with QPE", color: ROSE, x: phaseError.chip_time, y: phaseError.chip_db } satisfies Series,
      ],
      broadening: [
        { label: "ΔIRW", color: VIOLET, x, y: phaseError.sweep_irw_broadening_percent } satisfies Series,
      ],
      sidelobes: [
        { label: "PSLR", color: SKY, x, y: phaseError.sweep_pslr } satisfies Series,
        { label: "ISLR", color: AMBER, x, y: phaseError.sweep_islr } satisfies Series,
      ],
    };
  }, [phaseError]);

  const qualityRows = useMemo<QualityRow[] | null>(() => {
    if (!pointTarget || !phaseError) return null;
    return [
      {
        label: "IRW",
        ideal: `${formatValue(pointTarget.irw, 1e-9)} ns`,
        idealNote: `${formatValue(pointTarget.irw_samples, 1)} samples`,
        qpe: orDash(phaseError.irw, (v) => `${formatValue(v, 1e-9)} ns`),
      },
      {
        label: "PSLR",
        ideal: `${formatValue(pointTarget.pslr, 1)} dB`,
        qpe: orDash(phaseError.pslr, (v) => `${formatValue(v, 1)} dB`),
      },
      {
        label: "ISLR",
        ideal: `${formatValue(pointTarget.islr, 1)} dB`,
        qpe: orDash(phaseError.islr, (v) => `${formatValue(v, 1)} dB`),
      },
      {
        label: "IRW broadening",
        ideal: `γw ${formatValue(pointTarget.irw_broadening, 1)}`,
        idealNote: "vs rectangular",
        qpe: orDash(phaseError.irw_broadening_percent, (v) => `${formatValue(v, 1, 3)} %`),
        qpeNote: "vs QPE = 0",
      },
    ];
  }, [pointTarget, phaseError]);

  const windowPrimitive = `${ui.window}_window`;
  const filterPrimitive = `${ui.filterDesign}_matched_filter`;

  return (
    <div className="grid gap-6 px-6 pt-32 pb-10 lg:grid-cols-[320px_1fr]">
      <div className="self-start lg:sticky lg:top-24">
        {/* NumberField copies its value into state once; remount after hydration and after a preset so the values show. */}
        <ParameterPanel key={`${hydrated ? "stored" : "default"}-${revision}`} value={ui} onChange={setSignalParams} />
      </div>
      <div className="min-w-0 space-y-6">
        <DerivedValues signal={signal} pointTarget={pointTarget} />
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
        {!signal || !plots || !pointTarget || !point || !phaseError || !qpeView || !qualityRows ? (
          !error && <p className="text-sm text-[var(--color-muted)]">Computing…</p>
        ) : (
          <div className="grid gap-6 xl:grid-cols-2">
            <PlotCard title="Chirp s(t)" subtitle="Real and imaginary parts" primitives={["time_axis", "chirp"]}>
              <LinePlot series={plots.chirp} xLabel="Time (µs)" yLabel="Amplitude" xScale={1e6} />
            </PlotCard>
            <PlotCard title="Phase φ(t)" primitives={["chirp_phase"]}>
              <LinePlot series={plots.phase} xLabel="Time (µs)" yLabel="Phase (rad)" xScale={1e6} />
            </PlotCard>
            <PlotCard title="Instantaneous frequency" primitives={["instantaneous_frequency"]}>
              <LinePlot
                series={plots.frequency}
                xLabel="Time (µs)"
                yLabel="Frequency (MHz)"
                xScale={1e6}
                yScale={1e-6}
              />
            </PlotCard>
            <PlotCard
              title="Spectrum magnitude"
              subtitle="DFT versus principle of stationary phase"
              primitives={["frequency_axis", "fourier_transform", "posp_spectrum"]}
            >
              <LinePlot series={plots.magnitude} xLabel="Frequency (MHz)" yLabel="|G(f)|" xScale={1e-6} />
            </PlotCard>
            <PlotCard
              title="Spectrum phase"
              subtitle="Unwrapped inside the signal band"
              primitives={["fourier_transform", "posp_spectrum"]}
            >
              <LinePlot
                series={plots.spectrumPhase}
                xLabel="Frequency (MHz)"
                yLabel="arg G(f) (rad)"
                xScale={1e-6}
              />
            </PlotCard>
            <PlotCard
              title="Matched-filter window w(t)"
              subtitle="Applied on reception; the echo is unweighted"
              primitives={[windowPrimitive]}
            >
              <LinePlot series={plots.window} xLabel="Time (µs)" yLabel="Weight" xScale={1e6} />
            </PlotCard>
            <PlotCard
              title="Compressed pulse"
              subtitle={`${ui.filterDesign} matched filter, ${ui.window} window`}
              primitives={[filterPrimitive, "pulse_compression"]}
            >
              <LinePlot
                series={point.compressed}
                xLabel="Time (µs)"
                yLabel="|s_out| (dB)"
                xScale={1e6}
                yDomain={[-80, 3]}
              />
            </PlotCard>
            <PlotCard
              title="Point target (interpolated chip)"
              subtitle="Main lobe bounds used by the ISLR"
              primitives={[
                "interpolated_chip",
                "impulse_response_width",
                "peak_sidelobe_ratio",
                "integrated_sidelobe_ratio",
              ]}
            >
              <LinePlot
                series={point.chip}
                xLabel="Time (ns)"
                yLabel="|chip| (dB)"
                xScale={1e9}
                yDomain={[-60, 3]}
                hLines={[{ y: -3.01, label: "−3 dB" }]}
                vLines={point.vLines}
              />
            </PlotCard>
            <PlotCard
              title="Point target with phase error"
              subtitle={`QPE = ${formatPhase(phaseError.qpe)} at the band edge`}
              primitives={[
                "quadratic_phase_error",
                "quadratic_phase_error_filter",
                "pulse_compression",
                "interpolated_chip",
              ]}
            >
              <LinePlot
                series={qpeView.chip}
                xLabel="Time (ns)"
                yLabel="|chip| (dB, ideal peak = 0)"
                xScale={1e9}
                yDomain={[-60, 3]}
                hLines={[{ y: -3.01, label: "−3 dB" }]}
              />
            </PlotCard>
            <PlotCard
              title="IRW broadening vs |QPE|"
              subtitle={`${ui.window} window, relative to QPE = 0`}
              primitives={[
                "quadratic_phase_error_filter",
                "impulse_response_width",
                "relative_irw_broadening",
              ]}
            >
              <LinePlot
                series={qpeView.broadening}
                xLabel="|QPE| (π rad)"
                yLabel="Broadening (%)"
                xScale={1 / Math.PI}
                vLines={qpeView.marker}
              />
            </PlotCard>
            <PlotCard
              title="PSLR and ISLR vs |QPE|"
              subtitle="PSLR jumps when the first sidelobe merges into the main lobe"
              primitives={["peak_sidelobe_ratio", "integrated_sidelobe_ratio"]}
            >
              <LinePlot
                series={qpeView.sidelobes}
                xLabel="|QPE| (π rad)"
                yLabel="dB"
                xScale={1 / Math.PI}
                vLines={qpeView.marker}
              />
            </PlotCard>
            <PlotCard
              title="Image quality parameters"
              subtitle="Ideal matched filter versus one with the chirp-rate error ΔK"
              primitives={[
                "impulse_response_width",
                "samples_per_resolution",
                "irw_broadening",
                "relative_irw_broadening",
                "peak_sidelobe_ratio",
                "integrated_sidelobe_ratio",
                "resolution_3db",
                "quadratic_phase_error",
                "peak_position",
                "peak_magnitude",
                "peak_phase",
              ]}
            >
              <table className="w-full text-left text-sm tabular-nums">
                <thead className="text-xs text-[var(--color-muted)]">
                  <tr>
                    <th className="py-1 pr-4 font-medium">
                      <span className="sr-only">Parameter</span>
                    </th>
                    <th className="py-1 pr-4 font-medium">Matched filter</th>
                    <th className="py-1 font-medium">With QPE</th>
                  </tr>
                </thead>
                <tbody>
                  {qualityRows.map((row) => (
                    <tr key={row.label} className="border-t border-white/10 align-top">
                      <th scope="row" className="py-1.5 pr-4 text-xs font-normal text-[var(--color-muted)]">
                        {row.label}
                      </th>
                      <td className="py-1.5 pr-4 font-medium">
                        {row.ideal}
                        {row.idealNote && (
                          <span className="block text-xs font-normal text-[var(--color-muted)]">{row.idealNote}</span>
                        )}
                      </td>
                      <td className="py-1.5 font-medium">
                        {row.qpe}
                        {row.qpeNote && (
                          <span className="block text-xs font-normal text-[var(--color-muted)]">{row.qpeNote}</span>
                        )}
                      </td>
                    </tr>
                  ))}
                </tbody>
              </table>
              <dl className="mt-3 grid grid-cols-2 gap-x-6 gap-y-3 border-t border-white/10 pt-3 text-sm">
                {[
                  ["Resolution, rectangular", `${formatValue(pointTarget.resolution_3db_rect, 1e-9)} ns`],
                  ["Filter chirp-rate error ΔK", `${formatValue(phaseError.chirp_rate_error, 1e9)} kHz/µs`],
                  ["Peak position", `${(pointTarget.peak_position / 1e-9).toFixed(3)} ns`],
                  ["QPE (band edge)", formatPhase(phaseError.qpe)],
                  ["Peak magnitude", formatValue(pointTarget.peak_magnitude, 1, 5)],
                  ["Peak phase", formatPhase(pointTarget.peak_phase)],
                ].map(([label, value]) => (
                  <div key={label}>
                    <dt className="text-xs text-[var(--color-muted)]">{label}</dt>
                    <dd className="font-medium tabular-nums">{value}</dd>
                  </div>
                ))}
              </dl>
              {[phaseError.irw, phaseError.pslr, phaseError.islr].includes(null) && (
                <p className="mt-2 text-xs text-[var(--color-muted)]">
                  — : not measurable inside the chip; increase the chip size.
                </p>
              )}
            </PlotCard>
          </div>
        )}
      </div>
    </div>
  );
}
