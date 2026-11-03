"use client";

import Link from "next/link";
import { ROUND_BUTTON } from "@/components/glass/GlassDialog";
import { PrimitiveEquation } from "@/components/equation/PrimitiveEquation";
import { Tex } from "@/components/equation/Tex";
import { TexText } from "@/components/equation/TexText";
import type { ModelEdgeOut, ModelNodeKind, ModelNodeOut, ModelOut, PrimitiveOut, StageOut } from "@/lib/api/client";
import { allActive, isActive, type ActiveBranches } from "@/lib/model/branches";
import type { ModelIndex } from "@/lib/model/index";
import { REVIEW_LABEL, ReviewDot } from "./Badges";
import { CodeBlock } from "./CodeBlock";
import { TryEquation } from "./TryEquation";

const KIND_LABEL: Record<ModelNodeKind, string> = { input: "Input", primitive: "Equation", step: "Stage step" };
const NOTE_KIND: Record<string, string> = { assumption: "Assumption", constraint: "Constraint" };
const WORKSPACE: Record<string, string> = {
  Signal: "/signal",
  Antenna: "/antenna",
  Scene: "/scene",
  "Link budget": "/scene",
  "Raw data block": "/processing",
  "Processing blocks": "/processing",
};
const HEADING = "text-[11px] tracking-wide text-[var(--color-muted)] uppercase";

function CodeLine({ source }: { source: string }) {
  return (
    <div className="mt-2 space-y-1">
      <p className="text-[var(--color-muted)]">Code</p>
      <CodeBlock code={source} />
    </div>
  );
}

function Neighbours({
  title,
  edges,
  end,
  index,
  active,
  onSelect,
}: {
  title: string;
  edges: ModelEdgeOut[];
  end: "source" | "target";
  index: ModelIndex;
  active: ActiveBranches;
  onSelect: (id: string) => void;
}) {
  const rank = (id: string) => {
    const node = index.nodes.get(id);
    return [index.laneIndex.get(node?.lane ?? "") ?? 0, node?.order ?? 0] as const;
  };
  const sorted = [...edges].sort((a, b) => {
    const [laneA, orderA] = rank(a[end]);
    const [laneB, orderB] = rank(b[end]);
    return laneA - laneB || orderA - orderB;
  });
  return (
    <section className="space-y-1">
      <h3 className={HEADING}>{title}</h3>
      {sorted.length === 0 && <p className="text-xs text-[var(--color-muted)]">None.</p>}
      <ul className="space-y-1">
        {sorted.map((edge) => {
          const other = index.nodes.get(edge[end]);
          return (
            <li
              key={`${edge.source}->${edge.target}:${edge.quantity}`}
              className={`flex items-center gap-2 text-xs ${allActive(edge.branches, active) ? "" : "text-[var(--color-muted)]"}`}
            >
              <Tex tex={edge.quantity} />
              <span aria-hidden>{end === "source" ? "←" : "→"}</span>
              <button
                type="button"
                onClick={() => onSelect(edge[end])}
                className="truncate text-left text-sky-300 hover:underline"
              >
                {other?.title ?? edge[end]}
              </button>
            </li>
          );
        })}
      </ul>
    </section>
  );
}

/** Everything the model knows about one node: role, equation, symbols, notes, review and its neighbours. */
export function DetailsPanel({
  node,
  model,
  index,
  active,
  catalog,
  stages,
  onSelect,
  onClose,
}: {
  node: ModelNodeOut;
  model: ModelOut;
  index: ModelIndex;
  active: ActiveBranches;
  catalog: Map<string, PrimitiveOut> | null;
  stages: Map<string, StageOut> | null;
  onSelect: (id: string) => void;
  onClose: () => void;
}) {
  const lane = model.lanes.find((l) => l.id === node.lane);
  const branch = node.branch ? model.branches.find((b) => b.id === node.branch?.branch) : undefined;
  const option = branch?.options.find((o) => o.id === node.branch?.option);
  const branchActive = isActive(node.branch, active);
  const primitive = node.kind === "primitive" && node.primitive ? catalog?.get(node.primitive) : undefined;
  const stage = node.stage ? stages?.get(node.stage) : undefined;
  const step = node.kind === "step" ? stage?.steps.find((s) => s.title === node.step) : undefined;
  const param = node.kind === "input" ? stage?.params.find((p) => p.name === node.param) : undefined;
  const workspace = node.group ? WORKSPACE[node.group] : undefined;
  return (
    <div className="space-y-4 text-xs">
      <header className="space-y-1">
        <div className="flex items-start justify-between gap-3">
          <h2 className="text-sm font-semibold">{node.title}</h2>
          <button type="button" aria-label="Close details" onClick={onClose} className={`${ROUND_BUTTON} h-6 w-6 text-sm`}>
            ✕
          </button>
        </div>
        <p className="text-[var(--color-muted)]">
          {KIND_LABEL[node.kind]} · {lane?.title ?? node.lane}
        </p>
        {branch && option && (
          <p>
            <span className="text-[var(--color-muted)]">
              {branch.title}: {option.title}
            </span>{" "}
            {branchActive ? (
              <span className="text-teal-300">active</span>
            ) : (
              <span className="text-[var(--color-muted)]">inactive in this view</span>
            )}
          </p>
        )}
      </header>
      <p className="leading-relaxed">
        <TexText text={node.role} />
      </p>
      {node.kind === "primitive" && (
        <section>
          <p className="font-mono text-xs text-teal-300">{node.primitive}</p>
          {stage && <p className="text-[var(--color-muted)]">Use in {stage.title}</p>}
          {primitive ? (
            <PrimitiveEquation entry={primitive} />
          ) : (
            <p className="mt-1 text-[var(--color-muted)]">The equation is unavailable.</p>
          )}
          {primitive?.reference && <p className="mt-2 text-[var(--color-muted)]">Source: {primitive.reference}</p>}
          {primitive && <CodeLine source={primitive.source} />}
          {primitive && <TryEquation key={node.id} primitive={primitive} title={node.title} />}
        </section>
      )}
      {node.kind === "step" && (
        <section className="space-y-2">
          <p className="text-[var(--color-muted)]">Step of {stage?.title ?? node.stage}</p>
          {step ? (
            <>
              <p className="leading-relaxed">
                <TexText text={step.text} />
              </p>
              <div className="overflow-x-auto">
                <Tex tex={step.equation} display />
              </div>
              {step.reference && <p className="text-[var(--color-muted)]">Source: {step.reference}</p>}
            </>
          ) : (
            <p className="text-[var(--color-muted)]">The step is unavailable.</p>
          )}
          {stage && <CodeLine source={stage.source} />}
        </section>
      )}
      {node.kind === "input" && (
        <section className="space-y-1">
          <div className="flex flex-wrap items-baseline gap-x-3 gap-y-1">
            {param?.symbol && <Tex tex={param.symbol} />}
            {param?.unit && <span className="text-[var(--color-muted)]">{param.unit}</span>}
          </div>
          {param?.description && <p className="text-[var(--color-muted)]">{param.description}</p>}
          {node.group && workspace && (
            <Link href={workspace} className="inline-block text-sky-300 hover:underline">
              Set in {node.group}
            </Link>
          )}
          {stage && <CodeLine source={stage.source} />}
        </section>
      )}
      {node.notes.length > 0 && (
        <section className="space-y-1.5">
          <h3 className={HEADING}>Notes</h3>
          {node.notes.map((id) => {
            const note = index.notes.get(id);
            if (!note) return null;
            return (
              <div key={id} className="rounded-lg bg-amber-400/10 p-2 ring-1 ring-amber-400/30">
                <p>
                  <span className="text-amber-300">{NOTE_KIND[note.kind] ?? note.kind}</span> · {note.title}
                </p>
                <p className="mt-1 leading-relaxed text-[var(--color-muted)]">
                  <TexText text={note.text} />
                </p>
              </div>
            );
          })}
        </section>
      )}
      <section className="space-y-1">
        <h3 className={HEADING}>Review</h3>
        <p className="flex items-center gap-2">
          <ReviewDot status={node.review.status} /> {REVIEW_LABEL[node.review.status]}
          {node.review.date && <span className="text-[var(--color-muted)]">· {node.review.date}</span>}
        </p>
        {node.review.note && <p className="text-[var(--color-muted)]">{node.review.note}</p>}
      </section>
      <Neighbours
        title="Inputs"
        edges={index.incoming.get(node.id) ?? []}
        end="source"
        index={index}
        active={active}
        onSelect={onSelect}
      />
      <Neighbours
        title="Outputs"
        edges={index.outgoing.get(node.id) ?? []}
        end="target"
        index={index}
        active={active}
        onSelect={onSelect}
      />
    </div>
  );
}
