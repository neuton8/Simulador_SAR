import createClient from "openapi-fetch";
import type { components, paths } from "./schema";

export type SignalDesignParams = components["schemas"]["SignalDesignParams"];
export type SignalDesignOut = components["schemas"]["SignalDesignOut"];
export type PointTargetParams = components["schemas"]["PointTargetParams"];
export type PointTargetOut = components["schemas"]["PointTargetOut"];
export type PhaseErrorParams = components["schemas"]["PhaseErrorParams"];
export type PhaseErrorOut = components["schemas"]["PhaseErrorOut"];
export type SceneGeometryParams = components["schemas"]["SceneGeometryParams"];
export type SceneGeometryOut = components["schemas"]["SceneGeometryOut"];
export type SceneTrackOut = components["schemas"]["SceneTrackOut"];
export type Trajectory = components["schemas"]["Trajectory"];
export type AntennaDesignParams = components["schemas"]["AntennaDesignParams"];
export type AntennaDesignOut = components["schemas"]["AntennaDesignOut"];
export type AntennaPlaneOut = components["schemas"]["AntennaPlaneOut"];
export type ArrayPlane = components["schemas"]["ArrayPlane"];
export type ArrayTaper = ArrayPlane["taper"];
export type AntennaPatternParams = components["schemas"]["AntennaPatternParams"];
export type AntennaPatternOut = components["schemas"]["AntennaPatternOut"];
export type LinkBudgetParams = components["schemas"]["LinkBudgetParams"];
export type LinkBudgetOut = components["schemas"]["LinkBudgetOut"];
export type RawDataParams = components["schemas"]["RawDataParams"];
export type Platform = components["schemas"]["Platform"];
export type Antenna = components["schemas"]["Antenna"];
export type Chirp = components["schemas"]["Chirp"];
export type Hardware = components["schemas"]["Hardware"];
export type Flight = components["schemas"]["Flight"];
export type RawDataGridOut = components["schemas"]["RawDataGridOut"];
export type RawTargetOut = components["schemas"]["RawTargetOut"];
export type ProcessingRequest = components["schemas"]["ProcessingRequest"];
export type ProcessingNode = ProcessingRequest["nodes"][number];
export type ProcessingOut = components["schemas"]["ProcessingOut"];
export type RealDataNode = components["schemas"]["RealDataNode"];
export type DatasetOut = components["schemas"]["DatasetOut"];
export type DatasetScenarioOut = components["schemas"]["DatasetScenarioOut"];
export type JobOut = components["schemas"]["JobOut"];
export type StoreOut = components["schemas"]["StoreOut"];
export type MachineOut = components["schemas"]["MachineOut"];
export type SystemOut = components["schemas"]["SystemOut"];
export type GpuOut = components["schemas"]["GpuOut"];
export type ImageRequest = components["schemas"]["ImageRequest"];
export type ImageOut = components["schemas"]["ImageOut"];
export type NodeResultOut = components["schemas"]["NodeResultOut"];
export type NodeTimingOut = components["schemas"]["NodeTimingOut"];
export type NodeView = components["schemas"]["NodeView"];
export type AxisOut = components["schemas"]["AxisOut"];
export type DomainsOut = components["schemas"]["DomainsOut"];
export type PointTargetAnalysisOut = components["schemas"]["PointTargetAnalysisOut"];
export type TargetQualityOut = components["schemas"]["TargetQualityOut"];
export type ChipAxisOut = components["schemas"]["ChipAxisOut"];
export type BlockOut = components["schemas"]["BlockOut"];
export type PipelineOut = components["schemas"]["PipelineOut"];
export type PointTarget = components["schemas"]["PointTarget"];
export type CatalogOut = components["schemas"]["CatalogOut"];
export type PrimitiveOut = components["schemas"]["PrimitiveOut"];
export type StageOut = components["schemas"]["StageOut"];
export type StepOut = components["schemas"]["StepOut"];
export type ParamOut = components["schemas"]["ParamOut"];
export type ArgumentOut = components["schemas"]["ArgumentOut"];
export type EvaluateOut = components["schemas"]["EvaluateOut"];
export type EvaluatedValueOut = components["schemas"]["EvaluatedValueOut"];
export type ModelOut = components["schemas"]["ModelOut"];
export type ModelLaneOut = components["schemas"]["ModelLaneOut"];
export type ModelBranchOut = components["schemas"]["ModelBranchOut"];
export type ModelBranchTagOut = components["schemas"]["ModelBranchTagOut"];
export type ModelNoteOut = components["schemas"]["ModelNoteOut"];
export type ModelNodeOut = components["schemas"]["ModelNodeOut"];
export type ModelEdgeOut = components["schemas"]["ModelEdgeOut"];
export type ModelChapterOut = components["schemas"]["ModelChapterOut"];
export type ReviewStatus = ModelNodeOut["review"]["status"];
export type ModelNodeKind = ModelNodeOut["kind"];
export type BeamPattern = NonNullable<Antenna["beam_pattern"]>;
export type WindowName = NonNullable<SignalDesignParams["window"]>;
export type FilterDesign = NonNullable<PointTargetParams["filter_design"]>;

/** Base URL of the API (the value `api` is created with). */
export const API_URL = process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000";

export const api = createClient<paths>({ baseUrl: API_URL });

/** True when the API URL's host is localhost, 127.0.0.1 or ::1 (the API runs on this PC). */
export function isLocalApi(url: string = API_URL): boolean {
  try {
    const host = new URL(url).hostname.replace(/^\[|\]$/g, "");
    return host === "localhost" || host === "127.0.0.1" || host === "::1";
  } catch {
    return false;
  }
}

export class ApiError extends Error {}

/** Turns a FastAPI error detail (string or Pydantic error list) into one readable line. */
export function formatDetail(detail: unknown): string {
  if (typeof detail === "string") return detail;
  if (Array.isArray(detail)) {
    return detail
      .map((item: { loc?: unknown[]; msg?: string }) => {
        const loc = (item.loc ?? []).filter((part) => part !== "body").join(".");
        return loc ? `${loc}: ${item.msg ?? "invalid"}` : (item.msg ?? "invalid");
      })
      .join("; ");
  }
  return "Unexpected API error.";
}

function unwrap<T>(result: { data?: T; error?: unknown }): T {
  if (result.data !== undefined) return result.data;
  const detail = (result.error as { detail?: unknown } | undefined)?.detail;
  throw new ApiError(formatDetail(detail));
}

export async function evaluatePrimitive(
  name: string,
  args: Record<string, number | boolean>,
  signal?: AbortSignal,
) {
  return unwrap(
    await api.POST("/primitives/{name}/evaluate", { params: { path: { name } }, body: { arguments: args }, signal }),
  );
}

export async function runSignalDesign(body: SignalDesignParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/signal_design", { body, signal }));
}

export async function runPointTarget(body: PointTargetParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/point_target_analysis", { body, signal }));
}

export async function runPhaseError(body: PhaseErrorParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/phase_error_analysis", { body, signal }));
}

export async function runSceneGeometry(body: SceneGeometryParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/scene_geometry", { body, signal }));
}

export async function runAntennaDesign(body: AntennaDesignParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/antenna_design", { body, signal }));
}

export async function runAntennaPattern(body: AntennaPatternParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/antenna_pattern", { body, signal }));
}

export async function runLinkBudget(body: LinkBudgetParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/link_budget", { body, signal }));
}

export async function runRawDataGrid(body: RawDataParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/raw_data_grid", { body, signal }));
}

export async function runProcessing(body: ProcessingRequest, signal?: AbortSignal, fresh = false) {
  // openapi-fetch types the source node's `input?: null` as `undefined`; the source never sends one.
  // `fresh` is a query parameter, never part of the request body (its JSON is the cache key).
  return unwrap(
    await api.POST("/processing/run", {
      body: body as never,
      params: fresh ? { query: { fresh: true } } : undefined,
      signal,
    }),
  );
}

export async function runNodeImage(body: ImageRequest, signal?: AbortSignal) {
  // Same cast as runProcessing: the source node's `input?: null`.
  return unwrap(await api.POST("/processing/image", { body: body as never, signal }));
}

export async function startJob(body: ProcessingRequest, fresh = false): Promise<JobOut> {
  // Same cast as runProcessing: the source node's `input?: null`.
  return unwrap(
    await api.POST("/processing/jobs", { body: body as never, params: fresh ? { query: { fresh: true } } : undefined }),
  );
}

export async function fetchCurrentJob(signal?: AbortSignal): Promise<JobOut> {
  return unwrap(await api.GET("/processing/jobs/current", { signal }));
}

export async function cancelJob(): Promise<JobOut> {
  return unwrap(await api.POST("/processing/jobs/current/cancel"));
}

export async function fetchStore(signal?: AbortSignal): Promise<StoreOut> {
  return unwrap(await api.GET("/processing/store", { signal }));
}

export async function fetchMachine(signal?: AbortSignal): Promise<MachineOut> {
  return unwrap(await api.GET("/processing/machine", { signal }));
}

export async function fetchSystem(signal?: AbortSignal): Promise<SystemOut> {
  return unwrap(await api.GET("/system", { signal }));
}

export async function clearStore(): Promise<StoreOut> {
  return unwrap(await api.POST("/processing/store/clear"));
}

export async function fetchCatalog(): Promise<CatalogOut> {
  return unwrap(await api.GET("/catalog"));
}
