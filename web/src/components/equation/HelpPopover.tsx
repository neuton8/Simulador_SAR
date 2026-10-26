"use client";

import { useState, type ReactNode } from "react";
import { GlassDialog, ROUND_BUTTON } from "@/components/glass/GlassDialog";

interface HelpPopoverProps {
  /** Accessible name of the "?" button. */
  label: string;
  /** Heading of the help window. */
  title: string;
  /** Smaller button for inline labels. */
  compact?: boolean;
  /** Tailwind width classes of the help window. */
  widthClass?: string;
  children: ReactNode;
}

/**
 * Small "?" button that opens a centered glass help window over the dimmed page (a
 * `GlassDialog`). A click outside the window, Escape or the close button closes it, and focus
 * returns to the button.
 */
export function HelpPopover({ label, title, compact = false, widthClass = "w-[32rem]", children }: HelpPopoverProps) {
  const [open, setOpen] = useState(false);

  return (
    <div>
      <button
        type="button"
        aria-label={label}
        aria-haspopup="dialog"
        aria-expanded={open}
        onClick={() => setOpen(true)}
        className={`${ROUND_BUTTON} ${compact ? "h-4 w-4 text-[10px]" : "h-6 w-6 text-xs"}`}
      >
        ?
      </button>
      <GlassDialog open={open} onClose={() => setOpen(false)} title={title} widthClass={widthClass}>
        {children}
      </GlassDialog>
    </div>
  );
}
