"use client";

import { useCatalog } from "@/lib/api/CatalogProvider";
import type { PrimitiveOut } from "@/lib/api/client";
import { HelpPopover } from "./HelpPopover";
import { Tex } from "./Tex";

interface EquationButtonProps {
  primitives: string[];
  title?: string;
  /**
   * Catalog to read instead of the context. Needed where the context does not reach, such as the
   * labels of the 3D view, which render in a separate React root.
   */
  catalog?: Map<string, PrimitiveOut> | null;
  /** Smaller button for inline labels. */
  compact?: boolean;
}

/** Small "?" button that opens the equations and symbol legends of the given primitives. */
export function EquationButton({ primitives, title, catalog: catalogProp, compact = false }: EquationButtonProps) {
  const contextCatalog = useCatalog();
  const catalog = catalogProp !== undefined ? catalogProp : contextCatalog;
  const entries = catalog ? primitives.flatMap((name) => catalog.get(name) ?? []) : [];

  return (
    <HelpPopover label={`Show equations${title ? ` for ${title}` : ""}`} title={title ?? "Equations"} compact={compact}>
      {catalog === null && <p className="text-[var(--color-muted)]">Loading equations…</p>}
      {catalog !== null && entries.length === 0 && (
        <p className="text-[var(--color-muted)]">Equations are unavailable.</p>
      )}
      {entries.map((entry) => (
        <article key={entry.name}>
          <h3 className="font-mono text-xs text-teal-300">{entry.name}</h3>
          <p className="mt-0.5 text-xs text-[var(--color-muted)]">{entry.summary}</p>
          <div className="my-2 overflow-x-auto">
            <Tex tex={entry.equation} display />
          </div>
          <dl className="grid grid-cols-[auto_1fr] items-baseline gap-x-3 gap-y-1 text-xs">
            {Object.entries(entry.symbols).map(([symbol, description]) => (
              <div key={symbol} className="contents">
                <dt>
                  <Tex tex={symbol} />
                </dt>
                <dd className="text-[var(--color-muted)]">{description}</dd>
              </div>
            ))}
          </dl>
        </article>
      ))}
    </HelpPopover>
  );
}
