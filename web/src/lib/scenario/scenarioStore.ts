import { useSyncExternalStore } from "react";
import { DEFAULT_SIGNAL_PARAMS, type SignalUiParams } from "./signalParams";

/** Everything the workspaces design; each workspace reads what the previous ones produced. */
export interface Scenario {
  signal: SignalUiParams;
}

/** Bump the version suffix whenever `Scenario` changes shape. */
const STORAGE_KEY = "sar-sim:scenario:v1";
const DEFAULT_SCENARIO: Scenario = { signal: DEFAULT_SIGNAL_PARAMS };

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
    const raw = localStorage.getItem(STORAGE_KEY);
    if (raw === null) return DEFAULT_SCENARIO;
    const stored = JSON.parse(raw) as { signal?: unknown };
    return { signal: pick(DEFAULT_SIGNAL_PARAMS, stored.signal) };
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

export function setSignalParams(signal: SignalUiParams): void {
  current = { ...getSnapshot(), signal };
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
  } catch {
    // Storage can be blocked or full; the scenario still lives in memory.
  }
  listeners.forEach((listener) => listener());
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
