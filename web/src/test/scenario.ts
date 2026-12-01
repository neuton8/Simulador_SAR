import { DEFAULT_GRAPH } from "@/lib/processing/graph";
import { DEFAULT_ANTENNA_PARAMS } from "@/lib/scenario/antennaParams";
import { DEFAULT_FLIGHT } from "@/lib/scenario/flight";
import { DEFAULT_LINK_BUDGET } from "@/lib/scenario/linkBudget";
import type { Scenario } from "@/lib/scenario/scenarioStore";
import { DEFAULT_SCENE_PARAMS } from "@/lib/scenario/sceneParams";
import { DEFAULT_SIGNAL_PARAMS } from "@/lib/scenario/signalParams";
import { DEFAULT_TARGETS } from "@/lib/scenario/targets";
import { DEFAULT_TRAJECTORY } from "@/lib/scenario/trajectory";

/** The store's default scenario (DEFAULT_SCENARIO in scenarioStore.ts) without loading the store; `overrides` replace whole parts. */
export function testScenario(overrides: Partial<Scenario> = {}): Scenario {
  return {
    signal: DEFAULT_SIGNAL_PARAMS,
    scene: DEFAULT_SCENE_PARAMS,
    antenna: DEFAULT_ANTENNA_PARAMS,
    targets: DEFAULT_TARGETS,
    flight: DEFAULT_FLIGHT,
    trajectory: DEFAULT_TRAJECTORY,
    link: DEFAULT_LINK_BUDGET,
    graph: DEFAULT_GRAPH,
    simulatedBackup: null,
    ...overrides,
  };
}
