import type { ProcessingNode, ProcessingRequest } from "@/lib/api/client";
import { toRawDataParams } from "@/lib/scenario/rawDataParams";
import type { Scenario } from "@/lib/scenario/scenarioStore";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import { isCurved } from "@/lib/scenario/trajectory";
import { apiParams, resolveParams } from "./blocks";
import { childId, findNode, outputId, SOURCE_ID, type ProcessingGraph } from "./graph";

/** Top-level ids reachable from the source by following who reads whom. */
export function connectedIds(graph: ProcessingGraph): Set<string> {
  const seen = new Set<string>();
  if (!findNode(graph, SOURCE_ID)) return seen;
  const queue = [SOURCE_ID];
  seen.add(SOURCE_ID);
  while (queue.length > 0) {
    const id = queue.shift()!;
    for (const node of graph.nodes) {
      if (node.input === id && !seen.has(node.id)) {
        seen.add(node.id);
        queue.push(node.id);
      }
    }
  }
  return seen;
}

/** A group block shares the state of its group. */
export function isConnected(connected: ReadonlySet<string>, flowId: string): boolean {
  return connected.has(flowId.split("-")[0]);
}

/** The API nodes of the part of the graph connected to the source, groups expanded into their blocks. */
export function flattenGraph(graph: ProcessingGraph, signal: SignalUiParams): ProcessingNode[] {
  const nodes: ProcessingNode[] = [];
  const connected = connectedIds(graph);
  const queue = [SOURCE_ID];
  const visited = new Set(queue);
  while (queue.length > 0) {
    const node = findNode(graph, queue.shift()!);
    if (!node) continue;
    const parent = node.input === null ? null : findNode(graph, node.input);
    const input = parent ? outputId(parent) : null;
    if (node.kind === "block") {
      // The source has no `input` key (the API defaults it to null).
      nodes.push({
        id: node.id,
        block: node.instance.block,
        ...(input === null ? {} : { input }),
        ...apiParams(resolveParams(node.instance, signal)),
      } as ProcessingNode);
    } else {
      node.blocks.forEach((b, i) => {
        nodes.push({
          id: childId(node.id, i),
          block: b.block,
          ...(i === 0 ? (input === null ? {} : { input }) : { input: childId(node.id, i - 1) }),
          ...apiParams(resolveParams(b, signal)),
        } as ProcessingNode);
      });
    }
    for (const child of graph.nodes) {
      if (child.input === node.id && connected.has(child.id) && !visited.has(child.id)) {
        visited.add(child.id);
        queue.push(child.id);
      }
    }
  }
  return nodes;
}

/** Seed of the receiver noise the Raw data block adds, or null when it adds none (noise off, or the normalized amplitude model). */
export function noiseSeed(scenario: Scenario): number | null {
  const source = findNode(scenario.graph, SOURCE_ID);
  if (scenario.link.radiometry !== "radar_equation" || source?.kind !== "block") return null;
  if (source.instance.block !== "raw_data") return null; // a dataset carries its own noise
  const { noise, noise_seed } = source.instance.params;
  return noise === "none" ? null : Number(noise_seed);
}

export function toProcessingRequest(scenario: Scenario): ProcessingRequest {
  const { signal, scene, antenna, targets, flight, link, graph, trajectory } = scenario;
  // The API refuses noise in the normalized amplitude model; the stored choice comes back with the radar equation.
  // A straight track sends no trajectory key, so the request (and its cache key) is the one of the straight-only API.
  const silent = noiseSeed(scenario) === null;
  return {
    scenario: toRawDataParams(scene, antenna, signal, targets, flight, link, isCurved(trajectory) ? trajectory : undefined),
    nodes: flattenGraph(graph, signal).map((node) =>
      silent && node.block === "raw_data" ? { ...node, noise: "none" as const } : node,
    ),
  };
}
