"use client";

import { useState } from "react";
import type { ModelOut, PrimitiveOut } from "@/lib/api/client";
import { sameOptions, type ActiveBranches } from "@/lib/model/branches";
import { BranchBadge, NoteBadge, REVIEW_LABEL, ReviewDot } from "./Badges";

const OPEN_KEY = "sar-sim:model-legend-open";

function readOpen(): boolean {
  try {
    return localStorage.getItem(OPEN_KEY) !== "0";
  } catch {
    return true;
  }
}

function writeOpen(open: boolean) {
  try {
    localStorage.setItem(OPEN_KEY, open ? "1" : "0");
  } catch {
    // Storage can be blocked; the choice lasts for this page load only.
  }
}

const TOGGLE = "flex w-full items-center justify-between text-left text-xs text-[var(--color-muted)] hover:text-white";

function NameList({ names, catalog }: { names: string[]; catalog: Map<string, PrimitiveOut> | null }) {
  return (
    <ul className="max-h-28 space-y-0.5 overflow-y-auto pl-1">
      {names.map((name) => (
        <li key={name} title={catalog?.get(name)?.summary} className="font-mono text-[11px] text-teal-300">
          {name}
        </li>
      ))}
    </ul>
  );
}

/** Branch options (view only), the key to the node look, the model counts and the primitives outside the model. */
export function LegendCard({
  model,
  active,
  base,
  onOption,
  onReset,
  catalog,
  allEdges,
  onAllEdges,
  showAllEdges = true,
}: {
  model: ModelOut;
  active: ActiveBranches;
  base: ActiveBranches;
  onOption: (branch: string, option: string) => void;
  onReset: () => void;
  catalog: Map<string, PrimitiveOut> | null;
  allEdges: boolean;
  onAllEdges: (on: boolean) => void;
  showAllEdges?: boolean;
}) {
  const [open, setOpen] = useState(readOpen);
  const [listed, setListed] = useState<ReadonlySet<"unplaced" | "unused">>(new Set());
  const changed = model.branches.some((branch) => !sameOptions(active[branch.id], base[branch.id]));
  const reviewed = model.nodes.filter((n) => n.review.status !== "unreviewed").length;
  const issues = model.nodes.filter((n) => n.review.status === "issue").length;

  const toggle = () => {
    writeOpen(!open);
    setOpen(!open);
  };
  const toggleList = (which: "unplaced" | "unused") => {
    const next = new Set(listed);
    if (!next.delete(which)) next.add(which);
    setListed(next);
  };

  return (
    <div className="space-y-2.5 text-xs">
      <button type="button" aria-expanded={open} onClick={toggle} className={`${TOGGLE} font-semibold text-white`}>
        Legend <span aria-hidden>{open ? "▾" : "▸"}</span>
      </button>
      {open && (
        <div className="max-h-[34vh] space-y-3 overflow-y-auto pr-1">
          {showAllEdges && (
            <section className="flex items-center justify-between">
              <h3 className="text-[11px] tracking-wide text-[var(--color-muted)] uppercase">Edges</h3>
              <button
                type="button"
                aria-pressed={allEdges}
                onClick={() => onAllEdges(!allEdges)}
                className={`rounded-full border border-white/15 px-2 py-0.5 text-[11px] transition-colors ${
                  allEdges ? "bg-white/15 text-white" : "text-[var(--color-muted)] hover:text-white"
                }`}
              >
                All edges
              </button>
            </section>
          )}
          <section className="space-y-1.5">
            <div className="flex items-center justify-between">
              <h3 className="text-[11px] tracking-wide text-[var(--color-muted)] uppercase">Branches</h3>
              <button
                type="button"
                disabled={!changed}
                onClick={onReset}
                className="rounded-full border border-white/15 px-2 py-0.5 text-[11px] text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]"
              >
                Reset to scenario
              </button>
            </div>
            {model.branches.map((branch) => (
              <div key={branch.id} className="space-y-1">
                <p>
                  {branch.title}
                  {!sameOptions(active[branch.id], base[branch.id]) && <span className="ml-1.5 text-sky-300">view only</span>}
                </p>
                <div className="flex flex-wrap gap-1">
                  {branch.options.map((option) => {
                    const on = active[branch.id]?.includes(option.id) ?? true;
                    return (
                      <button
                        key={option.id}
                        type="button"
                        aria-pressed={on}
                        onClick={() => onOption(branch.id, option.id)}
                        className={`rounded-full border border-white/15 px-2 py-0.5 text-[11px] transition-colors ${
                          on ? "bg-white/15 text-white" : "text-[var(--color-muted)] hover:text-white"
                        }`}
                      >
                        {option.title}
                      </button>
                    );
                  })}
                </div>
              </div>
            ))}
          </section>
          <section className="space-y-1">
            <h3 className="text-[11px] tracking-wide text-[var(--color-muted)] uppercase">Key</h3>
            {(["unreviewed", "ok", "issue"] as const).map((status) => (
              <p key={status} className="flex items-center gap-2">
                <ReviewDot status={status} /> {REVIEW_LABEL[status]}
              </p>
            ))}
            <p className="flex items-center gap-2">
              <NoteBadge count={1} /> notes (assumptions, constraints)
            </p>
            <p className="flex items-center gap-2">
              <BranchBadge title="Option" /> branch option
            </p>
            <p className="flex items-center gap-2">
              <span className="h-3 w-6 rounded border border-dashed border-white/40" /> inactive option
            </p>
            <p className="flex items-center gap-2">
              <span className="h-1 w-6 rounded bg-teal-400" />
              <span className="h-1 w-6 rounded bg-violet-400" /> upstream / downstream (Explore)
            </p>
            <p className="text-[var(--color-muted)]">
              Wires show on hover, on selection and in Story; the chips on a card are the inputs it uses.
            </p>
          </section>
          <p className="text-[var(--color-muted)]">
            {model.nodes.length} nodes · {model.edges.length} edges · {reviewed}/{model.nodes.length} reviewed ·{" "}
            {issues} issues
          </p>
          <section className="space-y-1">
            <button type="button" onClick={() => toggleList("unplaced")} className={TOGGLE}>
              Not yet placed ({model.unplaced.length}) <span aria-hidden>{listed.has("unplaced") ? "▾" : "▸"}</span>
            </button>
            {listed.has("unplaced") && <NameList names={model.unplaced} catalog={catalog} />}
            <button type="button" onClick={() => toggleList("unused")} className={TOGGLE}>
              Not used by any stage ({model.unused.length}) <span aria-hidden>{listed.has("unused") ? "▾" : "▸"}</span>
            </button>
            {listed.has("unused") && <NameList names={model.unused} catalog={catalog} />}
          </section>
        </div>
      )}
    </div>
  );
}
