"use client";

import { useState } from "react";
import { useScenarioLocked } from "@/lib/jobStore";
import { NumberField } from "./NumberField";

interface SeedFieldProps {
  label: string;
  value: number;
  range: [number, number];
  disabled?: boolean;
  onChange: (value: number) => void;
}

/** An integer seed and a "New realization" button that draws a random one in `range`. */
export function SeedField({ label, value, range, disabled = false, onChange }: SeedFieldProps) {
  // NumberField keeps its typed text, so a draw remounts it to show the new seed.
  const [draws, setDraws] = useState(0);
  const locked = useScenarioLocked();
  return (
    <div className="flex items-end gap-2">
      <div className="min-w-0 flex-1">
        <NumberField
          key={draws}
          label={label}
          value={value}
          range={range}
          step={1}
          disabled={disabled}
          onChange={(v) => onChange(Math.round(v))}
        />
      </div>
      <button
        type="button"
        disabled={disabled || locked}
        onClick={() => {
          onChange(range[0] + Math.floor(Math.random() * (range[1] - range[0] + 1)));
          setDraws((n) => n + 1);
        }}
        className="rounded-full border border-white/15 px-3 py-1.5 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]"
      >
        New realization
      </button>
    </div>
  );
}
