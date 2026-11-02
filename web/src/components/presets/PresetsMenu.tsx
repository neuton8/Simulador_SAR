"use client";

import { useRef, useState, type ChangeEvent, type FormEvent } from "react";
import { GlassDialog } from "@/components/glass/GlassDialog";
import { useScenarioLocked } from "@/lib/jobStore";
import { BUILT_IN_PRESETS } from "@/lib/scenario/presets";
import {
  MAX_PRESET_NAME,
  deletePreset,
  exportPresets,
  importPresets,
  presetNameError,
  savePreset,
  useSavedPresets,
} from "@/lib/scenario/presetStore";
import { setScenario, useScenario, type Scenario } from "@/lib/scenario/scenarioStore";

const BUTTON =
  "rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40";
const HEADING = "text-[11px] font-semibold tracking-wider text-[var(--color-muted)] uppercase";

/** Downloads `text` as a file through a temporary link. */
function download(filename: string, text: string): void {
  const url = URL.createObjectURL(new Blob([text], { type: "application/json" }));
  const link = document.createElement("a");
  link.href = url;
  link.download = filename;
  link.click();
  URL.revokeObjectURL(url);
}

/** Nav button that opens the presets window: built-in and saved whole-scenario configurations. */
export function PresetsMenu() {
  const [open, setOpen] = useState(false);
  const [name, setName] = useState("");
  const [message, setMessage] = useState<{ text: string; error: boolean } | null>(null);
  const fileInput = useRef<HTMLInputElement>(null);
  const scenario = useScenario();
  const saved = useSavedPresets();
  const locked = useScenarioLocked();

  const trimmed = name.trim();
  const nameError = presetNameError(name, saved);
  const replaces = saved.some((preset) => preset.name === trimmed);

  const load = (label: string, next: Scenario) => {
    const ok = window.confirm(
      `Load “${label}”? It replaces the current Signal, Scene, targets, flight and processing graph.`,
    );
    if (!ok) return;
    setScenario(structuredClone(next));
    setOpen(false);
  };

  const save = (event: FormEvent) => {
    event.preventDefault();
    if (nameError !== null) return;
    savePreset(trimmed, scenario);
    setName("");
    setMessage({ text: `Saved “${trimmed}”.`, error: false });
  };

  const remove = (label: string) => {
    if (window.confirm(`Delete the preset “${label}”?`)) deletePreset(label);
  };

  const importFile = async (event: ChangeEvent<HTMLInputElement>) => {
    const input = event.currentTarget;
    const file = input.files?.[0];
    if (!file) return;
    const result = importPresets(await file.text());
    setMessage(
      "error" in result
        ? { text: result.error, error: true }
        : { text: `Imported ${result.imported} presets (${result.skipped} skipped).`, error: false },
    );
    input.value = "";
  };

  return (
    <>
      <button
        type="button"
        aria-haspopup="dialog"
        onClick={() => {
          setMessage(null);
          setOpen(true);
        }}
        className="block rounded-full px-4 py-1.5 text-sm font-medium text-[var(--color-muted)] transition-colors hover:text-white"
      >
        Presets
      </button>
      <GlassDialog open={open} onClose={() => setOpen(false)} title="Presets" widthClass="w-[40rem]">
        {locked && <p className="text-xs text-amber-300">Loading a preset is locked while a simulation runs.</p>}
        <section className="space-y-2">
          <h3 className={HEADING}>Save the current configuration</h3>
          <p className="text-xs text-[var(--color-muted)]">
            Signal, Scene, targets, flight and the processing graph, as they are now.
          </p>
          <form onSubmit={save} className="flex items-center gap-2">
            <input
              aria-label="Preset name"
              placeholder="Preset name"
              maxLength={MAX_PRESET_NAME}
              value={name}
              onChange={(event) => setName(event.target.value)}
              className="min-w-0 flex-1 rounded-full border border-white/15 bg-transparent px-3 py-1 text-sm outline-none focus:border-white/40"
            />
            <button type="submit" disabled={nameError !== null} className={BUTTON}>
              {replaces ? "Replace" : "Save"}
            </button>
          </form>
          {nameError !== null && trimmed !== "" && <p className="text-xs text-amber-300">{nameError}</p>}
          {message && (
            <p className={`text-xs ${message.error ? "text-amber-300" : "text-[var(--color-muted)]"}`}>
              {message.text}
            </p>
          )}
        </section>

        <section className="space-y-1">
          <h3 className={HEADING}>Built-in</h3>
          <ul className="divide-y divide-white/10">
            {BUILT_IN_PRESETS.map((preset) => (
              <li key={preset.name} className="flex items-start justify-between gap-3 py-2">
                <div>
                  <p className="text-sm font-medium">{preset.name}</p>
                  <p className="text-xs text-[var(--color-muted)]">{preset.description}</p>
                </div>
                <button type="button" disabled={locked} onClick={() => load(preset.name, preset.scenario)} className={BUTTON}>
                  Load
                </button>
              </li>
            ))}
          </ul>
        </section>

        <section className="space-y-1">
          <h3 className={HEADING}>Saved</h3>
          {saved.length === 0 ? (
            <p className="text-xs text-[var(--color-muted)]">No saved presets yet.</p>
          ) : (
            <ul className="divide-y divide-white/10">
              {saved.map((preset) => (
                <li key={preset.name} className="flex items-start justify-between gap-3 py-2">
                  <div>
                    <p className="text-sm font-medium">{preset.name}</p>
                    {preset.savedAt && (
                      <p className="text-xs text-[var(--color-muted)]">
                        Saved {new Date(preset.savedAt).toLocaleString()}
                      </p>
                    )}
                  </div>
                  <div className="flex gap-2">
                    <button type="button" disabled={locked} onClick={() => load(preset.name, preset.scenario)} className={BUTTON}>
                      Load
                    </button>
                    <button type="button" onClick={() => remove(preset.name)} className={BUTTON}>
                      Delete
                    </button>
                  </div>
                </li>
              ))}
            </ul>
          )}
        </section>

        <footer className="flex gap-2">
          <button
            type="button"
            disabled={saved.length === 0}
            onClick={() => download("sar-sim-presets.json", exportPresets(saved))}
            className={BUTTON}
          >
            Export saved
          </button>
          <button type="button" onClick={() => fileInput.current?.click()} className={BUTTON}>
            Import…
          </button>
          <input
            ref={fileInput}
            type="file"
            accept=".json,application/json"
            onChange={importFile}
            className="hidden"
          />
        </footer>
      </GlassDialog>
    </>
  );
}
