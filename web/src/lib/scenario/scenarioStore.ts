import { useSyncExternalStore } from "react";
import { DEFAULT_FLIGHT, parseFlight, type FlightUi } from "./flight";
import { DEFAULT_GRAPH, parseGraph, type ProcessingGraph } from "@/lib/processing/graph";
import { BEAM_PATTERNS, DEFAULT_SCENE_PARAMS, type SceneUiParams } from "./sceneParams";
import { DEFAULT_SIGNAL_PARAMS, type SignalUiParams } from "./signalParams";
import { DEFAULT_TARGETS, parseTargets, type TargetUi } from "./targets";

/** Everything the workspaces design; each workspace reads what the previous ones produced. */
export interface Scenario {
  signal: SignalUiParams;
  scene: SceneUiParams;
  /** Point targets placed in Scene and simulated in Processing. */
  targets: TargetUi[];
  /** Recording interval of the platform (Target placement). */
  flight: FlightUi;
  /** Processing graph of the canvas. */
  graph: ProcessingGraph;
}

/** Bump the version suffix whenever `Scenario` changes shape. */
const STORAGE_KEY = "sar-sim:scenario:v5";
/** v4 had no flight, v3 no graph and v2 no targets; the newest one present is read once when v5 is missing. */
const LEGACY_KEYS = ["sar-sim:scenario:v4", "sar-sim:scenario:v3", "sar-sim:scenario:v2"];
const DEFAULT_SCENARIO: Scenario = {
  signal: DEFAULT_SIGNAL_PARAMS,
  scene: DEFAULT_SCENE_PARAMS,
  targets: DEFAULT_TARGETS,
  flight: DEFAULT_FLIGHT,
  graph: DEFAULT_GRAPH,
};

let current: Scenario | null = null;
const listeners = new Set<() => void>();

/** Copies each default key; keeps the stored value only when its type matches (finite for numbers). */
function pick<T extends object>(defaults: T, stored: unknown): T {
  const source = (typeof stored === "object" && stored !== null ? stored : {}) as Record<string, unknown>;
  const result: Record<string, unknown> = { ...(defaults as Record<string, unknown>) };
  for (const [key, fallback] of Object.entries(defaults)) {
    const value = source[key];
    if (typeof value !== typeof fallback) continue;
    if (typeof value === "number" && !Number.isFinite(value)) continue;
    result[key] = value;
  }
  return result as T;
}

function load(): Scenario {
  try {
    const raw = [STORAGE_KEY, ...LEGACY_KEYS]
      .map((key) => localStorage.getItem(key))
      .find((value) => value !== null);
    if (raw === undefined) return DEFAULT_SCENARIO;
    const stored = JSON.parse(raw) as {
      signal?: unknown;
      scene?: unknown;
      targets?: unknown;
      flight?: unknown;
      graph?: unknown;
    };
    const scene = pick(DEFAULT_SCENE_PARAMS, stored.scene);
    if (!BEAM_PATTERNS.some((pattern) => pattern.value === scene.beamPattern)) {
      scene.beamPattern = DEFAULT_SCENE_PARAMS.beamPattern;
    }
    return {
      signal: pick(DEFAULT_SIGNAL_PARAMS, stored.signal),
      scene,
      targets: parseTargets(stored.targets),
      flight: parseFlight(stored.flight),
      graph: parseGraph(stored.graph),
    };
  } catch {
    return DEFAULT_SCENARIO;
  }
}

function getSnapshot(): Scenario {
  current ??= load();
  return current;
}

function getServerSnapshot(): Scenario {
  return DEFAULT_SCENARIO;
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function commit(next: Scenario): void {
  current = next;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
  } catch {
    // Storage can be blocked or full; the scenario still lives in memory.
  }
  listeners.forEach((listener) => listener());
}

export function setSignalParams(signal: SignalUiParams): void {
  commit({ ...getSnapshot(), signal });
}

export function setSceneParams(scene: SceneUiParams): void {
  commit({ ...getSnapshot(), scene });
}

export function setTargets(targets: TargetUi[]): void {
  commit({ ...getSnapshot(), targets });
}

export function setFlight(flight: FlightUi): void {
  commit({ ...getSnapshot(), flight });
}

export function setGraph(graph: ProcessingGraph): void {
  commit({ ...getSnapshot(), graph });
}

/** The browser scenario; the server and the first client render see the defaults. */
export function useScenario(): Scenario {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}

/** False during SSR and hydration, true afterwards. */
export function useHydrated(): boolean {
  return useSyncExternalStore(
    () => () => {},
    () => true,
    () => false,
  );
}
