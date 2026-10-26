"use client";

import { useEffect, useId, useRef, useState, type ReactNode } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";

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

const ROUND_BUTTON =
  "flex shrink-0 items-center justify-center rounded-full border border-white/20 font-semibold text-[var(--color-muted)] transition-colors hover:border-white/50 hover:text-white";

/**
 * Small "?" button that opens a centered glass help window over the dimmed page. It is a modal
 * `<dialog>`, so it sits in the browser's top layer, above every stacking context. A click
 * outside the window, Escape or the close button closes it, and focus returns to the button.
 */
export function HelpPopover({ label, title, compact = false, widthClass = "w-[32rem]", children }: HelpPopoverProps) {
  const [open, setOpen] = useState(false);
  const dialogRef = useRef<HTMLDialogElement>(null);
  const titleId = useId();

  useEffect(() => {
    const dialog = dialogRef.current;
    if (open && dialog && !dialog.open) dialog.showModal();
  }, [open]);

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
      {open && (
        <dialog
          ref={dialogRef}
          aria-labelledby={titleId}
          onClose={() => setOpen(false)}
          // The window fills the dialog box, so a press on the dialog itself is on the backdrop.
          onMouseDown={(event) => {
            if (event.target === event.currentTarget) dialogRef.current?.close();
          }}
          className={`m-auto max-w-[calc(100vw-2rem)] overflow-visible bg-transparent p-0 text-left text-sm leading-normal font-normal tracking-normal text-[var(--color-ink)] normal-case backdrop:bg-black/40 ${widthClass}`}
        >
          <GlassPanel radius={20}>
            <div className="max-h-[80vh] space-y-5 overflow-auto rounded-[20px] bg-[#080b12]/80 p-5 backdrop-blur-xl">
              <header className="flex items-start justify-between gap-4">
                <h2 id={titleId} className="text-sm font-semibold">
                  {title}
                </h2>
                <button
                  type="button"
                  aria-label="Close"
                  onClick={() => dialogRef.current?.close()}
                  className={`${ROUND_BUTTON} h-6 w-6 text-sm`}
                >
                  ×
                </button>
              </header>
              {children}
            </div>
          </GlassPanel>
        </dialog>
      )}
    </div>
  );
}
