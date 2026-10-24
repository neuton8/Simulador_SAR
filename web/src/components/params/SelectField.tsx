"use client";

export function SelectField<T extends string | number>({
  label,
  value,
  options,
  onChange,
  format = String,
}: {
  label: string;
  value: T;
  options: readonly T[];
  onChange: (value: T) => void;
  /** Option text; the value itself by default. */
  format?: (value: T) => string;
}) {
  return (
    <label className="block text-xs">
      <span className="text-[var(--color-muted)]">{label}</span>
      <select
        value={value}
        onChange={(event) => {
          const picked = options.find((option) => String(option) === event.target.value);
          if (picked !== undefined) onChange(picked);
        }}
        className="mt-1 w-full rounded-lg bg-white/8 px-2.5 py-1.5 text-sm ring-1 ring-white/10 outline-none focus:ring-white/40 [&>option]:bg-[#0b0f17]"
      >
        {options.map((option) => (
          <option key={option} value={option}>
            {format(option)}
          </option>
        ))}
      </select>
    </label>
  );
}
