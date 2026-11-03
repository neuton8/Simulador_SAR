import type { ModelNodeOut, PrimitiveOut, StageOut } from "@/lib/api/client";

/** Where a node's code lives: a primitive's own function, or the stage of a step or input node. */
export interface AuditCode {
  source: string;
  module: string;
  name: string;
}

export const REVIEW_FILE = "api/src/sar_sim/model/review.py";
export const DOCS_COMMAND = "cd api && uv run python -m sar_sim.model.docs && uv run pytest tests/model";

/** Today's local date as YYYY-MM-DD. */
export function localDate(date: Date = new Date()): string {
  const pad = (n: number) => String(n).padStart(2, "0");
  return `${date.getFullYear()}-${pad(date.getMonth() + 1)}-${pad(date.getDate())}`;
}

/** Primitive node -> catalog.get(node.primitive); step or input node -> stages.get(node.stage);
 *  null when the node, its entry or the maps are missing. */
export function auditCode(
  node: ModelNodeOut | undefined,
  catalog: Map<string, PrimitiveOut> | null,
  stages: Map<string, StageOut> | null,
): AuditCode | null {
  if (!node) return null;
  const entry =
    node.kind === "primitive"
      ? node.primitive
        ? catalog?.get(node.primitive)
        : undefined
      : node.stage
        ? stages?.get(node.stage)
        : undefined;
  return entry ? { source: entry.source, module: entry.module, name: entry.name } : null;
}

/** The REVIEWS entry, indented 4 spaces as inside the dict. */
export function reviewEntry(nodeId: string, date: string): string {
  return [
    `    "${nodeId}": Review(`,
    `        "ok",`,
    `        "${date}",`,
    `        "What you checked, against which source, and the numbers you got.",`,
    `    ),`,
  ].join("\n");
}

/** "cd api && uv run python\n>>> from <module> import <name>" */
export function importLines(code: AuditCode): string {
  return `cd api && uv run python\n>>> from ${code.module} import ${code.name}`;
}

/** `git add ${REVIEW_FILE} docs/MODEL.md\ngit commit -m "docs: record the audit of ${title}"` */
export function commitLines(title: string): string {
  return `git add ${REVIEW_FILE} docs/MODEL.md\ngit commit -m "docs: record the audit of ${title}"`;
}
