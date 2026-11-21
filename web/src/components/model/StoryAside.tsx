"use client";

import type { ReactNode } from "react";
import { TexText } from "@/components/equation/TexText";
import { GlassPanel } from "@/components/glass/GlassPanel";
import type { ModelOut } from "@/lib/api/client";
import type { ModelIndex } from "@/lib/model/index";

const NOTE_KIND: Record<string, string> = { assumption: "Assumption", constraint: "Constraint" };

/** Story mode right panel: the chapter's decision and notes, then the current step's details and the audit pill. */
export function StoryAside({
  model,
  index,
  chapter,
  note,
  onNote,
  details,
  audit,
}: {
  model: ModelOut;
  index: ModelIndex;
  chapter: number;
  note: string | null;
  onNote: (id: string | null) => void;
  details: ReactNode | null;
  audit: ReactNode;
}) {
  const current = model.chapters[chapter];
  return (
    <GlassPanel radius={20}>
      <div className="max-h-[calc(100dvh-8.5rem)] overflow-y-auto rounded-[20px] bg-[#080b12]/60 p-4">
        {current ? (
          <div className="space-y-3">
            <section>
              <h3 className="text-[11px] tracking-wide text-[var(--color-muted)] uppercase">Decide</h3>
              <p className="mt-1 text-xs leading-relaxed">
                <TexText text={current.decide} />
              </p>
            </section>
            {current.notes.length > 0 && (
              <section>
                <h3 className="text-[11px] tracking-wide text-[var(--color-muted)] uppercase">Be aware</h3>
                <div className="mt-1 space-y-1.5">
                  {current.notes.map((id) => {
                    const item = index.notes.get(id);
                    if (!item) return null;
                    const focused = note === id;
                    return (
                      <div key={id}>
                        <button
                          type="button"
                          aria-pressed={focused}
                          onClick={() => onNote(focused ? null : id)}
                          className={`w-full rounded-lg bg-amber-400/10 px-2 py-1 text-left text-xs ${
                            focused ? "ring-1 ring-amber-400" : ""
                          }`}
                        >
                          <span className="text-amber-300">{NOTE_KIND[item.kind] ?? item.kind}</span> · {item.title}
                        </button>
                        {focused && (
                          <p className="mt-1 px-1 text-xs leading-relaxed text-[var(--color-muted)]">
                            <TexText text={item.text} />
                          </p>
                        )}
                      </div>
                    );
                  })}
                </div>
              </section>
            )}
          </div>
        ) : (
          <p className="text-xs text-[var(--color-muted)]">The model has no chapters.</p>
        )}
        <div className="mt-3 border-t border-white/10 pt-3">
          {details !== null ? (
            details
          ) : (
            <p className="text-xs text-[var(--color-muted)]">Press → to walk the chapter step by step.</p>
          )}
        </div>
        <div className="mt-3">{audit}</div>
      </div>
    </GlassPanel>
  );
}
