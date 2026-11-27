import type { DomainsOut } from "@/lib/api/client";
import type { ProcessingCatalog } from "@/lib/api/CatalogProvider";
import type { components } from "@/lib/api/schema";
import { isSink } from "./blocks";
import { findNode, type GraphNodeModel, type ProcessingGraph } from "./graph";

export type ProducesWhenOut = components["schemas"]["ProducesWhenOut"];

const AXES = ["range", "azimuth"] as const;

/** Domains a node accepts; null for the source, or while the catalog has no entry for it. */
export function acceptedDomains(node: GraphNodeModel, catalog: ProcessingCatalog): DomainsOut | null {
  if (node.kind === "block") return catalog.blocks.get(node.instance.block)?.accepts ?? null;
  return (
    catalog.pipelines.get(node.pipeline)?.accepts ?? catalog.blocks.get(node.blocks[0].block)?.accepts ?? null
  );
}

/** True when the node's block accepts a ground image whatever its domains (the sink reads it); a group asks its first block. */
export function acceptsGround(node: GraphNodeModel, catalog: ProcessingCatalog): boolean {
  const name = node.kind === "block" ? node.instance.block : node.blocks[0].block;
  return catalog.blocks.get(name)?.accepts_ground ?? false;
}

/** Each axis a block produces; an axis it leaves unchanged (null) keeps the given domain. With `when`, the
 *  block's `produces_when` replaces `produces` while its param has the named value (R-PRC-84). */
export function applyProduces(
  produces: DomainsOut,
  given: DomainsOut,
  when?: { produces_when: ProducesWhenOut | null; params: Record<string, unknown> },
): DomainsOut {
  const rule = when?.produces_when;
  const made = rule && when.params[rule.param] === rule.value ? rule.produces : produces;
  return {
    range: made.range ?? given.range,
    azimuth: made.azimuth ?? given.azimuth,
  };
}

/** Domains of a node's output, or null when it is not connected to the source (or unknown). */
export function outputDomains(graph: ProcessingGraph, nodeId: string, catalog: ProcessingCatalog): DomainsOut | null {
  const chain: GraphNodeModel[] = [];
  let at = findNode(graph, nodeId);
  while (at && chain.length <= graph.nodes.length) {
    chain.push(at);
    if (at.input === null) break;
    at = findNode(graph, at.input);
  }
  const first = chain[chain.length - 1];
  if (!first || first.input !== null || chain.length > graph.nodes.length) return null;
  let current: DomainsOut | null = null;
  for (const node of chain.reverse()) {
    const instances = node.kind === "block" ? [node.instance] : node.blocks;
    for (const instance of instances) {
      const meta = catalog.blocks.get(instance.block);
      if (!meta) return null;
      current = applyProduces(meta.produces, current ?? { range: null, azimuth: null }, {
        produces_when: meta.produces_when ?? null,
        params: instance.params,
      });
    }
  }
  return current;
}

/** The API's wording: 'needs range frequency, got range time'; null when everything is accepted.
 *  `acceptsGround` lets a ground image through whatever the block needs (the sink reads it). */
export function domainMismatch(accepts: DomainsOut, given: DomainsOut, acceptsGround = false): string | null {
  const parts: string[] = [];
  for (const axis of AXES) {
    const needed = accepts[axis];
    if (acceptsGround && given[axis] === "ground") continue;
    if (needed !== null && needed !== given[axis]) {
      parts.push(`needs ${axis} ${needed}, got ${axis} ${given[axis] ?? "any"}`);
    }
  }
  return parts.length > 0 ? parts.join("; ") : null;
}

/** What to add to make the wire valid, for the first mismatching axis. */
export function fixHint(accepts: DomainsOut, given: DomainsOut): string {
  for (const axis of AXES) {
    const needed = accepts[axis];
    if (needed !== null && needed !== given[axis]) {
      if (given[axis] === "ground") return "A ground image only feeds Point-target analysis.";
      const name = axis === "range" ? "a Range" : "an Azimuth";
      return needed === "frequency" ? `Add ${name} FFT before it.` : `Add ${name} IFFT before it.`;
    }
  }
  return "";
}

function title(node: GraphNodeModel, catalog: ProcessingCatalog): string {
  if (node.kind === "group") return node.title;
  return catalog.blocks.get(node.instance.block)?.title ?? node.instance.block;
}

/** Why a wire from `sourceId` to `targetId` is refused, or null when it is allowed. */
export function connectionProblem(
  graph: ProcessingGraph,
  catalog: ProcessingCatalog | null,
  sourceId: string,
  targetId: string,
): string | null {
  if (catalog === null) return "The block catalog is still loading.";
  if (sourceId === targetId) return "A block cannot read its own output.";
  const source = findNode(graph, sourceId);
  const target = findNode(graph, targetId);
  if (!source || !target) return "Unknown block.";
  if (target.kind === "block" && target.instance.block === "raw_data") return "Raw data has no input.";
  if (target.kind === "block" && target.instance.block === "real_data") return "Real data has no input.";
  if (source.kind === "block" && isSink(source.instance.block)) return "Point-target analysis has no output.";
  for (let at: GraphNodeModel | undefined = source; at; at = at.input === null ? undefined : findNode(graph, at.input)) {
    if (at.id === targetId) return "That wire would make a loop.";
  }
  const given = outputDomains(graph, sourceId, catalog);
  if (given === null) return null;
  const accepts = acceptedDomains(target, catalog);
  if (accepts === null) return null;
  const mismatch = domainMismatch(accepts, given, acceptsGround(target, catalog));
  return mismatch ? `${title(target, catalog)} ${mismatch}. ${fixHint(accepts, given)}` : null;
}
