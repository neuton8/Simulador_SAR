"use client";

import { useLayoutEffect, useRef } from "react";
import { Tex } from "@/components/equation/Tex";

/** KaTeX at 0.8em in a box of fixed height; scales down to fit the height (transform written to the DOM in a layout effect, no state) and fades the last 24px on the right. */
export function FitTex({ tex, height }: { tex: string; height: number }) {
  const inner = useRef<HTMLDivElement>(null);

  useLayoutEffect(() => {
    const element = inner.current;
    if (!element) return;
    const fit = () => {
      const natural = element.offsetHeight;
      const scale = natural > height ? height / natural : 1;
      element.style.transform = scale < 1 ? `scale(${scale})` : "none";
    };
    fit();
    const observer = new ResizeObserver(fit);
    observer.observe(element);
    return () => observer.disconnect();
  }, [tex, height]);

  return (
    <div
      className="overflow-hidden"
      style={{
        height,
        maskImage: "linear-gradient(to right, black calc(100% - 24px), transparent)",
        WebkitMaskImage: "linear-gradient(to right, black calc(100% - 24px), transparent)",
      }}
    >
      <div
        ref={inner}
        className="inline-block origin-top-left whitespace-nowrap"
        style={{ fontSize: "0.8em" }}
      >
        <Tex tex={tex} />
      </div>
    </div>
  );
}
