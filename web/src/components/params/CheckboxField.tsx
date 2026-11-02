"use client";

import { useScenarioLocked } from "@/lib/jobStore";

interface CheckboxFieldProps {
  label: string;
  description?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
  disabled?: boolean;
}

export function CheckboxField({ label, description, checked, onChange, disabled = false }: CheckboxFieldProps) {
  const locked = useScenarioLocked();
  const off = disabled || locked;
  return (
    <label className={`flex items-start gap-2 text-xs ${off ? "opacity-50" : ""}`}>
      <input
        type="checkbox"
        checked={checked}
        disabled={off}
        onChange={(event) => onChange(event.target.checked)}
        className="mt-0.5 accent-sky-400"
      />
      <span>
        <span>{label}</span>
        {description && <span className="block text-[var(--color-muted)]">{description}</span>}
      </span>
    </label>
  );
}
