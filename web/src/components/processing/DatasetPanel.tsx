"use client";

import type { DatasetOut } from "@/lib/api/client";
import { applyDataset, restoreSimulated } from "@/lib/datasets/datasetScenario";
import { useScenarioLocked } from "@/lib/jobStore";
import { sourceDatasetId } from "@/lib/processing/graph";
import { setScenario, type Scenario } from "@/lib/scenario/scenarioStore";
import type { ApiResult } from "@/lib/useApiResult";
import { formatValue } from "@/lib/units";

const REFERENCE_LABEL: Record<string, string> = {
  window_start: "receive-window start",
  pulse_centre: "pulse centre",
};

/** Provenance and acquisition values of the dataset that is the source (read-only). */
export function DatasetPanel({ id, dataset }: { id: string; dataset: DatasetOut | undefined }) {
  if (!dataset) {
    return <p className="text-amber-300">Dataset {id} was not found on the API machine.</p>;
  }
  if (!dataset.valid) {
    return (
      <p className="text-amber-300">
        Dataset {id} is not valid: {dataset.reason}
      </p>
    );
  }
  const rows: (readonly [string, string])[] = [
    ["Sensor", dataset.sensor ?? "—"],
    ["Source", dataset.source ?? "—"],
    ["License", dataset.license ?? "—"],
    ["Shape (pulses × samples)", dataset.shape ? `${dataset.shape[0]} × ${dataset.shape[1]}` : "—"],
    ["PRF", dataset.prf != null ? `${formatValue(dataset.prf, 1)} Hz` : "—"],
    ["Sampling rate fs", dataset.sampling_rate != null ? `${formatValue(dataset.sampling_rate, 1e6, 6)} MHz` : "—"],
    [
      "Near range",
      dataset.near_range != null
        ? `${formatValue(dataset.near_range, 1e3, 7)} km (${REFERENCE_LABEL[dataset.near_range_ref ?? ""] ?? dataset.near_range_ref})`
        : "—",
    ],
    ["Doppler centroid", dataset.doppler_centroid != null ? `${formatValue(dataset.doppler_centroid, 1, 6)} Hz` : "—"],
  ];
  return (
    <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
      {rows.map(([label, value]) => (
        <div key={label} className="contents">
          <dt className="text-[var(--color-muted)]">{label}</dt>
          <dd className="break-words tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

interface SourceSelectProps {
  scenario: Scenario;
  datasets: ApiResult<DatasetOut[]>;
}

/** Picks the source of the graph: the simulated echo, or a stored dataset that applies like a preset. */
export function SourceSelect({ scenario, datasets }: SourceSelectProps) {
  const locked = useScenarioLocked();
  const current = sourceDatasetId(scenario.graph) ?? "";
  const list = datasets.data ?? [];
  const pick = (id: string) => {
    if (id === "") {
      setScenario(restoreSimulated(scenario));
      return;
    }
    const dataset = list.find((candidate) => candidate.id === id);
    if (dataset) setScenario(applyDataset(scenario, dataset));
  };
  return (
    <div className="space-y-1">
      <label className={`block text-xs ${locked ? "opacity-50" : ""}`}>
        <span className="text-[var(--color-muted)]">Source</span>
        <select
          value={current}
          disabled={locked}
          onChange={(event) => pick(event.target.value)}
          className="mt-1 w-full rounded-lg bg-white/8 px-2.5 py-1.5 text-sm ring-1 ring-white/10 outline-none focus:ring-white/40 [&>option]:bg-[#0b0f17]"
        >
          <option value="">Simulated</option>
          {list.map((dataset) => (
            <option
              key={dataset.id}
              value={dataset.id}
              disabled={!dataset.valid}
              title={dataset.valid ? undefined : (dataset.reason ?? undefined)}
            >
              {dataset.valid ? (dataset.title ?? dataset.id) : `${dataset.id} (invalid: ${dataset.reason})`}
            </option>
          ))}
          {current !== "" && !list.some((dataset) => dataset.id === current) && (
            <option value={current}>{current} (not found)</option>
          )}
        </select>
      </label>
      {datasets.error && <p className="text-amber-300">Could not list the datasets: {datasets.error}</p>}
      {current === "" && list.length === 0 && !datasets.error && (
        <p className="text-[var(--color-muted)]">
          No dataset on the API machine: copy a converted .h5 file into its datasets folder.
        </p>
      )}
    </div>
  );
}
