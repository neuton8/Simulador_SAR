"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { PresetsMenu } from "@/components/presets/PresetsMenu";
import { GlassPanel } from "./GlassPanel";

const LINKS = [
  { href: "/signal", label: "Signal" },
  { href: "/antenna", label: "Antenna" },
  { href: "/scene", label: "Scene" },
  { href: "/processing", label: "Processing" },
] as const;

/** Class of a link inside a glass pill; the active one is highlighted. */
export function pillLinkClass(active: boolean): string {
  return `block rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
    active ? "bg-white/15 text-white" : "text-[var(--color-muted)] hover:text-white"
  }`;
}

export function NavPill() {
  const pathname = usePathname();
  return (
    <div className="fixed top-10 left-1/2 z-50 -translate-x-1/2">
      <GlassPanel as="nav" radius={999} className="px-2 py-1.5">
        <ul className="flex items-center gap-1">
          {LINKS.map(({ href, label }) => {
            const active = pathname === href;
            return (
              <li key={href}>
                <Link
                  href={href}
                  aria-current={active ? "page" : undefined}
                  className={pillLinkClass(active)}
                >
                  {label}
                </Link>
              </li>
            );
          })}
          <li aria-hidden className="mx-1 h-5 w-px bg-white/15" />
          <li>
            <PresetsMenu />
          </li>
        </ul>
      </GlassPanel>
    </div>
  );
}
