"use client";

import Link from "next/link";
import { useMemo } from "react";
import { useCatalog, useModelCatalog } from "@/lib/api/CatalogProvider";
import type { PrimitiveOut } from "@/lib/api/client";
import { indexModel } from "@/lib/model/index";
import { modelUrl } from "@/lib/model/urlState";
import { HelpPopover } from "./HelpPopover";
import { PrimitiveEquation } from "./PrimitiveEquation";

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
  const model = useModelCatalog();
  const index = useMemo(() => (model ? indexModel(model) : null), [model]);
  const entries = catalog ? primitives.flatMap((name) => catalog.get(name) ?? []) : [];

  return (
    <HelpPopover label={`Show equations${title ? ` for ${title}` : ""}`} title={title ?? "Equations"} compact={compact}>
      {catalog === null && <p className="text-[var(--color-muted)]">Loading equations…</p>}
      {catalog !== null && entries.length === 0 && (
        <p className="text-[var(--color-muted)]">Equations are unavailable.</p>
      )}
      {entries.map((entry) => {
        const nodeId = index?.primitiveNode.get(entry.name);
        return (
          <article key={entry.name}>
            <div className="flex items-baseline justify-between gap-3">
              <h3 className="font-mono text-xs text-teal-300">{entry.name}</h3>
              {model && nodeId && (
                <Link
                  href={modelUrl({ mode: "explore", chapter: model.chapters[0]?.id ?? "", node: nodeId })}
                  className="text-[11px] text-sky-300 hover:underline"
                >
                  Show in model
                </Link>
              )}
            </div>
            <PrimitiveEquation entry={entry} />
          </article>
        );
      })}
    </HelpPopover>
  );
}
