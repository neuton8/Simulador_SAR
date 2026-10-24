"use client";

import Link from "next/link";
import { useMemo } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { LinePlot, type Series } from "@/components/plots/LinePlot";
import { PlotCard } from "@/components/plots/PlotCard";
import { useScenario } from "@/lib/scenario/scenarioStore";
import { useSignalDesign } from "@/lib/useSignalDesign";
import { formatValue } from "@/lib/units";

const SKY = "#38bdf8";
const ROSE = "#f472b6";

export function SceneWorkspace() {
  const { signal: ui } = useScenario();
  const { signal, error, loading } = useSignalDesign(ui);

  const chirp = useMemo<Series[] | null>(() => {
    if (!signal) return null;
    return [
      { label: "Re", color: SKY, x: signal.time, y: signal.chirp_real },
      { label: "Im", color: ROSE, x: signal.time, y: signal.chirp_imag },
    ];
  }, [signal]);

  const pending = "…";
  const items: [string, string][] = [
    ["Pulse duration T", `${ui.pulseDurationUs} µs`],
    ["Chirp rate K", `${ui.chirpRateMHzPerUs} MHz/µs`],
    ["Sampling rate fs", `${ui.samplingRateMHz} MHz`],
    ["Bandwidth B", signal ? `${formatValue(signal.bandwidth, 1e6)} MHz` : pending],
    ["Time-bandwidth product", signal ? formatValue(signal.time_bandwidth_product, 1, 5) : pending],
    ["Oversampling ratio", signal ? formatValue(signal.oversampling_ratio, 1) : pending],
    ["Pulse samples Np", signal ? String(signal.num_samples) : pending],
  ];

  return (
    <div className="space-y-6 px-6 pt-24 pb-10">
      <GlassPanel radius={24} className="p-5">
        <div className="flex items-start justify-between gap-3">
          <div>
            <h1 className="text-sm font-semibold">Transmitted pulse</h1>
            <p className="text-xs text-[var(--color-muted)]">
              From the Signal workspace, read-only here. The window and matched filter apply on
              reception (Processing).
            </p>
          </div>
          <Link href="/signal" className="shrink-0 text-xs text-sky-300 hover:underline">
            Edit in Signal
          </Link>
        </div>
        <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 text-sm md:grid-cols-4">
          {items.map(([label, value]) => (
            <div key={label}>
              <dt className="text-xs text-[var(--color-muted)]">{label}</dt>
              <dd className="font-medium tabular-nums">{value}</dd>
            </div>
          ))}
        </dl>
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
      {chirp && (
        <PlotCard title="Chirp s(t)" subtitle="Unweighted transmitted pulse" primitives={["time_axis", "chirp"]}>
          <LinePlot series={chirp} xLabel="Time (µs)" yLabel="Amplitude" xScale={1e6} />
        </PlotCard>
      )}
      <GlassPanel radius={24} className="p-5 text-sm text-[var(--color-muted)]">
        Geometry and point targets: not built yet.
      </GlassPanel>
    </div>
  );
}
