"use client";

import Link from "next/link";
import { StepsButton } from "@/components/equation/StepsButton";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { Group } from "@/components/params/Group";
import type { NodeView } from "@/lib/api/client";
import { useStageCatalog, type ProcessingCatalog } from "@/lib/api/CatalogProvider";
import { useDatasets } from "@/lib/datasets/useDatasets";
import { useScenarioLocked } from "@/lib/jobStore";
import { linkedValues, NOISE_KEYS, NOISE_LABELS, type BlockInstance, type NoiseModel } from "@/lib/processing/blocks";
import {
  childId,
  instanceOf,
  instanceRef,
  restoreGroup,
  SOURCE_ID,
  ungroup,
  updateInstance,
  type GroupNodeModel,
  type ProcessingGraph,
} from "@/lib/processing/graph";
import { isConnected, noiseSeed } from "@/lib/processing/request";
import { formatPerPixel, formatPixels, formatSeconds, fullImageSeconds } from "@/lib/processing/timing";
import { antennaLabel } from "@/lib/scenario/antennaParams";
import type { Scenario } from "@/lib/scenario/scenarioStore";
import { formatValue, formatWatts } from "@/lib/units";
import { currentResult, nodeError, nodeStatus, nodeTiming, type ProcessingRun } from "@/lib/useProcessingRun";
import { AnalysisView } from "./AnalysisView";
import { groundHeader } from "./axes";
import { BlockParamsForm } from "./BlockParamsForm";
import { DatasetPanel, SourceSelect } from "./DatasetPanel";
import { blockData } from "./flow";
import { NodeViews } from "./NodeViews";
import { STATUS_LABEL, StatusDot } from "./StatusDot";
import { TargetsTable } from "./TargetsTable";

interface NodeDetailsProps {
  flowId: string;
  graph: ProcessingGraph;
  scenario: Scenario;
  catalog: ProcessingCatalog | null;
  run: ProcessingRun;
  connected: ReadonlySet<string>;
  onGraphChange: (graph: ProcessingGraph, remount?: boolean) => void;
  onSelect: (id: string | null) => void;
}

const BUTTON =
  "rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]";

const PRESUM_CURVED_TEXT =
  "Presum: keep PRF/k above the Doppler bandwidth B_D of the placement disc (docs/theory/curved-trajectories.md eq. (20), on the Scene Track card), so that the presum does not alias.";
const PRESUM_TEXT =
  "Presum k low-pass filters the pulses around the Doppler centroid and keeps every k-th one, so the matrix has k times fewer rows. Use it when the raw data is over the 2^24-sample limit, and keep PRF/k above the Doppler bandwidth (≈ 0.886·2V/Lₐ).";

const NOISE_TEXT =
  "Receiver noise is thermal noise of power N = k·T_sys·B (Scene › Link budget): white complex samples, band-limited to |f| ≤ B/2 by an ideal receiver filter and added to every recorded sample before the presum. Pulse n draws from (seed, n), so a seed always gives the same realization; New realization draws another.";

/** Remount key of NodeViews: the zoom resets when the node or the shape of its matrix changes. */
function viewKey(nodeId: string, view: NodeView): string {
  return `${nodeId}:${view.num_rows}x${view.num_cols}:${view.range_axis.domain}:${view.azimuth_axis.domain}`;
}

function GroupDetails({ group, ...props }: NodeDetailsProps & { group: GroupNodeModel }) {
  const { graph, scenario, catalog, run, connected, onGraphChange, onSelect } = props;
  const stages = useStageCatalog();
  const locked = useScenarioLocked();
  const state = { catalog, run, requestNodes: [], connected, selectedId: null, measured: {}, dragged: {}, drag: null };
  const statuses = group.blocks.map((_, i) => nodeStatus(run, childId(group.id, i), isConnected(connected, group.id)));
  const lastId = childId(group.id, group.blocks.length - 1);
  const lastEnabled = !run.running && Boolean(currentResult(run, lastId)?.view);
  const last = run.lastGood[lastId]?.view;
  const lastBlock = group.blocks[group.blocks.length - 1].block;
  const lastStage = catalog?.blocks.get(lastBlock)?.stage;
  return (
    <div className="space-y-6">
      <GlassPanel radius={24} className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="flex items-center gap-2 text-sm font-semibold">
              {group.title}
              {group.custom && (
                <span className="rounded-full bg-violet-400/20 px-1.5 text-[10px] font-normal text-violet-200">
                  custom
                </span>
              )}
            </h2>
            <p className="text-xs text-[var(--color-muted)]">{catalog?.pipelines.get(group.pipeline)?.summary}</p>
          </div>
          <div className="flex items-center gap-2">
            <button
              type="button"
              disabled={locked || !group.custom}
              onClick={() => onGraphChange(restoreGroup(graph, group.id), true)}
              className={BUTTON}
            >
              Restore defaults
            </button>
            <button
              type="button"
              disabled={locked}
              onClick={() => {
                onGraphChange(ungroup(graph, group.id), true);
                onSelect(null);
              }}
              className={BUTTON}
            >
              Ungroup
            </button>
          </div>
        </div>
        <div className="mt-4 flex flex-wrap gap-2">
          {group.blocks.map((b, i) => (
            <button
              key={i}
              type="button"
              onClick={() => onSelect(childId(group.id, i))}
              className="flex items-center gap-2 rounded-full bg-white/5 px-3 py-1 text-xs hover:bg-white/10"
            >
              <StatusDot status={statuses[i]} />
              {i + 1} · {blockData(b, childId(group.id, i), true, state).title}
            </button>
          ))}
        </div>
        <p className="mt-3 text-xs text-[var(--color-muted)]">
          Expand the group on the canvas to see each block&apos;s output; Ungroup turns it into ordinary blocks you can
          rewire.
        </p>
      </GlassPanel>
      {last && (
        <NodeViews
          key={viewKey(lastId, last)}
          view={last}
          block={lastBlock}
          blockTitle={catalog?.blocks.get(lastBlock)?.title ?? lastBlock}
          nodeId={lastId}
          runKey={run.outKey}
          requestKey={run.lastGoodKey[lastId]}
          enabled={lastEnabled}
          interactive={run.out?.mode !== "background"}
          velocity={scenario.scene.velocityMps}
          primitives={lastStage ? (stages?.get(lastStage)?.primitives ?? []) : []}
        />
      )}
    </div>
  );
}

/** Details of the selected node: status, parameters, and its full views or analysis. */
export function NodeDetails(props: NodeDetailsProps) {
  const { flowId, graph, scenario, catalog, run, connected, onGraphChange } = props;
  const stages = useStageCatalog();
  const datasets = useDatasets();
  const ref = instanceRef(graph, flowId);
  if (!ref) return null;
  if (ref.node.kind === "group" && ref.index === null) return <GroupDetails {...props} group={ref.node} />;
  const instance = instanceOf(ref);
  if (!instance) return null;
  const presum = Number(instance.params.presum ?? 1);
  const isSourceNode = ref.node.kind === "block" && ref.node.id === SOURCE_ID;

  const meta = catalog?.blocks.get(instance.block);
  const stage = meta ? stages?.get(meta.stage) : undefined;
  const isConn = isConnected(connected, flowId);
  const status = nodeStatus(run, flowId, isConn);
  const current = currentResult(run, flowId);
  const good = run.lastGood[flowId];
  const view = good?.view;
  const out = run.out;
  const group = ref.node.kind === "group" ? ref.node : null;
  const seed = noiseSeed(scenario);
  const normalized = scenario.link.radiometry !== "radar_equation";
  let noiseText = `${NOISE_LABELS[instance.params.noise as NoiseModel]} · N = ${out?.noise_power != null ? formatWatts(out.noise_power) : "…"} · seed ${seed}`;
  if (normalized) noiseText = "Off (normalized amplitude model)";
  else if (seed === null) noiseText = "Off";

  let statusLine: string | null = null;
  if (!isConn) statusLine = "Not connected to Raw data: wire an input into it to run it.";
  else if (status === "error") statusLine = nodeError(run, flowId) ?? "Error";
  else if (status === "blocked") statusLine = "Not run: a block upstream failed.";

  const timing = nodeTiming(run, flowId);
  const timingRows: (readonly [string, string])[] = [];
  if (status === "done" && timing) {
    const seconds = timing.compute_seconds;
    timingRows.push([
      "Compute time",
      seconds == null ? "—" : `${formatSeconds(seconds)}${timing.cached ? " (cached)" : ""}`,
    ]);
    const measuredIn = timing.measured_in === "live" ? "live" : timing.measured_in === "job" ? "background job" : "—";
    timingRows.push(["Measured in", measuredIn]);
    const pixels = timing.pixels_summed;
    if (instance.block === "backprojection" && pixels && seconds != null && view) {
      timingRows.push(["Pixels summed", formatPixels(pixels)]);
      timingRows.push(["Time per pixel", formatPerPixel(seconds, pixels)]);
      timingRows.push([
        "Full image (estimated)",
        pixels === view.num_rows * view.num_cols
          ? "measured"
          : formatSeconds(fullImageSeconds(seconds, pixels, view.num_rows, view.num_cols)),
      ]);
    }
  }

  const edit = (update: (b: BlockInstance) => BlockInstance) => onGraphChange(updateInstance(graph, flowId, update));

  return (
    <div className="space-y-6">
      <GlassPanel radius={24} className="p-5">
        <div className="flex flex-wrap items-start justify-between gap-3">
          <div>
            <h2 className="text-sm font-semibold">{meta?.title ?? instance.block}</h2>
            <p className="text-xs text-[var(--color-muted)]">
              {stage?.summary}
              {group && ` Block ${(ref.index ?? 0) + 1} of ${group.title}.`}
            </p>
          </div>
          <div className="flex items-center gap-4 text-xs">
            {instance.block === "raw_data" && (
              <>
                <Link href="/scene" className="text-sky-300 hover:underline">
                  Edit targets in Scene
                </Link>
                <Link href="/signal" className="text-sky-300 hover:underline">
                  Edit pulse in Signal
                </Link>
              </>
            )}
            <span className="flex items-center gap-1.5 text-[var(--color-muted)]">
              <StatusDot status={status} />
              {STATUS_LABEL[status]}
            </span>
            {meta && <StepsButton stage={meta.stage} title={meta.title} />}
          </div>
        </div>
        {statusLine && <p className="mt-3 text-xs text-amber-300">{statusLine}</p>}
        {good?.warning && <p className="mt-3 text-xs text-amber-300">{good.warning}</p>}
        {view && (
          <dl className="mt-4 grid grid-cols-2 gap-x-6 gap-y-3 text-sm md:grid-cols-3 xl:grid-cols-5">
            {(
              [
                ["Matrix (rows × columns)", `${view.num_rows} × ${view.num_cols}`],
                ["Range axis", view.domains.range ?? "—"],
                ["Azimuth axis", view.domains.azimuth ?? "—"],
                ["Peak |s|", view.peak_magnitude.toPrecision(4)],
                ["Image", `${view.image_height} × ${view.image_width} px`],
                ...timingRows,
              ] as const
            ).map(([label, value]) => (
              <div key={label}>
                <dt className="text-xs text-[var(--color-muted)]">{label}</dt>
                <dd className="font-medium tabular-nums">{value}</dd>
              </div>
            ))}
          </dl>
        )}
      </GlassPanel>

      <div className="grid gap-6 lg:grid-cols-[300px_1fr]">
        <GlassPanel as="aside" radius={24} className="self-start p-5">
          <Group title="Parameters">
            {instance.block === "real_data" ? (
              <div className="space-y-3 text-xs">
                <SourceSelect scenario={scenario} datasets={datasets} />
                <DatasetPanel
                  id={String(instance.params.dataset)}
                  dataset={datasets.data?.find((dataset) => dataset.id === instance.params.dataset)}
                />
                <p className="text-[var(--color-muted)]">
                  PRF, sampling rate, altitude and look angle come from the dataset and are locked. The velocity, pulse
                  and chirp sign, Doppler centroid (squint), carrier and antenna length stay editable in{" "}
                  <Link href="/scene" className="text-sky-300 hover:underline">
                    Scene
                  </Link>
                  ,{" "}
                  <Link href="/signal" className="text-sky-300 hover:underline">
                    Signal
                  </Link>{" "}
                  and{" "}
                  <Link href="/antenna" className="text-sky-300 hover:underline">
                    Antenna
                  </Link>
                  : change one to see the defocus. Point-target analysis and the back-projection region
                  &quot;targets&quot; need simulated targets, so they are off.
                </p>
              </div>
            ) : instance.block === "raw_data" ? (
              <div className="space-y-3 text-xs">
                {isSourceNode && <SourceSelect scenario={scenario} datasets={datasets} />}
                {out && (
                  <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1">
                    {(
                      [
                        ["Raw grid Na × Nr", `${out.num_pulses} × ${out.num_samples}`],
                        ["PRF", `${formatValue(out.prf, 1)} Hz`],
                        ["PRF after presum", `${formatValue(out.prf / presum, 1)} Hz`],
                        ["Sampling rate fs", `${formatValue(out.sampling_rate, 1e6)} MHz`],
                        ["Targets", String(out.targets.length)],
                        ["Beam pattern", antennaLabel(scenario.antenna)],
                        ["Receiver noise", noiseText],
                      ] as const
                    ).map(([label, value]) => (
                      <div key={label} className="contents">
                        <dt className="text-[var(--color-muted)]">{label}</dt>
                        <dd className="tabular-nums">{value}</dd>
                      </div>
                    ))}
                  </dl>
                )}
                <p className="text-[var(--color-muted)]">Geometry, targets and pulse are set in Scene and Signal.</p>
                {normalized && (
                  <p className="text-amber-300">
                    Receiver noise needs the radar-equation amplitude model (
                    <Link href="/scene" className="text-sky-300 hover:underline">
                      Scene › Link budget
                    </Link>
                    ); the raw data is noise-free.
                  </p>
                )}
                <BlockParamsForm
                  instance={instance}
                  signal={scenario.signal}
                  onParams={(params) => edit((b) => ({ ...b, params }))}
                  onFollowSignal={() => undefined}
                  disabledKeys={normalized ? NOISE_KEYS : undefined}
                />
                <p className="text-[var(--color-muted)]">
                  {scenario.trajectory.kind !== "straight" ? PRESUM_CURVED_TEXT : PRESUM_TEXT}
                </p>
                <p className="text-[var(--color-muted)]">{NOISE_TEXT}</p>
              </div>
            ) : (
              <BlockParamsForm
                instance={instance}
                signal={scenario.signal}
                trajectoryKind={scenario.trajectory.kind}
                onParams={(params) => edit((b) => ({ ...b, params }))}
                onFollowSignal={(follow) =>
                  edit((b) => ({
                    ...b,
                    followSignal: follow,
                    params: follow ? b.params : { ...b.params, ...linkedValues(b.block, scenario.signal) },
                  }))
                }
              />
            )}
          </Group>
        </GlassPanel>
        <div className="min-w-0 space-y-6">
          {good?.analysis ? (
            <AnalysisView
              analysis={good.analysis}
              primitives={stage?.primitives ?? []}
              noiseOn={seed !== null}
              idealSnr={out?.targets.map((target) => target.image_snr) ?? []}
              source={{
                nodeId: flowId,
                block: instance.block,
                blockTitle: meta?.title ?? instance.block,
                requestKey: run.lastGoodKey[flowId],
              }}
            />
          ) : view ? (
            <div className="space-y-2">
              {view.ground_grid && (
                <p className="text-xs tabular-nums text-[var(--color-muted)]">{groundHeader(view.ground_grid)}</p>
              )}
              <NodeViews
                key={viewKey(flowId, view)}
                view={view}
                block={instance.block}
                blockTitle={meta?.title ?? instance.block}
                nodeId={flowId}
                runKey={run.outKey}
                requestKey={run.lastGoodKey[flowId]}
                enabled={!run.running && Boolean(current?.view)}
                interactive={out?.mode !== "background"}
                velocity={scenario.scene.velocityMps}
                primitives={stage?.primitives ?? []}
              />
            </div>
          ) : (
            <p className="text-sm text-[var(--color-muted)]">
              {run.running
                ? "Computing…"
                : status === "pending"
                  ? "Not run yet: press Run in background."
                  : "No result yet."}
            </p>
          )}
          {instance.block === "raw_data" && out && <TargetsTable targets={out.targets} scenarioTargets={scenario.targets} />}
        </div>
      </div>
    </div>
  );
}
