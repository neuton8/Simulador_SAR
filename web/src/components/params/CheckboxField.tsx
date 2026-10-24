"use client";

interface CheckboxFieldProps {
  label: string;
  description?: string;
  checked: boolean;
  onChange: (checked: boolean) => void;
}

export function CheckboxField({ label, description, checked, onChange }: CheckboxFieldProps) {
  return (
    <label className="flex items-start gap-2 text-xs">
      <input
        type="checkbox"
        checked={checked}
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
