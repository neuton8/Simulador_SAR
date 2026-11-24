import { useScenario } from "@/lib/scenario/scenarioStore";
import { sourceDatasetId } from "@/lib/processing/graph";
import { isLocked } from "./datasetScenario";
import { useDatasets } from "./useDatasets";

/** A function giving the badge text ("from dataset ERS-1") of a scenario field the dataset source locks, or undefined when it is free. */
export function useDatasetLock(): (group: "scene" | "signal", field: string) => string | undefined {
  const scenario = useScenario();
  const { data } = useDatasets();
  const id = sourceDatasetId(scenario.graph);
  const name = data?.find((dataset) => dataset.id === id)?.sensor ?? id;
  return (group, field) => (isLocked(scenario, group, field) ? `from dataset ${name}` : undefined);
}
