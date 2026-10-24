import type { ReactNode } from "react";

/** Titled group of fields in a parameter panel. */
export function Group({ title, children }: { title: string; children: ReactNode }) {
  return (
    <fieldset className="space-y-3">
      <legend className="mb-1 text-[11px] font-semibold tracking-wider text-[var(--color-muted)] uppercase">
        {title}
      </legend>
      {children}
    </fieldset>
  );
}
