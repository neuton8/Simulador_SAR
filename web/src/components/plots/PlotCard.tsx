import type { ReactNode } from "react";
import { EquationButton } from "@/components/equation/EquationButton";
import { SaveButton } from "./SaveButton";

interface PlotCardProps {
  title: string;
  subtitle?: string;
  /** Names of the catalog primitives behind this card; they feed the "?" popover. */
  primitives: string[];
  children: ReactNode;
  className?: string;
  /** Shows a "Save as PNG" button that calls it. */
  onSave?: () => Promise<void>;
}

/** Opaque card for plots and tables: image contrast must never depend on the glass effect. */
export function PlotCard({ title, subtitle, primitives, children, className = "", onSave }: PlotCardProps) {
  return (
    <section
      className={`relative rounded-2xl border border-white/10 bg-[var(--color-canvas)] p-4 ${className}`}
    >
      <header className="mb-2 flex items-start justify-between gap-3">
        <div>
          <h2 className="text-sm font-semibold">{title}</h2>
          {subtitle && <p className="text-xs text-[var(--color-muted)]">{subtitle}</p>}
        </div>
        <div className="flex items-center gap-1.5">
          {onSave && <SaveButton onSave={onSave} label={`Save ${title} as PNG`} />}
          <EquationButton primitives={primitives} title={title} />
        </div>
      </header>
      {children}
    </section>
  );
}
