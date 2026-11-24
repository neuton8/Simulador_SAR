"use client";

import { useState } from "react";
import { useScenarioLocked } from "@/lib/jobStore";

interface NumberFieldProps {
  label: string;
  unit?: string;
  value: number;
  onChange: (value: number) => void;
  step?: number | "any";
  min?: number;
  /** Accepted interval; a typed value outside it is flagged and not reported. */
  range?: [number, number];
  disabled?: boolean;
  /** Read-only with this note beside the label, e.g. "from dataset ERS-1". */
  badge?: string;
}

/** Keeps the typed text locally; reports only finite numbers so bad input never reaches the API. */
export function NumberField({ label, unit, value, onChange, step = "any", min, range, disabled = false, badge }: NumberFieldProps) {
  const locked = useScenarioLocked();
  const off = disabled || locked || badge !== undefined;
  const [text, setText] = useState(String(value));
  const [invalid, setInvalid] = useState(false);

  const handle = (raw: string) => {
    setText(raw);
    const parsed = Number(raw);
    if (raw.trim() === "" || !Number.isFinite(parsed) || (range && (parsed < range[0] || parsed > range[1]))) {
      setInvalid(true);
      return;
    }
    setInvalid(false);
    onChange(parsed);
  };

  return (
    <label className={`block text-xs ${off ? "opacity-50" : ""}`}>
      <span className="text-[var(--color-muted)]">{label}</span>
      {badge && (
        <span className="ml-2 rounded-full bg-sky-400/15 px-1.5 py-0.5 text-[10px] text-sky-200">{badge}</span>
      )}
      <span
        className={`mt-1 flex items-center rounded-lg bg-white/8 ring-1 ${
          invalid ? "ring-red-400" : "ring-white/10 focus-within:ring-white/40"
        }`}
      >
        <input
          type="number"
          inputMode="decimal"
          step={step}
          min={min}
          disabled={off}
          value={text}
          onChange={(event) => handle(event.target.value)}
          className="min-w-0 w-full bg-transparent px-2.5 py-1.5 text-sm tabular-nums outline-none"
        />
        {unit && <span className="shrink-0 pr-2.5 whitespace-nowrap text-[var(--color-muted)]">{unit}</span>}
      </span>
    </label>
  );
}
