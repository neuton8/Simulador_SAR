"use client";

import { useEffect, useRef } from "react";
import { Tex } from "@/components/equation/Tex";
import type { ModelNodeOut, ModelOut } from "@/lib/api/client";
import type { Chip } from "@/lib/model/chapterGraph";
import type { NotebookCell } from "@/lib/model/notebook";
import { StoryCell } from "./StoryCell";

export interface StoryNotebookProps {
  cells: NotebookCell[];
  equations: Map<string, string> | null;
  entry: Chip[];
  exit: Chip[];
  model: ModelOut;
  /** Changes with the chapter; the page scrolls back to the top. */
  chapterKey: string;
  currentId: string | null;
  marks: Map<string, "source" | "consumer">;
  branchOf: (node: ModelNodeOut) => string | null;
  inactiveOf: (node: ModelNodeOut) => boolean;
  noteOf: (node: ModelNodeOut) => boolean;
  inputInactive: (cellId: string, inputId: string) => boolean;
  onSelect: (id: string) => void;
  onChapter: (chapter: number) => void;
  onInput: (id: string) => void;
}

/** A chapter as a scrolling column of cells: the chapters it comes from on top, the cells in dataflow order, the chapters it is used in at the bottom. */
export function StoryNotebook({
  cells,
  equations,
  entry,
  exit,
  model,
  chapterKey,
  currentId,
  marks,
  branchOf,
  inactiveOf,
  noteOf,
  inputInactive,
  onSelect,
  onChapter,
  onInput,
}: StoryNotebookProps) {
  const container = useRef<HTMLDivElement>(null);

  useEffect(() => {
    container.current?.scrollTo({ top: 0 });
  }, [chapterKey]);

  useEffect(() => {
    if (currentId !== null) {
      document.getElementById(`cell-${currentId}`)?.scrollIntoView({ block: "center", behavior: "smooth" });
    }
  }, [currentId, chapterKey]);

  const later = exit[0]?.chapters ?? [];
  return (
    <div ref={container} className="h-full overflow-y-auto px-6 pt-20 pb-24">
      <div className="mx-auto max-w-4xl space-y-3">
        {entry.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[10px] tracking-wide text-[var(--color-muted)] uppercase">Comes from</span>
            {entry.map((chip) => (
              <button
                key={chip.id}
                type="button"
                title={chip.title}
                onClick={() => {
                  if (chip.chapter !== null) onChapter(chip.chapter);
                }}
                className="flex items-center gap-1 rounded-full border border-dashed border-white/30 px-2.5 py-0.5 text-xs text-sky-200 transition-colors hover:border-white/60"
              >
                <span>{chip.title}</span>
                <span className="text-[var(--color-muted)]">
                  <Tex tex={chip.quantities.join(", ")} />
                </span>
              </button>
            ))}
          </div>
        )}
        {cells.map((cell) => (
          <StoryCell
            key={cell.id}
            cell={cell}
            equation={equations?.get(cell.id) ?? ""}
            current={cell.id === currentId}
            mark={marks.get(cell.id) ?? "none"}
            branch={branchOf(cell.node)}
            inactive={inactiveOf(cell.node)}
            note={noteOf(cell.node)}
            inputInactive={(inputId) => inputInactive(cell.id, inputId)}
            onSelect={() => onSelect(cell.id)}
            onCell={onSelect}
            onChapter={onChapter}
            onInput={onInput}
          />
        ))}
        {later.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[10px] tracking-wide text-[var(--color-muted)] uppercase">Used later in</span>
            {later.map((i) => (
              <button
                key={i}
                type="button"
                title={model.chapters[i].title}
                onClick={() => onChapter(i)}
                className="rounded-full border border-dashed border-white/30 px-2.5 py-0.5 text-xs text-sky-200 transition-colors hover:border-white/60"
              >
                {`Ch ${i + 1} · ${model.chapters[i].title}`}
              </button>
            ))}
          </div>
        )}
      </div>
    </div>
  );
}
