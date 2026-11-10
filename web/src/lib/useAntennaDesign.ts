import { runAntennaDesign } from "@/lib/api/client";
import { toAntennaDesignBody, type AntennaUiParams } from "@/lib/scenario/antennaParams";
import { useApiResult } from "@/lib/useApiResult";

/** Runs `antenna_design` for the antenna parameters; keeps the last good result when a request fails. */
export function useAntennaDesign(antenna: AntennaUiParams) {
  const { data, error, loading } = useApiResult(toAntennaDesignBody(antenna), runAntennaDesign);
  return { design: data, error, loading };
}
