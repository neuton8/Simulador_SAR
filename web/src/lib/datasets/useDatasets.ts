import { api, ApiError, formatDetail, type DatasetOut } from "@/lib/api/client";
import { useApiResult, type ApiResult } from "@/lib/useApiResult";

async function fetchDatasets(_input: true, signal: AbortSignal): Promise<DatasetOut[]> {
  const { data, error } = await api.GET("/datasets", { signal });
  if (data !== undefined) return data as DatasetOut[]; // the fetch types turn the [rows, columns] tuple into number[]
  throw new ApiError(formatDetail((error as { detail?: unknown } | undefined)?.detail));
}

/** The datasets on the API machine, valid and invalid, fetched once; `data` is undefined until the call succeeds. */
export function useDatasets(): ApiResult<DatasetOut[]> {
  return useApiResult<true, DatasetOut[]>(true, fetchDatasets);
}
