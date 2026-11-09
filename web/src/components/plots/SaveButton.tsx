"use client";

import { useState } from "react";
import { ROUND_BUTTON } from "@/components/glass/GlassDialog";

interface SaveButtonProps {
  onSave: () => Promise<void>;
  /** Accessible name and tooltip. */
  label: string;
  /** Canvas-card size (h-4 w-4, icon 9 px) with `nodrag nopan`; default h-6 w-6, icon 12 px. */
  compact?: boolean;
}

/** Round download button; disabled while its PNG renders; a failure goes to console.error. */
export function SaveButton({ onSave, label, compact = false }: SaveButtonProps) {
  const [busy, setBusy] = useState(false);
  const size = compact ? 9 : 12;
  return (
    <button
      type="button"
      aria-label={label}
      title={label}
      disabled={busy}
      className={`${ROUND_BUTTON} ${compact ? "nodrag nopan h-4 w-4" : "h-6 w-6"} disabled:opacity-40`}
      onClick={(event) => {
        event.stopPropagation();
        setBusy(true);
        onSave()
          .catch((err: unknown) => console.error("Saving the PNG failed:", err))
          .finally(() => setBusy(false));
      }}
    >
      <svg
        width={size}
        height={size}
        viewBox="0 0 16 16"
        fill="none"
        stroke="currentColor"
        strokeWidth={1.8}
        strokeLinecap="round"
        strokeLinejoin="round"
        aria-hidden="true"
      >
        <path d="M8 2.5v7.5M4.5 6.5 8 10l3.5-3.5M3 13.5h10" />
      </svg>
    </button>
  );
}
