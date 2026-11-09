import { useEffect, useState } from "react";
import { runNodeImage, type ImageOut, type ImageRequest, type ProcessingRequest } from "@/lib/api/client";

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

interface ImageState {
  key: string | null;
  image?: ImageOut;
  runKey?: string;
  error?: string;
}

/** One component of a window of a node's matrix from the last run, fetched only while `enabled`; keeps the previous image while a new one loads. */
export function useNodeImage(
  runKey: string | undefined,
  nodeId: string,
  component: ImageComponent,
  window: SampleWindow | null,
  enabled: boolean,
): NodeImage {
  const key = enabled && runKey !== undefined ? JSON.stringify([runKey, nodeId, component, window]) : null;
  const [state, setState] = useState<ImageState>({ key: null });

  useEffect(() => {
    if (key === null || runKey === undefined) return;
    const controller = new AbortController();
    const request = JSON.parse(runKey) as ProcessingRequest;
    runNodeImage(
      { ...request, node: nodeId, component, rows: window?.rows ?? null, cols: window?.cols ?? null },
      controller.signal,
    )
      .then((image) => setState({ key, runKey, image }))
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setState({ key, error: err instanceof Error ? err.message : "Request failed." });
      });
    return () => controller.abort();
    // `key` already encodes runKey, nodeId, component and window.
    // eslint-disable-next-line react-hooks/exhaustive-deps
  }, [key]);

  return {
    image: state.image,
    error: state.error,
    loading: key !== null && state.key !== key,
    requestKey: state.image ? state.runKey : undefined,
  };
}
