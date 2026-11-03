"use client";

import { useState } from "react";

type CopyState = "idle" | "copied" | "manual";

const COPY_LABEL: Record<CopyState, string> = { idle: "Copy", copied: "Copied", manual: "Copy by hand" };

/** Monospace code with a Copy button; without a clipboard (plain http) it asks to copy by hand. */
export function CodeBlock({ code }: { code: string }) {
  const [state, setState] = useState<CopyState>("idle");

  const copy = async () => {
    try {
      await navigator.clipboard.writeText(code);
      setState("copied");
      setTimeout(() => setState("idle"), 1500);
    } catch {
      // No clipboard outside a secure context (e.g. the API host over plain http): the text stays visible to select.
      setState("manual");
    }
  };

  return (
    <div className="flex items-start gap-2 rounded-lg bg-black/30 p-2 ring-1 ring-white/10">
      <pre className="min-w-0 flex-1 overflow-x-auto font-mono text-[11px] leading-relaxed whitespace-pre">{code}</pre>
      <button
        type="button"
        onClick={copy}
        className="shrink-0 rounded-full border border-white/15 px-2.5 py-0.5 text-[11px] text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white"
      >
        {COPY_LABEL[state]}
      </button>
    </div>
  );
}
