"use client";

import { useEffect, useRef, useState, type ReactNode } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";

interface HelpPopoverProps {
  /** Accessible name of the "?" button. */
  label: string;
  /** Smaller button for inline labels. */
  compact?: boolean;
  /** Tailwind width classes of the popover panel. */
  widthClass?: string;
  children: ReactNode;
}

/** Small "?" button that opens a glass popover; Escape or a click outside closes it. */
export function HelpPopover({ label, compact = false, widthClass = "w-[28rem]", children }: HelpPopoverProps) {
  const [open, setOpen] = useState(false);
  const rootRef = useRef<HTMLDivElement>(null);

  useEffect(() => {
    if (!open) return;
    const onKey = (event: KeyboardEvent) => {
      if (event.key === "Escape") setOpen(false);
    };
    const onDown = (event: MouseEvent) => {
      if (rootRef.current && !rootRef.current.contains(event.target as Node)) setOpen(false);
    };
    document.addEventListener("keydown", onKey);
    document.addEventListener("mousedown", onDown);
    return () => {
      document.removeEventListener("keydown", onKey);
      document.removeEventListener("mousedown", onDown);
    };
  }, [open]);

  return (
    <div ref={rootRef} className="relative z-30">
      <button
        type="button"
        aria-label={label}
        aria-expanded={open}
        onClick={() => setOpen((value) => !value)}
        className={`flex items-center justify-center rounded-full border border-white/20 font-semibold text-[var(--color-muted)] transition-colors hover:border-white/50 hover:text-white ${
          compact ? "h-4 w-4 text-[10px]" : "h-6 w-6 text-xs"
        }`}
      >
        ?
      </button>
      {open && (
        <div className={`absolute right-0 max-w-[85vw] ${widthClass} ${compact ? "top-6" : "top-8"}`}>
          <GlassPanel radius={20}>
            <div className="max-h-[60vh] space-y-5 overflow-auto rounded-[20px] bg-[#080b12]/92 p-4 text-sm backdrop-blur-md">
              {children}
            </div>
          </GlassPanel>
        </div>
      )}
    </div>
  );
}
