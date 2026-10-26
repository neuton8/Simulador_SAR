import { useSyncExternalStore } from "react";
import { BUILT_IN_PRESETS } from "./presets";
import { parseScenario, type Scenario } from "./scenarioStore";

/** A configuration the user saved under a name. */
export interface SavedPreset {
  name: string;
  /** ISO timestamp; empty when unknown. */
  savedAt: string;
  scenario: Scenario;
}

/** Bump the version suffix whenever `SavedPreset` changes shape. */
const STORAGE_KEY = "sar-sim:presets:v1";
export const MAX_SAVED_PRESETS = 50;
export const MAX_PRESET_NAME = 60;
export const PRESET_FILE_FORMAT = "sar-sim-presets";
const IMPORTED_SUFFIX = " (imported)";

const EMPTY: SavedPreset[] = [];

let current: SavedPreset[] | null = null;
const listeners = new Set<() => void>();

const isBuiltInName = (name: string) =>
  BUILT_IN_PRESETS.some((preset) => preset.name.toLowerCase() === name.toLowerCase());

/** One stored or imported item as a preset, or null when it is not one. */
function parseItem(item: unknown, renameBuiltIn: boolean): SavedPreset | null {
  if (typeof item !== "object" || item === null) return null;
  const { name, savedAt, scenario } = item as Record<string, unknown>;
  if (typeof name !== "string" || typeof scenario !== "object" || scenario === null) return null;
  let trimmed = name.trim();
  if (trimmed.length < 1 || trimmed.length > MAX_PRESET_NAME) return null;
  if (isBuiltInName(trimmed)) {
    if (!renameBuiltIn) return null;
    trimmed = trimmed.slice(0, MAX_PRESET_NAME - IMPORTED_SUFFIX.length) + IMPORTED_SUFFIX;
  }
  return {
    name: trimmed,
    savedAt: typeof savedAt === "string" ? savedAt : "",
    scenario: parseScenario(scenario),
  };
}

/** The valid, distinct saved presets of a stored value, at most `MAX_SAVED_PRESETS`. */
export function parsePresets(stored: unknown): SavedPreset[] {
  if (!Array.isArray(stored)) return [];
  const presets: SavedPreset[] = [];
  const seen = new Set<string>();
  for (const item of stored) {
    const preset = parseItem(item, false);
    if (!preset || seen.has(preset.name)) continue;
    seen.add(preset.name);
    presets.push(preset);
  }
  return presets.slice(0, MAX_SAVED_PRESETS);
}

function load(): SavedPreset[] {
  try {
    const raw = localStorage.getItem(STORAGE_KEY);
    return raw === null ? [] : parsePresets(JSON.parse(raw));
  } catch {
    return [];
  }
}

function getSnapshot(): SavedPreset[] {
  current ??= load();
  return current;
}

function getServerSnapshot(): SavedPreset[] {
  return EMPTY;
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  return () => listeners.delete(listener);
}

function commit(next: SavedPreset[]): void {
  current = next;
  try {
    localStorage.setItem(STORAGE_KEY, JSON.stringify(current));
  } catch {
    // Storage can be blocked or full; the presets still live in memory.
  }
  listeners.forEach((listener) => listener());
}

/** The presets saved in this browser; the server and the first client render see none. */
export function useSavedPresets(): readonly SavedPreset[] {
  return useSyncExternalStore(subscribe, getSnapshot, getServerSnapshot);
}

/** Why `name` cannot be saved now, or null when it can. */
export function presetNameError(name: string, saved: readonly SavedPreset[]): string | null {
  const trimmed = name.trim();
  if (trimmed === "") return "Enter a name.";
  if (trimmed.length > MAX_PRESET_NAME) return `At most ${MAX_PRESET_NAME} characters.`;
  if (isBuiltInName(trimmed)) return "A built-in preset has this name.";
  if (saved.length >= MAX_SAVED_PRESETS && !saved.some((preset) => preset.name === trimmed)) {
    return `At most ${MAX_SAVED_PRESETS} saved presets; delete one first.`;
  }
  return null;
}

/** Saves `scenario` under `name`, replacing the preset of that exact name in place. */
export function savePreset(name: string, scenario: Scenario): void {
  const trimmed = name.trim();
  const entry: SavedPreset = {
    name: trimmed,
    savedAt: new Date().toISOString(),
    scenario: structuredClone(scenario),
  };
  const saved = getSnapshot();
  const index = saved.findIndex((preset) => preset.name === trimmed);
  commit(index >= 0 ? saved.map((preset, i) => (i === index ? entry : preset)) : [...saved, entry]);
}

export function deletePreset(name: string): void {
  commit(getSnapshot().filter((preset) => preset.name !== name));
}

/** The JSON text of an export file. */
export function exportPresets(presets: readonly SavedPreset[]): string {
  return JSON.stringify({ format: PRESET_FILE_FORMAT, version: 1, presets }, null, 2);
}

/**
 * Merges the presets of an export file (or a bare array) into the saved ones: the same name
 * replaces in place, new names are appended, and a built-in name gets an " (imported)" suffix.
 * `skipped` counts invalid items and those past the limit.
 */
export function importPresets(text: string): { imported: number; skipped: number } | { error: string } {
  let parsed: unknown;
  try {
    parsed = JSON.parse(text);
  } catch {
    return { error: "The file is not valid JSON." };
  }
  const items = Array.isArray(parsed)
    ? parsed
    : typeof parsed === "object" && parsed !== null && Array.isArray((parsed as { presets?: unknown }).presets)
      ? (parsed as { presets: unknown[] }).presets
      : null;
  if (items === null) return { error: "No presets found in the file." };

  const merged = [...getSnapshot()];
  let imported = 0;
  let skipped = 0;
  for (const item of items) {
    const preset = parseItem(item, true);
    if (!preset) {
      skipped += 1;
      continue;
    }
    const index = merged.findIndex((existing) => existing.name === preset.name);
    if (index >= 0) merged[index] = preset;
    else if (merged.length < MAX_SAVED_PRESETS) merged.push(preset);
    else {
      skipped += 1;
      continue;
    }
    imported += 1;
  }
  if (imported > 0) commit(merged);
  return { imported, skipped };
}
