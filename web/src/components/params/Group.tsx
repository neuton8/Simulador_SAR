import type { ReactNode } from "react";

interface GroupProps {
  title: string;
  /** Control shown at the right of the title, such as a "?" button. */
  help?: ReactNode;
  children: ReactNode;
}

/** Titled group of fields in a parameter panel. */
export function Group({ title, help, children }: GroupProps) {
  const fields = (
    <fieldset className="space-y-3">
      <legend className="mb-1 text-[11px] font-semibold tracking-wider text-[var(--color-muted)] uppercase">
        {title}
      </legend>
      {children}
    </fieldset>
  );
  if (!help) return fields;
  return (
    <div className="relative">
      {/* Outside the fieldset: a legend holds only phrasing content. */}
      <div className="absolute top-0 right-0">{help}</div>
      {fields}
    </div>
  );
}
