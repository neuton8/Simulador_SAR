"use client";

import { useState, type ReactNode } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { pillLinkClass } from "@/components/glass/NavPill";
import type { ModelOut } from "@/lib/api/client";
import type { ModelMode } from "@/lib/model/urlState";

const ARROW =
  "rounded-full border border-white/15 px-2.5 py-1 text-sm text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]";

function dotClass(i: number, chapter: number): string {
  if (i === chapter) return "bg-sky-400";
  return i < chapter ? "bg-white/50" : "border border-white/30";
}

/** Story mode top bar: the chapter path (dots, arrows, dropdown), the mode toggle and the Key popover. */
export function StoryBar({
  model,
  chapter,
  step,
  steps,
  onChapter,
  onMode,
  legend,
}: {
  model: ModelOut;
  chapter: number;
  step: number | null;
  steps: number;
  onChapter: (i: number) => void;
  onMode: (mode: ModelMode) => void;
  legend: ReactNode;
}) {
  const [keyOpen, setKeyOpen] = useState(false);
  const count = model.chapters.length;
  const current = model.chapters[chapter];
  return (
    <div className="relative">
      <GlassPanel radius={20}>
        <div className="flex h-12 items-center gap-3 px-4 text-xs">
          <button type="button" aria-label="Previous chapter" disabled={chapter <= 0} onClick={() => onChapter(chapter - 1)} className={ARROW}>
            ‹
          </button>
          <p className="whitespace-nowrap">
            Chapter {chapter + 1} of {count} · <span className="font-semibold">{current?.title ?? ""}</span>
          </p>
          <span className="whitespace-nowrap text-[var(--color-muted)]">
            {step !== null ? `step ${step + 1} / ${steps}` : "overview"}
          </span>
          <button
            type="button"
            aria-label="Next chapter"
            disabled={chapter >= count - 1}
            onClick={() => onChapter(chapter + 1)}
            className={ARROW}
          >
            ›
          </button>
          <div className="flex items-center gap-1.5" role="group" aria-label="Chapter path">
            {model.chapters.map((item, i) => (
              <button
                key={item.id}
                type="button"
                title={item.title}
                aria-label={`Chapter ${i + 1}: ${item.title}`}
                aria-current={i === chapter ? "step" : undefined}
                onClick={() => onChapter(i)}
                className={`h-2.5 w-2.5 shrink-0 rounded-full transition-colors hover:ring-1 hover:ring-white/60 ${dotClass(i, chapter)}`}
              />
            ))}
          </div>
          <select
            aria-label="Chapter"
            value={chapter}
            onChange={(event) => onChapter(Number(event.target.value))}
            className="max-w-[14rem] min-w-0 rounded-full border border-white/15 bg-[#080b12]/60 px-2 py-1 text-xs text-white"
          >
            {model.chapters.map((item, i) => (
              <option key={item.id} value={i}>
                {i + 1} · {item.title}
              </option>
            ))}
          </select>
          <div className="ml-auto flex items-center gap-1" role="group" aria-label="Mode">
            {(["story", "explore"] as const).map((mode) => (
              <button key={mode} type="button" aria-pressed={mode === "story"} onClick={() => onMode(mode)} className={pillLinkClass(mode === "story")}>
                {mode === "story" ? "Story" : "Explore"}
              </button>
            ))}
          </div>
          <button
            type="button"
            aria-expanded={keyOpen}
            onClick={() => setKeyOpen(!keyOpen)}
            className={`rounded-full border border-white/15 px-3 py-1 text-xs transition-colors hover:border-white/40 hover:text-white ${
              keyOpen ? "bg-white/15 text-white" : "text-[var(--color-muted)]"
            }`}
          >
            Key
          </button>
        </div>
      </GlassPanel>
      {keyOpen && (
        <div className="absolute top-full right-0 z-20 mt-2 w-[22rem]">
          <GlassPanel radius={20}>
            <div className="p-3">{legend}</div>
          </GlassPanel>
        </div>
      )}
    </div>
  );
}
