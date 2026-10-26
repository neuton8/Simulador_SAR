"use client";

import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { useProcessingCatalog } from "@/lib/api/CatalogProvider";
import { DEFAULT_GRAPH, instanceRef, type ProcessingGraph } from "@/lib/processing/graph";
import { connectedIds, toProcessingRequest } from "@/lib/processing/request";
import { setGraph, useHydrated, useScenario, useScenarioRevision } from "@/lib/scenario/scenarioStore";
import { useProcessingRun } from "@/lib/useProcessingRun";
import { NodeDetails } from "./NodeDetails";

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
  const run = useProcessingRun(hydrated ? request : null);
  const connected = useMemo(() => connectedIds(scenario.graph), [scenario.graph]);
  const selection = selectedId ? instanceRef(scenario.graph, selectedId) : null;

  const update = (next: ProcessingGraph, remount = false) => {
    setGraph(next);
    if (remount) setRevision((value) => value + 1);
  };
  const reset = () => {
    setGraph(DEFAULT_GRAPH);
    setSelectedId(null);
    setRevision((value) => value + 1);
  };

  const state = run.running ? "Running…" : run.error ? "Error" : run.out ? "Up to date" : "Waiting";

  return (
    <div className="space-y-6 px-6 pt-24 pb-10">
      <GlassPanel radius={24} className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h1 className="text-sm font-semibold">Processing</h1>
            <p className="text-xs text-[var(--color-muted)]">
              Drag blocks from the palette and wire them; each block shows its output in dB (0 to −40 dB from its
              peak). The graph reruns 300 ms after any change.
            </p>
          </div>
          <span className="text-xs text-[var(--color-muted)]">{state}</span>
        </div>
      </GlassPanel>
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
        run={run}
        connected={connected}
        selectedId={selection ? selectedId : null}
        onSelect={setSelectedId}
        onGraphChange={(next) => update(next)}
        onReset={reset}
      />
      {selection && selectedId ? (
        <NodeDetails
          key={`${hydrated}-${selectedId}-${revision}-${scenarioRevision}`}
          flowId={selectedId}
          graph={scenario.graph}
          scenario={scenario}
          catalog={catalog}
          run={run}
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
