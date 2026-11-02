"use client";

import { TexText } from "@/components/equation/TexText";
import type { ModelOut } from "@/lib/api/client";
import type { ModelIndex } from "@/lib/model/index";

const NOTE_KIND: Record<string, string> = { assumption: "Assumption", constraint: "Constraint" };

/** Story mode: the current chapter (what to decide, what it uses, what to be aware of) and the chapter controls. */
export function StoryPanel({
  model,
  index,
  chapter,
  note,
  onChapter,
  onNote,
  onSelect,
}: {
  model: ModelOut;
  index: ModelIndex;
  chapter: number;
  note: string | null;
  onChapter: (i: number) => void;
  onNote: (id: string | null) => void;
  onSelect: (id: string) => void;
}) {
  const current = model.chapters[chapter];
  if (!current) return <p className="text-xs text-[var(--color-muted)]">The model has no chapters.</p>;
  const last = model.chapters.length - 1;
  return (
    <div className="space-y-3">
      <div>
        <p className="text-xs text-[var(--color-muted)]">
          Chapter {chapter + 1} of {model.chapters.length}
        </p>
        <h2 className="text-sm font-semibold">{current.title}</h2>
      </div>
      <div className="flex flex-wrap gap-1.5">
        {model.chapters.map((item, i) => (
          <button
            key={item.id}
            type="button"
            title={item.title}
            aria-label={`Chapter ${i + 1}: ${item.title}`}
            aria-current={i === chapter ? "step" : undefined}
            onClick={() => onChapter(i)}
            className={`h-6 w-6 rounded-full border border-white/15 text-xs transition-colors ${
              i === chapter ? "bg-white/15 text-white" : "text-[var(--color-muted)] hover:text-white"
            }`}
          >
            {i + 1}
          </button>
        ))}
      </div>
      <section>
        <h3 className="text-[11px] tracking-wide text-[var(--color-muted)] uppercase">Decide</h3>
        <p className="mt-1 text-xs leading-relaxed">
          <TexText text={current.decide} />
        </p>
      </section>
      <section>
        <h3 className="text-[11px] tracking-wide text-[var(--color-muted)] uppercase">Uses</h3>
        <div className="mt-1 flex flex-wrap gap-1.5">
          {current.nodes.map((id) => {
            const node = index.nodes.get(id);
            if (!node) return null;
            return (
              <button
                key={id}
                type="button"
                onClick={() => onSelect(id)}
                className="rounded-full border border-white/15 px-2 py-0.5 text-[11px] transition-colors hover:border-white/40"
              >
                {node.title}
              </button>
            );
          })}
        </div>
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
      <div className="flex items-center gap-2 pt-1">
        <button
          type="button"
          disabled={chapter <= 0}
          onClick={() => onChapter(chapter - 1)}
          className="rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]"
        >
          Prev
        </button>
        <button
          type="button"
          disabled={chapter >= last}
          onClick={() => onChapter(chapter + 1)}
          className="rounded-full border border-white/15 px-3 py-1 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]"
        >
          Next
        </button>
        <span className="ml-auto text-[11px] text-[var(--color-muted)]">← → change chapter</span>
      </div>
    </div>
  );
}
