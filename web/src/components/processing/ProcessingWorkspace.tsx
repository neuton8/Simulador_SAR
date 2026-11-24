"use client";

import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { useProcessingCatalog } from "@/lib/api/CatalogProvider";
import {
  DEFAULT_GRAPH,
  instanceRef,
  realDataGraph,
  sourceDatasetId,
  type ProcessingGraph,
} from "@/lib/processing/graph";
import { connectedIds, toProcessingRequest } from "@/lib/processing/request";
import { setGraph, useHydrated, useScenario, useScenarioRevision } from "@/lib/scenario/scenarioStore";
import { useBackgroundJob } from "@/lib/useBackgroundJob";
import { useProcessingRun, type ProcessingRun } from "@/lib/useProcessingRun";
import { BackgroundBar } from "./BackgroundBar";
import { saveNodeImage } from "./figures";
import { NodeDetails } from "./NodeDetails";

const BUTTON =
  "rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]";

const ProcessingCanvas = dynamic(() => import("./ProcessingCanvas").then((module) => module.ProcessingCanvas), {
  ssr: false,
  loading: () => (
    <div className="flex h-[560px] items-center justify-center rounded-2xl border border-white/10 bg-[var(--color-canvas)] text-sm text-[var(--color-muted)]">
      Loading canvas…
    </div>
  ),
});

/** Processing workspace: the block-diagram canvas of the chain and the details of the selected block. */
export function ProcessingWorkspace() {
  const scenario = useScenario();
  const hydrated = useHydrated();
  const scenarioRevision = useScenarioRevision();
  const catalog = useProcessingCatalog();
  const [selectedId, setSelectedId] = useState<string | null>(null);
  const [revision, setRevision] = useState(0);

  const request = useMemo(() => toProcessingRequest(scenario), [scenario]);
  const [refreshKey, setRefreshKey] = useState("");
  const run = useProcessingRun(hydrated ? request : null, refreshKey);
  const background = useBackgroundJob(run.out?.mode === "background", setRefreshKey);
  const view: ProcessingRun = { ...run, job: background.job }; // what ProcessingCanvas and NodeDetails receive
  const connected = useMemo(() => connectedIds(scenario.graph), [scenario.graph]);
  const selection = selectedId ? instanceRef(scenario.graph, selectedId) : null;

  const update = (next: ProcessingGraph, remount = false) => {
    setGraph(next);
    if (remount) setRevision((value) => value + 1);
  };
  const reset = () => {
    const dataset = sourceDatasetId(scenario.graph);
    setGraph(dataset === null ? DEFAULT_GRAPH : realDataGraph(dataset));
    setSelectedId(null);
    setRevision((value) => value + 1);
  };

  const isBackground = run.out?.mode === "background";
  const state = run.running
    ? "Running…"
    : run.error
      ? "Error"
      : isBackground
        ? background.job?.state === "running"
          ? "Running in background…"
          : "Background mode"
        : run.out
          ? "Up to date"
          : "Waiting";

  return (
    <div className="space-y-6 px-6 pt-32 pb-10">
      <GlassPanel radius={24} className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-sm font-semibold">Processing</h1>
            <p className="text-xs text-[var(--color-muted)]">
              Drag blocks from the palette and wire them; each block shows its output in dB (0 to −40 dB from its
              peak). The graph reruns 300 ms after any change.
            </p>
          </div>
          <div className="flex items-center gap-3">
            <span className="text-xs text-[var(--color-muted)]">{state}</span>
            <button
              type="button"
              disabled={run.running || !run.out || background.job?.state === "running"}
              onClick={() => (isBackground ? background.start(request, true) : run.rerunFresh())}
              title="Recompute every block except Raw data, ignoring the cached results"
              className={BUTTON}
            >
              Re-run without cache
            </button>
          </div>
        </div>
      </GlassPanel>
      {run.out && isBackground && <BackgroundBar out={run.out} request={request} background={background} />}
      {run.error && (
        <GlassPanel radius={16} className="px-4 py-3 text-sm">
          <span className="text-amber-300">
            {run.error} <span className="text-[var(--color-muted)]">Showing the last valid results.</span>
          </span>
        </GlassPanel>
      )}
      <ProcessingCanvas
        key={scenarioRevision}
        graph={scenario.graph}
        catalog={catalog}
        run={view}
        requestNodes={request.nodes}
        connected={connected}
        selectedId={selection ? selectedId : null}
        onSelect={setSelectedId}
        onGraphChange={(next) => update(next)}
        onReset={reset}
        onSaveImage={(flowId) =>
          saveNodeImage({
            flowId,
            graph: scenario.graph,
            catalog,
            run: view,
            velocity: scenario.scene.velocityMps,
          })
        }
      />
      {selection && selectedId ? (
        <NodeDetails
          key={`${hydrated}-${selectedId}-${revision}-${scenarioRevision}`}
          flowId={selectedId}
          graph={scenario.graph}
          scenario={scenario}
          catalog={catalog}
          run={view}
          connected={connected}
          onGraphChange={update}
          onSelect={setSelectedId}
        />
      ) : (
        <p className="text-sm text-[var(--color-muted)]">Select a block to see its parameters and full views.</p>
      )}
    </div>
  );
}
