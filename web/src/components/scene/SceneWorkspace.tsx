"use client";

import dynamic from "next/dynamic";
import Link from "next/link";
import { useMemo } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { LinePlot, type Series } from "@/components/plots/LinePlot";
import { PlotCard } from "@/components/plots/PlotCard";
import {
  setFlight,
  setLinkBudget,
  setSceneParams,
  setTargets,
  useHydrated,
  useScenario,
  useScenarioRevision,
} from "@/lib/scenario/scenarioStore";
import { noiseSeed } from "@/lib/processing/request";
import { useDebouncedValue } from "@/lib/useDebouncedValue";
import { useLinkBudget } from "@/lib/useLinkBudget";
import { useRawDataGrid } from "@/lib/useRawDataGrid";
import { useSceneGeometry } from "@/lib/useSceneGeometry";
import { useSignalDesign } from "@/lib/useSignalDesign";
import { formatValue } from "@/lib/units";
import { LinkBudgetCard } from "./LinkBudgetCard";
import { SceneDerived } from "./SceneDerived";
import { SceneParameterPanel } from "./SceneParameterPanel";
import { TargetPlacementCard } from "./TargetPlacementCard";

const SceneView3D = dynamic(() => import("./SceneView3D").then((module) => module.SceneView3D), {
  ssr: false,
  loading: () => (
    <div className="flex h-[640px] items-center justify-center rounded-2xl border border-white/10 bg-[var(--color-canvas)] text-sm text-[var(--color-muted)]">
      Loading 3D view…
    </div>
  ),
});

const SKY = "#38bdf8";
const ROSE = "#f472b6";

export function SceneWorkspace() {
  const scenario = useScenario();
  const { signal: ui, scene, antenna, targets, flight, link } = scenario;
  const hydrated = useHydrated();
  const revision = useScenarioRevision();
  const debouncedScene = useDebouncedValue(scene, 300);
  const debouncedAntenna = useDebouncedValue(antenna, 300);
  const debouncedTargets = useDebouncedValue(targets, 300);
  const debouncedFlight = useDebouncedValue(flight, 300);
  const debouncedLink = useDebouncedValue(link, 300);
  const { signal, error: signalError } = useSignalDesign(ui);
  const { geometry, broadening, applied, error: geometryError, loading } = useSceneGeometry(
    ui,
    debouncedScene,
    debouncedAntenna,
  );
  const { grid, error: gridError } = useRawDataGrid(
    debouncedScene,
    debouncedAntenna,
    ui,
    debouncedTargets,
    debouncedFlight,
    debouncedLink,
  );
  const { budget, error: budgetError } = useLinkBudget(debouncedScene, debouncedAntenna, ui, debouncedLink);
  const error = geometryError ?? signalError;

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
    <div className="grid gap-6 px-6 pt-32 pb-10 lg:grid-cols-[320px_1fr]">
      <div className="self-start lg:sticky lg:top-24">
        {/* NumberField copies its value into state once; remount after hydration and after a preset so the values show. */}
        <SceneParameterPanel
          key={`${hydrated ? "stored" : "default"}-${revision}`}
          value={scene}
          onChange={setSceneParams}
          antenna={antenna}
          geometry={geometry}
        />
      </div>
      <div className="min-w-0 space-y-6">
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
        {geometry && applied && broadening !== undefined ? (
          <>
            <SceneView3D geometry={geometry} scene={applied} targets={targets} />
            <TargetPlacementCard
              key={`${hydrated ? "stored" : "default"}-${revision}`}
              targets={targets}
              geometry={geometry}
              onChange={setTargets}
              flight={flight}
              grid={grid}
              gridError={gridError}
              velocityMps={applied.velocityMps}
              onFlightChange={setFlight}
              radiometry={link.radiometry}
            />
            <LinkBudgetCard
              key={`${hydrated ? "stored" : "default"}-${revision}`}
              link={link}
              onChange={setLinkBudget}
              budget={budget}
              error={budgetError}
              signal={ui}
              antenna={antenna}
              noiseSeed={noiseSeed(scenario)}
            />
            <SceneDerived geometry={geometry} broadening={broadening} prfHz={applied.prfHz} />
          </>
        ) : (
          !error && <p className="text-sm text-[var(--color-muted)]">Computing…</p>
        )}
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
        {chirp && (
          <PlotCard title="Chirp s(t)" subtitle="Unweighted transmitted pulse" primitives={["time_axis", "chirp"]}>
            <LinePlot series={chirp} xLabel="Time (µs)" yLabel="Amplitude" xScale={1e6} />
          </PlotCard>
        )}
      </div>
    </div>
  );
}
