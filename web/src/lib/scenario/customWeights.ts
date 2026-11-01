/** Element index and weight under the pointer while painting. */
export interface PaintPoint {
  m: number;
  a: number;
}

export type ParsedWeights = { weights: number[]; error?: undefined } | { weights?: undefined; error: string };

/** True when `value` holds `count` finite weights in [0, 1], at least one > 0. */
export function isWeightList(value: unknown, count: number): value is number[] {
  return (
    Array.isArray(value) &&
    value.length === count &&
    value.every((w) => typeof w === "number" && Number.isFinite(w) && w >= 0 && w <= 1) &&
    value.some((w) => w > 0)
  );
}

/** Starting weights of a new custom plane: a copy of `shown` when it holds `count` values, else all ones. */
export function seedWeights(count: number, shown?: number[] | null): number[] {
  return shown && shown.length === count ? [...shown] : Array.from({ length: count }, () => 1);
}

/** Linear resampling from end to end onto `count` elements; all ones if the result has no positive weight. */
export function resampleWeights(weights: number[], count: number): number[] {
  const n = weights.length;
  if (n === count) return [...weights];
  const out = Array.from({ length: count }, (_, k) => {
    if (n === 1) return weights[0];
    const x = (count === 1 ? 0.5 : k / (count - 1)) * (n - 1);
    const i = Math.min(n - 2, Math.floor(x));
    const f = x - i;
    return weights[i] * (1 - f) + weights[i + 1] * f;
  });
  return out.some((w) => w > 0) ? out : out.map(() => 1);
}

/** `weights` with every bar from `from.m` to `to.m` set on the line between the two points, clamped to [0, 1];
 *  with `mirror`, bar N-1-m takes the same value. Returns a new array. */
export function paintStroke(weights: number[], from: PaintPoint, to: PaintPoint, mirror: boolean): number[] {
  const next = [...weights];
  const last = next.length - 1;
  const lo = Math.min(from.m, to.m);
  const hi = Math.max(from.m, to.m);
  for (let m = lo; m <= hi; m++) {
    const t = hi === lo ? 1 : (m - from.m) / (to.m - from.m);
    const a = Math.min(1, Math.max(0, from.a + t * (to.a - from.a)));
    next[m] = a;
    if (mirror) next[last - m] = a;
  }
  return next;
}

/** Values >= 0 separated by commas, semicolons or whitespace (decimal point only), divided by their maximum. */
export function parseWeightList(text: string, maxCount: number): ParsedWeights {
  const tokens = text.split(/[\s,;]+/).filter((token) => token !== "");
  if (tokens.length === 0) return { error: "Paste at least one value." };
  if (tokens.length > maxCount) return { error: `At most ${maxCount} values; got ${tokens.length}.` };
  const values = tokens.map(Number);
  const bad = values.findIndex((v) => !Number.isFinite(v) || v < 0);
  if (bad >= 0) return { error: `Value ${bad + 1} ("${tokens[bad]}") is not a number ≥ 0; use a point for decimals.` };
  const peak = Math.max(...values);
  if (peak <= 0) return { error: "At least one value must be > 0." };
  return { weights: values.map((v) => v / peak) };
}

/** "0.1234, 0.5000, …": the Copy format, which `parseWeightList` reads back. */
export function formatWeightList(weights: number[]): string {
  return weights.map((w) => w.toFixed(4)).join(", ");
}
