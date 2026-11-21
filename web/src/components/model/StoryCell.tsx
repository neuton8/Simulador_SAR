"use client";

import { Tex } from "@/components/equation/Tex";
import { TexText } from "@/components/equation/TexText";
import type { CellLink, NotebookCell } from "@/lib/model/notebook";
import { BranchBadge, NoteBadge, ReviewDot } from "./Badges";

export interface StoryCellProps {
  cell: NotebookCell;
  equation: string;
  current: boolean;
  /** "source" feeds the current cell (teal bar), "consumer" is fed by it (violet bar). */
  mark: "none" | "source" | "consumer";
  branch: string | null;
  inactive: boolean;
  note: boolean;
  inputInactive: (id: string) => boolean;
  onSelect: () => void;
  onCell: (id: string) => void;
  onChapter: (chapter: number) => void;
  onInput: (id: string) => void;
}

function LinkGroup({
  label,
  links,
  onCell,
  onChapter,
}: {
  label: string;
  links: CellLink[];
  onCell: (id: string) => void;
  onChapter: (chapter: number) => void;
}) {
  if (links.length === 0) return null;
  return (
    <div className="flex flex-wrap items-center gap-1.5">
      <span className="text-[10px] tracking-wide text-[var(--color-muted)] uppercase">{label}</span>
      {links.map((link) => (
        <button
          key={link.kind === "cell" ? `cell:${link.id}` : `chapter:${link.chapter}`}
          type="button"
          title={link.title}
          onClick={(event) => {
            event.stopPropagation();
            if (link.kind === "cell") onCell(link.id);
            else onChapter(link.chapter);
          }}
          className="flex items-center gap-1 rounded-full border border-white/20 px-2 py-0.5 text-[11px] text-sky-200 transition-colors hover:border-white/50"
        >
          <span>{link.kind === "cell" ? `${link.step + 1} · ${link.title}` : `Ch ${link.chapter + 1}`}</span>
          <span className="text-[var(--color-muted)]">
            <Tex tex={link.quantities.join(", ")} />
          </span>
        </button>
      ))}
    </div>
  );
}

/** One notebook cell: step number, title, badges, its equation at full size, its role, then the inputs it uses and the cells or chapters feeding it and fed by it. */
export function StoryCell({
  cell,
  equation,
  current,
  mark,
  branch,
  inactive,
  note,
  inputInactive,
  onSelect,
  onCell,
  onChapter,
  onInput,
}: StoryCellProps) {
  const { node } = cell;
  const look = [
    current ? "ring-2 ring-sky-400" : note ? "ring-2 ring-amber-400" : "",
    mark === "source" ? "border-l-4 border-l-teal-400" : mark === "consumer" ? "border-l-4 border-l-violet-400" : "",
    inactive ? "border-dashed opacity-50" : "",
  ].join(" ");
  return (
    <section
      id={`cell-${cell.id}`}
      onClick={onSelect}
      className={`scroll-mt-24 cursor-pointer rounded-xl border border-white/10 bg-[#101622] p-4 ${look}`}
    >
      <div className="flex items-center gap-2">
        <span className="text-xs text-[var(--color-muted)]">{cell.step + 1}</span>
        <span className="font-semibold">{node.title}</span>
        <span className="ml-auto flex shrink-0 items-center gap-1.5">
          {node.kind === "step" && <span className="text-[10px] text-sky-300">step</span>}
          {branch && <BranchBadge title={branch} />}
          <NoteBadge count={node.notes.length} />
          <ReviewDot status={node.review.status} />
        </span>
      </div>
      <div className="overflow-x-auto py-2" style={{ fontSize: "1.25rem" }}>
        <Tex tex={equation} display />
      </div>
      {node.role && (
        <div className="text-xs text-[var(--color-muted)]">
          <TexText text={node.role} />
        </div>
      )}
      <div className="mt-2 flex flex-col gap-1.5">
        {cell.uses.length > 0 && (
          <div className="flex flex-wrap items-center gap-1.5">
            <span className="text-[10px] tracking-wide text-[var(--color-muted)] uppercase">uses</span>
            {cell.uses.map((chip) => (
              <button
                key={chip.id}
                type="button"
                title={chip.title}
                onClick={(event) => {
                  event.stopPropagation();
                  onInput(chip.id);
                }}
                className={`flex h-[22px] shrink-0 items-center rounded-full border px-2 text-xs text-sky-200 transition-colors hover:border-white/50 ${
                  inputInactive(chip.id) ? "border-dashed border-white/20 opacity-60" : "border-white/20"
                }`}
              >
                <Tex tex={chip.tex} />
              </button>
            ))}
          </div>
        )}
        <LinkGroup label="fed by" links={cell.fedBy} onCell={onCell} onChapter={onChapter} />
        <LinkGroup label="feeds" links={cell.feeds} onCell={onCell} onChapter={onChapter} />
      </div>
    </section>
  );
}
