"use client";

import { useStageCatalog } from "@/lib/api/CatalogProvider";
import { HelpPopover } from "./HelpPopover";
import { Tex } from "./Tex";
import { TexText } from "./TexText";

interface StepsButtonProps {
  /** Name of the catalog stage whose steps are explained. */
  stage: string;
  title: string;
  /** Closing note shown after the steps. */
  footer?: string;
}

/** "?" button that opens the numbered, step-by-step explanation a stage declares in the catalog. */
export function StepsButton({ stage, title, footer }: StepsButtonProps) {
  const stages = useStageCatalog();
  const steps = stages?.get(stage)?.steps ?? [];

  return (
    <HelpPopover label={`Explain ${title}`} widthClass="w-[34rem]">
      <h3 className="text-sm font-semibold">{title}</h3>
      {stages === null && <p className="text-[var(--color-muted)]">Loading steps…</p>}
      {stages !== null && steps.length === 0 && (
        <p className="text-[var(--color-muted)]">Steps are unavailable.</p>
      )}
      {steps.length > 0 && (
        <ol className="space-y-4">
          {steps.map((step, index) => (
            <li key={step.title} className="grid grid-cols-[auto_1fr] gap-x-3">
              <span className="mt-0.5 flex h-5 w-5 items-center justify-center rounded-full bg-white/10 text-[11px] font-semibold">
                {index + 1}
              </span>
              <div className="min-w-0">
                <h4 className="font-semibold">{step.title}</h4>
                <p className="mt-1 text-xs leading-relaxed text-[var(--color-muted)]">
                  <TexText text={step.text} />
                </p>
                {step.equation && (
                  <div className="my-2 overflow-x-auto">
                    <Tex tex={step.equation} display />
                  </div>
                )}
                {step.primitives.length > 0 && (
                  <p className="mt-1 flex flex-wrap gap-1.5">
                    {step.primitives.map((name) => (
                      <span key={name} className="font-mono text-[10px] text-teal-300">
                        {name}
                      </span>
                    ))}
                  </p>
                )}
              </div>
            </li>
          ))}
        </ol>
      )}
      {footer && <p className="border-t border-white/10 pt-3 text-xs text-[var(--color-muted)]">{footer}</p>}
    </HelpPopover>
  );
}
