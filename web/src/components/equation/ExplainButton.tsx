"use client";

import type { HelpContent } from "@/lib/help/types";
import { HelpPopover } from "./HelpPopover";
import { Tex } from "./Tex";
import { TexText } from "./TexText";

interface ExplainButtonProps {
  title: string;
  help: HelpContent;
}

/** Compact "?" button that explains what a panel section or a derived value represents and does. */
export function ExplainButton({ title, help }: ExplainButtonProps) {
  return (
    <HelpPopover label={`Explain ${title}`} title={title} compact>
      <div>
        <p className="text-xs leading-relaxed text-[var(--color-muted)]">
          <TexText text={help.summary} />
        </p>
        {help.equation && (
          <div className="my-2 overflow-x-auto">
            <Tex tex={help.equation} display />
          </div>
        )}
      </div>
      {help.fields && help.fields.length > 0 && (
        <dl className="space-y-4">
          {help.fields.map((field) => (
            <div key={field.label}>
              <dt className="text-xs font-semibold">
                <TexText text={field.label} />
              </dt>
              <dd className="mt-1 text-xs leading-relaxed text-[var(--color-muted)]">
                <TexText text={field.text} />
              </dd>
              {field.equation && (
                <dd className="my-2 overflow-x-auto">
                  <Tex tex={field.equation} display />
                </dd>
              )}
            </div>
          ))}
        </dl>
      )}
    </HelpPopover>
  );
}
