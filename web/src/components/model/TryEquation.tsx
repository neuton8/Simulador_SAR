"use client";

import { useRef, useState, type FormEvent } from "react";
import { GlassDialog } from "@/components/glass/GlassDialog";
import { Tex } from "@/components/equation/Tex";
import { ApiError, evaluatePrimitive, type EvaluatedValueOut, type PrimitiveOut } from "@/lib/api/client";
import {
  arrayArguments,
  compareExpected,
  initialFields,
  isTryable,
  parseFields,
  scenarioValues,
  unitLabel,
  type FieldValues,
} from "@/lib/model/tryEquation";
import { useScenario } from "@/lib/scenario/scenarioStore";

const BUTTON =
  "rounded-full border border-white/15 px-3 py-0.5 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]";
const INPUT =
  "w-full rounded-lg bg-black/30 px-2 py-1 font-mono text-xs ring-1 ring-white/10 outline-none focus:ring-white/40";

/** One returned value as a line of text; an array shows its shape and the first and last values. */
function valueText(value: EvaluatedValueOut): string {
  if (value.kind !== "array") return value.text;
  const head = value.head.join(", ");
  const tail = value.tail.length > 0 ? `, …, ${value.tail.join(", ")}` : "";
  return `array ${value.shape.join("×")}: ${head}${tail}`;
}

/** A "Try equation" button for a primitive that takes numbers: a form that runs it on the API and shows the result. */
export function TryEquation({ primitive, title }: { primitive: PrimitiveOut; title: string }) {
  const scenario = useScenario();
  const [open, setOpen] = useState(false);
  const [fields, setFields] = useState<FieldValues>(() => initialFields(primitive, scenarioValues(scenario)));
  const [expected, setExpected] = useState("");
  const [values, setValues] = useState<EvaluatedValueOut[] | null>(null);
  const [error, setError] = useState<string | null>(null);
  const [running, setRunning] = useState(false);
  const controller = useRef<AbortController | null>(null);

  if (!isTryable(primitive)) {
    return (
      <p className="mt-2 text-[var(--color-muted)]">
        Needs array inputs ({arrayArguments(primitive).join(", ")}); not tryable here.
      </p>
    );
  }

  const run = async (event: FormEvent) => {
    event.preventDefault();
    const parsed = parseFields(primitive, fields);
    if ("error" in parsed) {
      setError(parsed.error);
      setValues(null);
      return;
    }
    controller.current?.abort();
    const request = new AbortController();
    controller.current = request;
    setRunning(true);
    setError(null);
    try {
      const out = await evaluatePrimitive(primitive.name, parsed.arguments, request.signal);
      if (controller.current !== request) return;
      setValues(out.values);
    } catch (e) {
      if (request.signal.aborted) return;
      setValues(null);
      setError(e instanceof ApiError ? e.message : "The request failed.");
    } finally {
      if (controller.current === request) setRunning(false);
    }
  };

  const reset = () => {
    setFields(initialFields(primitive, scenarioValues(scenario)));
    setExpected("");
    setValues(null);
    setError(null);
  };

  const single = values?.length === 1 && values[0].kind === "number" && values[0].value !== null ? values[0] : null;
  const comparison = single && single.value !== null ? compareExpected(single.value, expected) : null;

  return (
    <>
      <button type="button" aria-haspopup="dialog" onClick={() => setOpen(true)} className={`${BUTTON} mt-2`}>
        Try equation
      </button>
      <GlassDialog open={open} onClose={() => setOpen(false)} title={`Try ${title}`} widthClass="w-[34rem]">
        <div className="space-y-4 text-xs">
          <div className="overflow-x-auto">
            <Tex tex={primitive.equation} display />
          </div>
          <p className="text-[var(--color-muted)]">
            Values in SI. Fields that match a scenario parameter start with your current value.
          </p>
          <form onSubmit={run} className="space-y-2">
            {primitive.arguments.map((a) => (
              <div key={a.name} className="grid grid-cols-[minmax(0,1fr)_10rem] items-center gap-3">
                <label htmlFor={`try-${a.name}`} className="flex flex-wrap items-baseline gap-x-1.5">
                  <span className="font-mono">{a.name}</span>
                  {a.symbol && (
                    <span className="text-[var(--color-muted)]">
                      · <Tex tex={a.symbol} />
                    </span>
                  )}
                  <span className="text-[var(--color-muted)]">{unitLabel(a)}</span>
                </label>
                {a.kind === "bool" ? (
                  <input
                    id={`try-${a.name}`}
                    type="checkbox"
                    checked={fields[a.name] === true}
                    onChange={(e) => setFields({ ...fields, [a.name]: e.target.checked })}
                    className="justify-self-start"
                  />
                ) : (
                  <input
                    id={`try-${a.name}`}
                    type="text"
                    inputMode="decimal"
                    value={typeof fields[a.name] === "string" ? (fields[a.name] as string) : ""}
                    onChange={(e) => setFields({ ...fields, [a.name]: e.target.value })}
                    className={INPUT}
                  />
                )}
              </div>
            ))}
            <div className="flex gap-2 pt-1">
              <button type="submit" disabled={running} className={BUTTON}>
                {running ? "Running…" : "Run"}
              </button>
              <button type="button" onClick={reset} className={BUTTON}>
                Reset
              </button>
            </div>
          </form>
          {(error !== null || values !== null) && (
            <section className="space-y-1">
              <h3 className="text-[11px] tracking-wide text-[var(--color-muted)] uppercase">Result</h3>
              {error !== null && <p className="text-rose-300">{error}</p>}
              {values?.map((v, i) => (
                <p key={i} className="font-mono break-all">
                  {values.length > 1 ? `[${i}] ` : ""}
                  {valueText(v)}
                </p>
              ))}
            </section>
          )}
          {single && (
            <div className="space-y-1">
              <label htmlFor="try-expected" className="block text-[var(--color-muted)]">
                Expected
              </label>
              <input
                id="try-expected"
                type="text"
                inputMode="decimal"
                value={expected}
                onChange={(e) => setExpected(e.target.value)}
                className={INPUT}
              />
              {comparison && (
                <p className={comparison.close ? "text-teal-300" : "text-amber-300"}>
                  |Δ| = {comparison.absolute.toExponential(3)} · relative {comparison.relative.toExponential(3)}
                </p>
              )}
            </div>
          )}
        </div>
      </GlassDialog>
    </>
  );
}
