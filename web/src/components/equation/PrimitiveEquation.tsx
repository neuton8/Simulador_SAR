import type { PrimitiveOut } from "@/lib/api/client";
import { Tex } from "./Tex";

/** Summary, display equation and symbol legend of a primitive (the markup EquationButton had). */
export function PrimitiveEquation({ entry }: { entry: PrimitiveOut }) {
  return (
    <>
      <p className="mt-0.5 text-xs text-[var(--color-muted)]">{entry.summary}</p>
      <div className="my-2 overflow-x-auto">
        <Tex tex={entry.equation} display />
      </div>
      <dl className="grid grid-cols-[auto_1fr] items-baseline gap-x-3 gap-y-1 text-xs">
        {Object.entries(entry.symbols).map(([symbol, description]) => (
          <div key={symbol} className="contents">
            <dt>
              <Tex tex={symbol} />
            </dt>
            <dd className="text-[var(--color-muted)]">{description}</dd>
          </div>
        ))}
      </dl>
    </>
  );
}
