"use client";

import { useEffect, useRef, type ReactNode } from "react";

type Tag = "div" | "section" | "aside" | "nav";

interface GlassPanelProps {
  children: ReactNode;
  className?: string;
  radius?: number;
  as?: Tag;
}

/**
 * Glass chrome. The library decorates an empty background layer, so React never
 * reconciles the nodes it injects. It is loaded dynamically to keep SSR free of DOM access.
 */
export function GlassPanel({ children, className = "", radius = 24, as: Tag = "div" }: GlassPanelProps) {
  const layer = useRef<HTMLDivElement>(null);

  useEffect(() => {
    let cancelled = false;
    let destroy: (() => void) | undefined;
    import("@avenra/liquid-glass").then(({ createLiquidGlass }) => {
      if (cancelled || !layer.current) return;
      const handle = createLiquidGlass(layer.current, {
        radius,
        bezelWidth: 16,
        glassThickness: 60,
        refractiveIndex: 1.5,
        blur: 0.5,
        saturation: 1.3,
        specularSlope: 0.6,
      });
      destroy = () => handle.destroy();
    });
    return () => {
      cancelled = true;
      destroy?.();
    };
  }, [radius]);

  return (
    <Tag className={`relative isolate ${className}`} style={{ borderRadius: radius }}>
      <div
        ref={layer}
        aria-hidden
        className="pointer-events-none absolute inset-0 -z-10 isolate"
        style={{
          borderRadius: radius,
          background: "var(--glass-tint)",
          border: "1px solid var(--glass-border)",
          boxShadow: "0 10px 30px rgba(0,0,0,.35), inset 0 1px 2px rgba(255,255,255,.18)",
        }}
      />
      <div className="relative">{children}</div>
    </Tag>
  );
}
