"use client";

import { useState } from "react";
import { ExplainButton } from "@/components/equation/ExplainButton";
import { WeightBars } from "@/components/plots/WeightBars";
import { useScenarioLocked } from "@/lib/jobStore";
import { ANTENNA_SECTION_HELP } from "@/lib/help/antennaHelp";
import {
  MAX_ARRAY_ELEMENTS,
  resetPlane,
  taperLabel,
  toCustomPlane,
  type ArrayPlaneUi,
} from "@/lib/scenario/antennaParams";
import { formatWeightList, parseWeightList } from "@/lib/scenario/customWeights";

interface WeightEditorProps {
  /** The live plane from the store. */
  ui: ArrayPlaneUi;
  /** Weights drawn: the custom weights, or the loaded weights of the formula taper. */
  shown: number[];
  color: string;
  /** Saves an edited plane. */
  onChange: (next: ArrayPlaneUi) => void;
}

const PILL = "rounded-full border border-white/15 px-2.5 py-0.5 text-[var(--color-muted)] hover:text-white disabled:opacity-40";

/** Paintable weight bars of one plane with Mirror, Reset, Copy and Paste. */
export function WeightEditor({ ui, shown, color, onChange }: WeightEditorProps) {
  const locked = useScenarioLocked();
  const [mirror, setMirror] = useState(true);
  const [notice, setNotice] = useState<string | null>(null);
  const [pasteOpen, setPasteOpen] = useState(false);
  const [pasteText, setPasteText] = useState("");
  const [pasteMessage, setPasteMessage] = useState<string | null>(null);
  const [copied, setCopied] = useState(false);

  // A formula taper is editable once its weights are loaded for the current N.
  const editable = ui.taper === "custom" || shown.length === ui.numElements;

  const paint = (next: number[]) => {
    if (!next.some((w) => w > 0)) {
      setNotice("At least one weight must be > 0; the stroke was discarded.");
      return;
    }
    setNotice(null);
    onChange(toCustomPlane(ui, next));
  };

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(formatWeightList(shown));
      setCopied(true);
      setTimeout(() => setCopied(false), 1500);
    } catch {
      // No clipboard outside a secure context (e.g. the API host over plain http): show the list to copy by hand.
      setPasteText(formatWeightList(shown));
      setPasteMessage("The clipboard is not available here; copy the list by hand.");
      setPasteOpen(true);
    }
  };

  const apply = () => {
    const parsed = parseWeightList(pasteText, MAX_ARRAY_ELEMENTS);
    if (parsed.error !== undefined) {
      setPasteMessage(parsed.error);
      return;
    }
    onChange(toCustomPlane(ui, parsed.weights));
    setPasteOpen(false);
    setNotice(null);
  };

  return (
    <div className="space-y-1.5">
      <div className="flex flex-wrap items-center gap-2 text-xs">
        <button
          type="button"
          onClick={() => setMirror((value) => !value)}
          aria-pressed={mirror}
          className={`rounded-full border px-2.5 py-0.5 ${
            mirror ? "border-white/40 text-white" : "border-white/15 text-[var(--color-muted)] hover:text-white"
          }`}
        >
          Mirror
        </button>
        {ui.taper === "custom" && (
          <button
            type="button"
            onClick={() => {
              onChange(resetPlane(ui));
              setNotice(null);
            }}
            disabled={locked}
            className={PILL}
          >
            Reset to {taperLabel({ ...ui, taper: ui.resetTaper })}
          </button>
        )}
        <button type="button" onClick={copy} className={PILL}>
          {copied ? "Copied" : "Copy"}
        </button>
        <button
          type="button"
          onClick={() => {
            setPasteText("");
            setPasteMessage(null);
            setPasteOpen(true);
          }}
          disabled={locked}
          className={PILL}
        >
          Paste…
        </button>
        <ExplainButton title="Weights editor" help={ANTENNA_SECTION_HELP.weights} />
      </div>
      <WeightBars weights={shown} color={color} height={140} onPaint={editable && !locked ? paint : undefined} mirror={mirror} />
      <p className="text-[11px] text-[var(--color-muted)]">
        {locked
          ? "Locked while a simulation runs."
          : editable
            ? "Drag across the bars to paint the weights."
            : "Updating the weights…"}
      </p>
      {notice && <p className="text-[11px] text-amber-300">{notice}</p>}
      {pasteOpen && (
        <div className="space-y-1.5">
          <textarea
            rows={4}
            aria-label="Weights to paste"
            placeholder="0.2, 0.6, 1, 0.6, 0.2"
            value={pasteText}
            onChange={(event) => setPasteText(event.target.value)}
            className="w-full rounded-lg bg-white/8 px-2.5 py-1.5 font-mono text-xs ring-1 ring-white/10 outline-none focus:ring-white/40"
          />
          <p className="text-[11px] text-[var(--color-muted)]">
            Values ≥ 0 separated by commas, semicolons, spaces or new lines, decimals with a point. They are divided by
            their maximum, and their count sets N (d stays).
          </p>
          {pasteMessage && <p className="text-[11px] text-amber-300">{pasteMessage}</p>}
          <div className="flex items-center gap-2 text-xs">
            <button type="button" onClick={apply} disabled={locked} className={PILL}>
              Apply
            </button>
            <button type="button" onClick={() => setPasteOpen(false)} className={PILL}>
              Cancel
            </button>
          </div>
        </div>
      )}
    </div>
  );
}
