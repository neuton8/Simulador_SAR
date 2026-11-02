"use client";

import Link from "next/link";
import { usePathname } from "next/navigation";
import { GlassPanel } from "./GlassPanel";
import { pillLinkClass } from "./NavPill";

/** Fixed pill at the top right of every page: opens the equation model page. */
export function ModelPill() {
  const active = usePathname() === "/model";
  return (
    <div className="fixed top-10 right-4 z-50">
      <GlassPanel radius={999} className="px-2 py-1.5">
        <Link href="/model" aria-current={active ? "page" : undefined} className={pillLinkClass(active)}>
          Model
        </Link>
      </GlassPanel>
    </div>
  );
}
