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
export type AntennaPatternParams = components["schemas"]["AntennaPatternParams"];
export type AntennaPatternOut = components["schemas"]["AntennaPatternOut"];
export type RawDataRequest = components["schemas"]["RawDataRequest"];
export type RawDataOut = components["schemas"]["RawDataOut"];
export type RawDataView = components["schemas"]["RawDataView"];
export type PointTarget = components["schemas"]["PointTarget"];
export type CatalogOut = components["schemas"]["CatalogOut"];
export type PrimitiveOut = components["schemas"]["PrimitiveOut"];
export type StageOut = components["schemas"]["StageOut"];
export type StepOut = components["schemas"]["StepOut"];
export type BeamPattern = NonNullable<AntennaPatternParams["beam_pattern"]>;
export type WindowName = NonNullable<SignalDesignParams["window"]>;
export type FilterDesign = NonNullable<PointTargetParams["filter_design"]>;

export const api = createClient<paths>({
  baseUrl: process.env.NEXT_PUBLIC_API_URL ?? "http://localhost:8000",
});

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

export async function runAntennaPattern(body: AntennaPatternParams, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/antenna_pattern", { body, signal }));
}

export async function runRawData(body: RawDataRequest, signal?: AbortSignal) {
  return unwrap(await api.POST("/stages/raw_data", { body, signal }));
}

export async function fetchCatalog(): Promise<CatalogOut> {
  return unwrap(await api.GET("/catalog"));
}
