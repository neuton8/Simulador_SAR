import { runNodeImage, type ImageOut, type ImageRequest, type ProcessingRequest } from "@/lib/api/client";
import { useApiResult } from "@/lib/useApiResult";

export type ImageComponent = NonNullable<ImageRequest["component"]>;

/** Half-open sample windows [start, stop) of the matrix: pulse rows and range-sample columns. */
export interface SampleWindow {
  rows: [number, number];
  cols: [number, number];
}

export interface NodeImage {
  /** The previous image while a new one loads. */
  image: ImageOut | undefined;
  error: string | undefined;
  loading: boolean;
  /** Request (JSON) the shown image belongs to. */
  requestKey: string | undefined;
}

interface NodeImageInput {
  /** Processing request (JSON) of the run. */
  runKey: string;
  nodeId: string;
  component: ImageComponent;
  window: SampleWindow | null;
}

interface FetchedImage {
  image: ImageOut;
  runKey: string;
}

/** One component of a window of a node's matrix, for the run's request. */
async function fetchNodeImage(
  { runKey, nodeId, component, window }: NodeImageInput,
  signal: AbortSignal,
): Promise<FetchedImage> {
  const request = JSON.parse(runKey) as ProcessingRequest;
  const image = await runNodeImage(
    { ...request, node: nodeId, component, rows: window?.rows ?? null, cols: window?.cols ?? null },
    signal,
  );
  return { image, runKey };
}

/** One component of a window of a node's matrix from the last run, fetched only while `enabled`; keeps the previous image while a new one loads. */
export function useNodeImage(
  runKey: string | undefined,
  nodeId: string,
  component: ImageComponent,
  window: SampleWindow | null,
  enabled: boolean,
): NodeImage {
  const input: NodeImageInput | null =
    enabled && runKey !== undefined ? { runKey, nodeId, component, window } : null;
  // A failed window shows its error, not the previous window's image.
  const { data, error, loading } = useApiResult(input, fetchNodeImage, { keepOnError: false });
  return { image: data?.image, error, loading, requestKey: data?.runKey };
}
