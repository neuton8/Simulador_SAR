"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { GlassPanel } from "./GlassPanel";

const LINKS = [
  { href: "/signal", label: "Signal" },
  { href: "/scene", label: "Scene" },
  { href: "/processing", label: "Processing" },
] as const;

export function NavPill() {
  const pathname = usePathname();
  return (
    <div className="fixed top-4 left-1/2 z-50 -translate-x-1/2">
      <GlassPanel as="nav" radius={999} className="px-2 py-1.5">
        <ul className="flex items-center gap-1">
          {LINKS.map(({ href, label }) => {
            const active = pathname === href;
            return (
              <li key={href}>
                <Link
                  href={href}
                  aria-current={active ? "page" : undefined}
                  className={`block rounded-full px-4 py-1.5 text-sm font-medium transition-colors ${
                    active ? "bg-white/15 text-white" : "text-[var(--color-muted)] hover:text-white"
                  }`}
                >
                  {label}
                </Link>
              </li>
            );
          })}
        </ul>
      </GlassPanel>
    </div>
  );
}
