/** Block timing of a node (structurally the API's NodeTimingOut). */
export interface NodeTiming {
  compute_seconds?: number | null;
  cached?: boolean;
  measured_in?: "live" | "job" | null;
  pixels_summed?: number | null;
}

/** An API node: id, block name and input (absent or null for the source). */
export interface ApiNodeRef {
  id: string;
  block: string;
  input?: string | null;
}

export interface PathTotal {
  seconds: number;
  cached: number;
  unknown: number;
  mixed: boolean;
}

/** "340 ms" under 1 s (3 significant digits), "2.31 s" under 60 s, "38.0 min" under 1 h, else "2.1 h". */
export function formatSeconds(seconds: number): string {
  if (seconds < 1) return `${(seconds * 1000).toPrecision(3)} ms`;
  if (seconds < 60) return `${seconds.toFixed(2)} s`;
  if (seconds < 3600) return `${(seconds / 60).toFixed(1)} min`;
  return `${(seconds / 3600).toFixed(1)} h`;
}

/** Time per pixel in µs, 3 significant digits: "54.0 µs/px". */
export function formatPerPixel(seconds: number, pixels: number): string {
  return `${((seconds / pixels) * 1e6).toPrecision(3)} µs/px`;
}

/** "65,536 px" (en-US grouping). */
export function formatPixels(pixels: number): string {
  return `${pixels.toLocaleString("en-US")} px`;
}

/** seconds / pixels × rows × cols. */
export function fullImageSeconds(
  seconds: number,
  pixels: number,
  rows: number,
  cols: number,
): number {
  return (seconds / pixels) * rows * cols;
}

/** Ids, in list order, of non-source, non-sink nodes whose children are none or all sinks. */
export function branchEnds(
  nodes: readonly ApiNodeRef[],
  isSink: (block: string) => boolean,
): string[] {
  const blockOf = new Map(nodes.map((node) => [node.id, node.block]));
  const children = new Map<string, string[]>();
  for (const node of nodes) {
    if (node.input) children.set(node.input, [...(children.get(node.input) ?? []), node.id]);
  }
  return nodes
    .filter((node) => {
      if (!node.input || isSink(node.block)) return false;
      return (children.get(node.id) ?? []).every((child) => isSink(blockOf.get(child) ?? ""));
    })
    .map((node) => node.id);
}

/** Sum over the chain from the source's child to endId (source excluded); cached = nodes with cached true; unknown = nodes without a timing or with null seconds; mixed = both "live" and "job" among measured_in. */
export function pathTotal(
  nodes: readonly ApiNodeRef[],
  endId: string,
  timings: Readonly<Record<string, NodeTiming | undefined>>,
): PathTotal {
  const byId = new Map(nodes.map((node) => [node.id, node]));
  const result: PathTotal = { seconds: 0, cached: 0, unknown: 0, mixed: false };
  const measured = new Set<string>();
  const seen = new Set<string>();
  let current = byId.get(endId);
  while (current?.input && !seen.has(current.id)) {
    seen.add(current.id);
    const timing = timings[current.id];
    if (timing?.compute_seconds == null) result.unknown += 1;
    else result.seconds += timing.compute_seconds;
    if (timing?.cached) result.cached += 1;
    if (timing?.measured_in) measured.add(timing.measured_in);
    current = byId.get(current.input);
  }
  result.mixed = measured.has("live") && measured.has("job");
  return result;
}

/** "total 9.84 s", then " · includes N cached" when cached > 0, " · mixed live/job" when mixed. */
export function formatTotal(total: PathTotal): string {
  let text = `total ${formatSeconds(total.seconds)}`;
  if (total.cached > 0) text += ` · includes ${total.cached} cached`;
  if (total.mixed) text += " · mixed live/job";
  return text;
}
