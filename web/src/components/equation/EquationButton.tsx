"use client";

import { useEffect, useRef, useState } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { useCatalog } from "@/lib/api/CatalogProvider";
import { Tex } from "./Tex";

interface EquationButtonProps {
  primitives: string[];
  title?: string;
}

/** Small "?" button that opens the equations and symbol legends of the given primitives. */
export function EquationButton({ primitives, title }: EquationButtonProps) {
  const [open, setOpen] = useState(false);
  const catalog = useCatalog();
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    const onDown = (event: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onDown);
    };
  }, [open]);

  const entries = catalog ? primitives.flatMap((name) => catalog.get(name) ?? []) : [];

  return (
    <div ref={rootRef} className="relative z-30">
      <button
        type="button"
        aria-label={`Show equations${title ? ` for ${title}` : ""}`}
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
        className="flex h-6 w-6 items-center justify-center rounded-full border border-white/20 text-xs font-semibold text-[var(--color-muted)] transition-colors hover:border-white/50 hover:text-white"
      >
        ?
      </button>
      {open && (
        <div className="absolute top-8 right-0 w-[28rem] max-w-[85vw]">
          <GlassPanel radius={20}>
            <div className="max-h-[60vh] space-y-5 overflow-auto rounded-[20px] bg-[#080b12]/92 p-4 text-sm backdrop-blur-md">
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
            </div>
          </GlassPanel>
        </div>
      )}
    </div>
  );
}
