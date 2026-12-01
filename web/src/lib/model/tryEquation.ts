import type { ArgumentOut, PrimitiveOut } from "@/lib/api/client";
import { toLinkBudgetBody } from "@/lib/scenario/linkBudget";
import type { Scenario } from "@/lib/scenario/scenarioStore";
import { toPhaseErrorBody } from "@/lib/scenario/signalParams";

/** Field text of a number argument, or the checkbox state of a bool one, by argument name. */
export type FieldValues = Record<string, string | boolean>;
export const CLOSE_RELATIVE = 1e-6;

/** Names of the arguments that need arrays. */
export function arrayArguments(primitive: PrimitiveOut): string[] {
  return primitive.arguments.filter((a) => a.kind === "array").map((a) => a.name);
}

/** True when every argument takes a number or a bool. */
export function isTryable(primitive: PrimitiveOut): boolean {
  return arrayArguments(primitive).length === 0;
}

/** Fields of a request body with each group's fields spread in, one level deep (arrays kept). */
function flatFields(body: object): Record<string, unknown> {
  const flat: Record<string, unknown> = {};
  for (const [name, value] of Object.entries(body)) {
    if (value === null) continue;
    if (typeof value === "object" && value !== null && !Array.isArray(value)) Object.assign(flat, value);
    else flat[name] = value;
  }
  return flat;
}

/** The scenario's SI request fields by name: finite numbers of the phase error and link budget
 *  bodies, their groups spread in. */
export function scenarioValues(scenario: Scenario): Record<string, number> {
  const body: Record<string, unknown> = {
    ...flatFields(toPhaseErrorBody(scenario.signal)),
    ...flatFields(toLinkBudgetBody(scenario.scene, scenario.antenna, scenario.signal, scenario.link, scenario.trajectory)),
  };
  const values: Record<string, number> = {};
  for (const [name, value] of Object.entries(body)) {
    if (typeof value === "number" && Number.isFinite(value)) values[name] = value;
  }
  return values;
}

/** Bool: its default when boolean, else false. Number: String(values[name]) when
 *  from_scenario and present, else String(default) when a number, else "". */
export function initialFields(primitive: PrimitiveOut, values: Record<string, number>): FieldValues {
  const fields: FieldValues = {};
  for (const a of primitive.arguments) {
    if (a.kind === "bool") fields[a.name] = typeof a.default === "boolean" ? a.default : false;
    else if (a.from_scenario && a.name in values) fields[a.name] = String(values[a.name]);
    else fields[a.name] = typeof a.default === "number" ? String(a.default) : "";
  }
  return fields;
}

/** "SI" when the argument has no declared unit (null), "" when declared unitless, else the unit. */
export function unitLabel(argument: ArgumentOut): string {
  return argument.unit === null ? "SI" : argument.unit;
}

/** Booleans pass through; number text is trimmed: "" -> "Enter a value for <name>.";
 *  Number(text) not finite -> "<name> must be a number." (first error wins). */
export function parseFields(
  primitive: PrimitiveOut,
  fields: FieldValues,
): { arguments: Record<string, number | boolean> } | { error: string } {
  const parsed: Record<string, number | boolean> = {};
  for (const a of primitive.arguments) {
    const field = fields[a.name];
    if (a.kind === "bool") {
      parsed[a.name] = field === true;
      continue;
    }
    const text = typeof field === "string" ? field.trim() : "";
    if (text === "") return { error: `Enter a value for ${a.name}.` };
    const number = Number(text);
    if (!Number.isFinite(number)) return { error: `${a.name} must be a number.` };
    parsed[a.name] = number;
  }
  return { arguments: parsed };
}

/** null when `expected` is blank or not a finite number; else absolute |v - e|, relative
 *  absolute / |e| (absolute when e = 0) and close = relative < CLOSE_RELATIVE. */
export function compareExpected(
  value: number,
  expected: string,
): { absolute: number; relative: number; close: boolean } | null {
  const text = expected.trim();
  if (text === "") return null;
  const target = Number(text);
  if (!Number.isFinite(target)) return null;
  const absolute = Math.abs(value - target);
  const relative = target === 0 ? absolute : absolute / Math.abs(target);
  return { absolute, relative, close: relative < CLOSE_RELATIVE };
}
