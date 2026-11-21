"use client";

import { useEffect, useMemo, type ReactNode } from "react";
import type { ModelNodeOut, ModelOut, PrimitiveOut, StageOut } from "@/lib/api/client";
import { allActive, isActive, type ActiveBranches } from "@/lib/model/branches";
import { chapterGraph } from "@/lib/model/chapterGraph";
import type { ModelIndex } from "@/lib/model/index";
import { notebookCells } from "@/lib/model/notebook";
import { nextStep, topoOrder } from "@/lib/model/storySteps";
import type { ModelMode } from "@/lib/model/urlState";
import { AuditGuide } from "./AuditGuide";
import { DetailsPanel } from "./DetailsPanel";
import { StoryAside } from "./StoryAside";
import { StoryBar } from "./StoryBar";
import { StoryNotebook } from "./StoryNotebook";

export interface StoryViewProps {
  model: ModelOut;
  index: ModelIndex;
  chapter: number;
  nodeId: string | null;
  active: ActiveBranches;
  base: ActiveBranches;
  catalog: Map<string, PrimitiveOut> | null;
  stages: Map<string, StageOut> | null;
  note: string | null;
  onNote: (id: string | null) => void;
  navigate: (next: { mode?: ModelMode; chapter?: string; node?: string | null }, replace?: boolean) => void;
  legend: ReactNode;
}

/** The equation of a node: a primitive's, or a stage step's; inputs have none. */
function equationOf(
  node: ModelNodeOut,
  catalog: Map<string, PrimitiveOut>,
  stages: Map<string, StageOut>,
): string {
  if (node.kind === "primitive") return (node.primitive ? catalog.get(node.primitive)?.equation : undefined) ?? "";
  if (node.kind === "step") {
    return (node.stage ? stages.get(node.stage)?.steps.find((s) => s.title === node.step)?.equation : undefined) ?? "";
  }
  return "";
}

/** Story mode: one chapter as a notebook of cells, stepped with the arrow keys, with the top bar and the right panel. */
export function StoryView({
  model,
  index,
  chapter,
  nodeId,
  active,
  catalog,
  stages,
  note,
  onNote,
  navigate,
  legend,
}: StoryViewProps) {
  const chapterId = model.chapters[chapter].id;

  const equations = useMemo(() => {
    if (catalog === null || stages === null) return null;
    return new Map(model.nodes.map((node) => [node.id, equationOf(node, catalog, stages)]));
  }, [model, catalog, stages]);
  const graph = useMemo(() => chapterGraph(model, index, chapterId), [model, index, chapterId]);
  const cells = useMemo(() => notebookCells(model, index, graph), [model, index, graph]);
  const order = useMemo(() => cells.map((cell) => cell.id), [cells]);
  const step = nodeId !== null && order.includes(nodeId) ? order.indexOf(nodeId) : null;
  const current = step !== null ? nodeId : null;

  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      const origin = event.target;
      const typing =
        origin instanceof HTMLElement &&
        (["INPUT", "SELECT", "TEXTAREA"].includes(origin.tagName) || origin.isContentEditable);
      if (typing || event.altKey || event.ctrlKey || event.metaKey) return;
      const dir = event.key === "ArrowRight" ? 1 : event.key === "ArrowLeft" ? -1 : 0;
      if (dir === 0) return;
      event.preventDefault();
      const counts = model.chapters.map((c, i) =>
        i === chapter ? order.length : c.nodes.filter((id) => index.nodes.get(id)?.kind !== "input").length,
      );
      const next = nextStep({ chapter, step }, dir, counts);
      if (next.chapter === chapter) {
        if (next.step === step) return;
        navigate({ node: next.step === null ? null : (order[next.step] ?? null) });
        return;
      }
      const target = model.chapters[next.chapter].id;
      if (next.step === null) {
        navigate({ chapter: target, node: null });
        return;
      }
      const targetOrder = topoOrder(chapterGraph(model, index, target));
      navigate({ chapter: target, node: targetOrder[next.step] ?? null });
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [model, index, chapter, order, step, navigate]);

  const marks = useMemo(() => {
    const out = new Map<string, "source" | "consumer">();
    const cell = cells.find((c) => c.id === current);
    if (!cell) return out;
    for (const link of cell.fedBy) if (link.kind === "cell") out.set(link.id, "source");
    for (const link of cell.feeds) if (link.kind === "cell") out.set(link.id, "consumer");
    return out;
  }, [cells, current]);

  const branchOf = (node: ModelNodeOut): string | null => {
    if (!node.branch) return null;
    const branch = model.branches.find((b) => b.id === node.branch?.branch);
    return branch?.options.find((o) => o.id === node.branch?.option)?.title ?? null;
  };
  const inputInactive = (cellId: string, inputId: string): boolean => {
    const edgeActive = model.edges.some(
      (e) => e.source === inputId && e.target === cellId && allActive(e.branches, active),
    );
    const source = index.nodes.get(inputId);
    return !edgeActive || (source ? !isActive(source.branch, active) : false);
  };

  const members = useMemo(() => new Set(model.chapters[chapter].nodes), [model, chapter]);
  const usedInputs = useMemo(() => new Set([...graph.inputs.values()].flatMap((list) => list.map((input) => input.id))), [graph]);
  const selected =
    nodeId !== null && (members.has(nodeId) || usedInputs.has(nodeId)) ? index.nodes.get(nodeId) : undefined;

  const goChapter = (i: number) => {
    const target = model.chapters[i];
    if (target) navigate({ chapter: target.id, node: null });
  };

  return (
    <div className="relative h-full w-full">
      <div className="absolute top-0 bottom-0 left-0 right-[25rem]">
        <StoryNotebook
          cells={cells}
          equations={equations}
          entry={graph.entry}
          exit={graph.exit}
          model={model}
          chapterKey={chapterId}
          currentId={current}
          marks={marks}
          branchOf={branchOf}
          inactiveOf={(node) => !isActive(node.branch, active)}
          noteOf={(node) => note !== null && node.notes.includes(note)}
          inputInactive={inputInactive}
          onSelect={(id) => navigate({ node: id })}
          onChapter={goChapter}
          onInput={(id) => navigate({ node: id })}
        />
      </div>
      <div className="absolute top-3 left-3 right-[26rem] z-10">
        <StoryBar
          model={model}
          chapter={chapter}
          step={step}
          steps={order.length}
          onChapter={goChapter}
          onMode={(mode) => navigate({ mode })}
          legend={legend}
        />
      </div>
      <div className="absolute top-3 right-3 bottom-3 z-10 w-[24rem]">
        <StoryAside
          model={model}
          index={index}
          chapter={chapter}
          note={note}
          onNote={onNote}
          details={
            selected ? (
              <DetailsPanel
                node={selected}
                model={model}
                index={index}
                active={active}
                catalog={catalog}
                stages={stages}
                onSelect={(id) => {
                  // A neighbour outside this chapter opens its first chapter at that node.
                  const home = graph.nodes.some((n) => n.id === id) ? undefined : index.chapterOf.get(id);
                  navigate(home === undefined ? { node: id } : { chapter: model.chapters[home].id, node: id });
                }}
                onClose={() => navigate({ node: null })}
              />
            ) : null
          }
          audit={<AuditGuide node={selected} catalog={catalog} stages={stages} />}
        />
      </div>
    </div>
  );
}
