import {
  DEFAULT_PARAMS,
  isSink,
  isSource,
  isValidParam,
  newInstance,
  type BlockInstance,
  type BlockName,
  type ParamValue,
} from "./blocks";
import { BLOCK_W, CHILD_GAP, COLUMN_GAP, expandedSize, GROUP_W, nodeSize } from "./layout";

export interface XY {
  x: number;
  y: number;
}
export interface BlockNodeModel {
  kind: "block";
  id: string;
  input: string | null;
  position: XY;
  instance: BlockInstance;
}
export interface GroupNodeModel {
  kind: "group";
  id: string;
  input: string | null;
  position: XY;
  /** Catalog pipeline the group was made from. */
  pipeline: string;
  title: string;
  expanded: boolean;
  /** Set when an inner block is edited; cleared by restoreGroup. */
  custom: boolean;
  blocks: BlockInstance[];
}
export type GraphNodeModel = BlockNodeModel | GroupNodeModel;
export interface ProcessingGraph {
  nodes: GraphNodeModel[];
  /** Numeric suffix of the next top-level id ("n<k>"). */
  nextId: number;
}

export const SOURCE_ID = "raw";
export const MAX_BLOCKS = 32;
/** Static copy of the `rda` pipeline (the stored graph is parsed before the catalog loads). */
export const RDA_BLOCKS: BlockName[] = [
  "range_fft",
  "range_compression",
  "range_ifft",
  "azimuth_fft",
  "rcmc",
  "azimuth_compression",
  "azimuth_ifft",
];

export const DEFAULT_GRAPH: ProcessingGraph = {
  nodes: [
    { kind: "block", id: "raw", input: null, position: { x: 0, y: 0 }, instance: newInstance("raw_data") },
    {
      kind: "group",
      id: "rda",
      input: "raw",
      position: { x: BLOCK_W + COLUMN_GAP, y: 0 },
      pipeline: "rda",
      title: "Range-Doppler algorithm",
      expanded: false,
      custom: false,
      blocks: RDA_BLOCKS.map(newInstance),
    },
    {
      kind: "block",
      id: "pta",
      input: "rda",
      position: { x: BLOCK_W + GROUP_W + 2 * COLUMN_GAP, y: 0 },
      instance: newInstance("point_target_analysis_2d"),
    },
  ],
  nextId: 1,
};

/** Static copy of the `rda_squint` pipeline. */
export const RDA_SQUINT_BLOCKS: BlockName[] = [
  "range_fft",
  "range_compression",
  "squint_correction",
  "range_ifft",
  "azimuth_fft",
  "rcmc",
  "azimuth_compression",
  "azimuth_ifft",
];

/** Default graph with the Squinted RDA group instead of the RDA (used by squinted presets). */
export const SQUINT_GRAPH: ProcessingGraph = {
  ...DEFAULT_GRAPH,
  nodes: DEFAULT_GRAPH.nodes.map((node) =>
    node.kind === "group"
      ? { ...node, pipeline: "rda_squint", title: "Squinted RDA", blocks: RDA_SQUINT_BLOCKS.map(newInstance) }
      : node,
  ),
};

/** The drone presets' graph: the Back-projection group (Range correlation, then Back-projection on the ground grid) and the 2-D analysis; one centre target, a 48-px patch and a rectangular window stay under the 2^27 work cap (R-PRE-06, R-PRE-25). */
export const GROUND_BP_GRAPH: ProcessingGraph = {
  nodes: [
    { kind: "block", id: "raw", input: null, position: { x: 0, y: 0 }, instance: newInstance("raw_data") },
    {
      kind: "group",
      id: "bp",
      input: "raw",
      position: { x: BLOCK_W + COLUMN_GAP, y: 0 },
      pipeline: "backprojection",
      title: "Back-projection",
      expanded: false,
      custom: true,
      blocks: [
        newInstance("range_correlation"),
        {
          ...newInstance("backprojection"),
          params: {
            ...newInstance("backprojection").params,
            grid: "ground",
            region: "targets",
            patch_size: 48,
            window: "rectangular",
          },
        },
      ],
    },
    {
      kind: "block",
      id: "pta",
      input: "bp",
      position: { x: BLOCK_W + GROUP_W + 2 * COLUMN_GAP, y: 0 },
      instance: newInstance("point_target_analysis_2d"),
    },
  ],
  nextId: 1,
};

/** Flattened (React Flow) id of block `index` of a group. */
export function childId(groupId: string, index: number): string {
  return `${groupId}-${index}`;
}

export function findNode(graph: ProcessingGraph, id: string): GraphNodeModel | undefined {
  return graph.nodes.find((node) => node.id === id);
}

/** Id whose output a node's readers take: the node itself, or the last block of a group. */
export function outputId(node: GraphNodeModel): string {
  return node.kind === "block" ? node.id : childId(node.id, node.blocks.length - 1);
}

export function blockCount(graph: ProcessingGraph): number {
  return graph.nodes.reduce((sum, node) => sum + (node.kind === "block" ? 1 : node.blocks.length), 0);
}

export interface InstanceRef {
  node: GraphNodeModel;
  index: number | null;
}

/** Resolves a flattened id to its top-level node and, for a group block, its index. */
export function instanceRef(graph: ProcessingGraph, flowId: string): InstanceRef | null {
  const dash = flowId.indexOf("-");
  if (dash < 0) {
    const node = findNode(graph, flowId);
    return node ? { node, index: null } : null;
  }
  const node = findNode(graph, flowId.slice(0, dash));
  const index = Number(flowId.slice(dash + 1));
  if (!node || node.kind !== "group" || !Number.isInteger(index) || index < 0 || index >= node.blocks.length) {
    return null;
  }
  return { node, index };
}

export function instanceOf(ref: InstanceRef): BlockInstance | null {
  if (ref.node.kind === "block") return ref.node.instance;
  return ref.index === null ? null : ref.node.blocks[ref.index];
}

/** A new instance of `block` with the params its graph gives it (a real source defaults back-projection to the full region). */
function instanceFor(graph: ProcessingGraph, block: BlockName): BlockInstance {
  return { ...newInstance(block), params: defaultParamsFor(graph, block) };
}

export function addBlockNode(graph: ProcessingGraph, block: BlockName, position: XY): ProcessingGraph {
  const node: BlockNodeModel = {
    kind: "block",
    id: `n${graph.nextId}`,
    input: null,
    position,
    instance: instanceFor(graph, block),
  };
  return { nodes: [...graph.nodes, node], nextId: graph.nextId + 1 };
}

export function addGroupNode(
  graph: ProcessingGraph,
  pipeline: { name: string; title: string; blocks: BlockName[] },
  position: XY,
): ProcessingGraph {
  const node: GroupNodeModel = {
    kind: "group",
    id: `n${graph.nextId}`,
    input: null,
    position,
    pipeline: pipeline.name,
    title: pipeline.title,
    expanded: false,
    custom: false,
    blocks: pipeline.blocks.map((block) => instanceFor(graph, block)),
  };
  return { nodes: [...graph.nodes, node], nextId: graph.nextId + 1 };
}

function withInput(graph: ProcessingGraph, targetId: string, input: string | null): ProcessingGraph {
  return {
    ...graph,
    nodes: graph.nodes.map((node) => (node.id === targetId ? { ...node, input } : node)),
  };
}

export function connect(graph: ProcessingGraph, sourceId: string, targetId: string): ProcessingGraph {
  return withInput(graph, targetId, sourceId);
}

export function disconnect(graph: ProcessingGraph, targetId: string): ProcessingGraph {
  return withInput(graph, targetId, null);
}

export function removeNodes(graph: ProcessingGraph, ids: readonly string[]): ProcessingGraph {
  const removed = new Set(ids.filter((id) => id !== SOURCE_ID));
  return {
    ...graph,
    nodes: graph.nodes
      .filter((node) => !removed.has(node.id))
      .map((node) => (node.input !== null && removed.has(node.input) ? { ...node, input: null } : node)),
  };
}

export function moveNodes(graph: ProcessingGraph, positions: Readonly<Record<string, XY>>): ProcessingGraph {
  return {
    ...graph,
    nodes: graph.nodes.map((node) => {
      const position = positions[node.id];
      return position ? { ...node, position: { x: Math.round(position.x), y: Math.round(position.y) } } : node;
    }),
  };
}

function shiftRight(nodes: GraphNodeModel[], fromX: number, dx: number, skip: ReadonlySet<string>) {
  return nodes.map((node) =>
    !skip.has(node.id) && node.position.x > fromX
      ? { ...node, position: { x: node.position.x + dx, y: node.position.y } }
      : node,
  );
}

/** Expands or collapses a group; the nodes to its right move by the extra width. */
export function toggleGroupExpanded(graph: ProcessingGraph, groupId: string): ProcessingGraph {
  const group = findNode(graph, groupId);
  if (!group || group.kind !== "group") return graph;
  const delta = expandedSize(group.blocks.length).width - GROUP_W;
  const sign = group.expanded ? -1 : 1;
  const nodes = shiftRight(graph.nodes, group.position.x, sign * delta, new Set([groupId])).map((node) =>
    node.id === groupId && node.kind === "group" ? { ...node, expanded: !node.expanded } : node,
  );
  return { ...graph, nodes };
}

/** Replaces a group with its blocks as ordinary wired top-level nodes in a row. */
export function ungroup(graph: ProcessingGraph, groupId: string): ProcessingGraph {
  const group = findNode(graph, groupId);
  if (!group || group.kind !== "group") return graph;
  const count = group.blocks.length;
  const ids = group.blocks.map((_, i) => `n${graph.nextId + i}`);
  const created: BlockNodeModel[] = group.blocks.map((instance, i) => ({
    kind: "block",
    id: ids[i],
    input: i === 0 ? group.input : ids[i - 1],
    position: { x: group.position.x + i * (BLOCK_W + CHILD_GAP), y: group.position.y },
    instance: { ...instance, params: { ...instance.params } },
  }));
  const shift = count * BLOCK_W + (count - 1) * CHILD_GAP - nodeSize(group).width;
  const last = ids[count - 1];
  const nodes: GraphNodeModel[] = [];
  for (const node of graph.nodes) {
    if (node.id === groupId) {
      nodes.push(...created);
      continue;
    }
    const moved =
      node.position.x > group.position.x
        ? { ...node, position: { x: node.position.x + shift, y: node.position.y } }
        : node;
    nodes.push(moved.input === groupId ? { ...moved, input: last } : moved);
  }
  return { nodes, nextId: graph.nextId + count };
}

/** Applies `update` to a block's instance; editing a group block marks the group custom. */
export function updateInstance(
  graph: ProcessingGraph,
  flowId: string,
  update: (instance: BlockInstance) => BlockInstance,
): ProcessingGraph {
  const ref = instanceRef(graph, flowId);
  if (!ref) return graph;
  const { node, index } = ref;
  return {
    ...graph,
    nodes: graph.nodes.map((candidate) => {
      if (candidate !== node) return candidate;
      if (candidate.kind === "block") return { ...candidate, instance: update(candidate.instance) };
      if (index === null) return candidate;
      return {
        ...candidate,
        custom: true,
        blocks: candidate.blocks.map((b, i) => (i === index ? update(b) : b)),
      };
    }),
  };
}

export function restoreGroup(graph: ProcessingGraph, groupId: string): ProcessingGraph {
  return {
    ...graph,
    nodes: graph.nodes.map((node) =>
      node.id === groupId && node.kind === "group"
        ? { ...node, custom: false, blocks: node.blocks.map((b) => newInstance(b.block)) }
        : node,
    ),
  };
}

const ID_PATTERN = /^[A-Za-z0-9_]{1,40}$/;

function isRecord(value: unknown): value is Record<string, unknown> {
  return typeof value === "object" && value !== null && !Array.isArray(value);
}

function parseInstance(stored: unknown): BlockInstance | null {
  if (!isRecord(stored) || typeof stored.block !== "string" || !(stored.block in DEFAULT_PARAMS)) return null;
  const block = stored.block as BlockName;
  const fresh = newInstance(block);
  const source = isRecord(stored.params) ? stored.params : {};
  const params: Record<string, ParamValue> = {};
  for (const [key, fallback] of Object.entries(fresh.params)) {
    const value = source[key];
    params[key] = isValidParam(block, key, value) ? value : fallback;
  }
  return {
    block,
    params,
    followSignal: typeof stored.followSignal === "boolean" ? stored.followSignal : fresh.followSignal,
  };
}

function isXY(value: unknown): value is XY {
  return isRecord(value) && Number.isFinite(value.x) && Number.isFinite(value.y);
}

function parseNode(stored: unknown): GraphNodeModel | null {
  if (!isRecord(stored)) return null;
  const { id, input, position } = stored;
  if (typeof id !== "string" || !ID_PATTERN.test(id)) return null;
  if (input !== null && typeof input !== "string") return null;
  if (!isXY(position)) return null;
  const common = { id, input, position: { x: position.x, y: position.y } };
  if (stored.kind === "block") {
    const instance = parseInstance(stored.instance);
    return instance ? { kind: "block", ...common, instance } : null;
  }
  if (
    stored.kind === "group" &&
    typeof stored.pipeline === "string" &&
    typeof stored.title === "string" &&
    typeof stored.expanded === "boolean" &&
    typeof stored.custom === "boolean" &&
    Array.isArray(stored.blocks) &&
    stored.blocks.length > 0
  ) {
    const blocks = stored.blocks.map(parseInstance);
    if (blocks.some((b) => b === null || isSource(b.block) || isSink(b.block))) return null;
    return {
      kind: "group",
      ...common,
      pipeline: stored.pipeline,
      title: stored.title,
      expanded: stored.expanded,
      custom: stored.custom,
      blocks: blocks as BlockInstance[],
    };
  }
  return null;
}

/** Validates a stored graph; anything inconsistent falls back to the default graph. */
export function parseGraph(stored: unknown): ProcessingGraph {
  if (!isRecord(stored) || !Array.isArray(stored.nodes)) return DEFAULT_GRAPH;
  const nodes: GraphNodeModel[] = [];
  for (const item of stored.nodes) {
    const node = parseNode(item);
    if (!node) return DEFAULT_GRAPH;
    nodes.push(node);
  }
  const ids = new Set(nodes.map((n) => n.id));
  if (ids.size !== nodes.length) return DEFAULT_GRAPH;
  const sources = nodes.filter((n) => n.kind === "block" && isSource(n.instance.block));
  if (sources.length !== 1 || sources[0].id !== SOURCE_ID || sources[0].input !== null) return DEFAULT_GRAPH;
  const byId = new Map(nodes.map((n) => [n.id, n]));
  for (const node of nodes) {
    if (node.input === null) continue;
    const parent = byId.get(node.input);
    if (!parent || (parent.kind === "block" && isSink(parent.instance.block))) return DEFAULT_GRAPH;
    // Following inputs from any node must end at a node with no input (the source), never loop.
    const seen = new Set<string>([node.id]);
    for (let at: GraphNodeModel | undefined = parent; at; at = at.input === null ? undefined : byId.get(at.input)) {
      if (seen.has(at.id)) return DEFAULT_GRAPH;
      seen.add(at.id);
    }
  }
  const graph = { nodes, nextId: 1 };
  if (blockCount(graph) > MAX_BLOCKS) return DEFAULT_GRAPH;
  let nextId = Number.isInteger(stored.nextId) && (stored.nextId as number) > 0 ? (stored.nextId as number) : 1;
  for (const node of nodes) {
    const match = /^n(\d+)$/.exec(node.id);
    if (match) nextId = Math.max(nextId, Number(match[1]) + 1);
  }
  return { nodes, nextId };
}

/** Name of the source block that reads a stored dataset. */
export const REAL_SOURCE_BLOCK: BlockName = "real_data";

/** True when the source node of `graph` reads a stored dataset. */
export function hasRealSource(graph: ProcessingGraph): boolean {
  const source = findNode(graph, SOURCE_ID);
  return source?.kind === "block" && source.instance.block === REAL_SOURCE_BLOCK;
}

/** Id of the dataset the source node reads, or null while the source is simulated. */
export function sourceDatasetId(graph: ProcessingGraph): string | null {
  const source = findNode(graph, SOURCE_ID);
  if (!hasRealSource(graph) || source?.kind !== "block") return null;
  return String(source.instance.params.dataset);
}

/** The default graph with a stored dataset as the source: the dataset, the RDA group, no point-target analysis. */
export function realDataGraph(dataset: string): ProcessingGraph {
  const source: BlockNodeModel = {
    kind: "block",
    id: SOURCE_ID,
    input: null,
    position: { x: 0, y: 0 },
    instance: { ...newInstance(REAL_SOURCE_BLOCK), params: { dataset } },
  };
  return { ...DEFAULT_GRAPH, nodes: [source, DEFAULT_GRAPH.nodes[1]] };
}

/** Why `block` cannot be added to `graph` (a real source has no simulated targets), or null when it can. */
export function blockDisabledReason(graph: ProcessingGraph, block: BlockName): string | null {
  return hasRealSource(graph) && block === "point_target_analysis_2d"
    ? "point-target analysis needs simulated targets"
    : null;
}

/** Params of a new `block` node in `graph`: the block's defaults, adjusted to the graph's source. */
export function defaultParamsFor(graph: ProcessingGraph, block: BlockName): Record<string, ParamValue> {
  const params: Record<string, ParamValue> = { ...DEFAULT_PARAMS[block] };
  return hasRealSource(graph) && block === "backprojection" ? { ...params, region: "full" } : params;
}
