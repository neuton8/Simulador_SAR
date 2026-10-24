"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { fetchCatalog, type PrimitiveOut } from "./client";

const CatalogContext = createContext<Map<string, PrimitiveOut> | null>(null);

/** Loads the primitive catalog once; consumers see null until it arrives. */
export function CatalogProvider({ children }: { children: ReactNode }) {
  const [catalog, setCatalog] = useState<Map<string, PrimitiveOut> | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchCatalog()
      .then((data) => {
        if (!cancelled) setCatalog(new Map(data.primitives.map((p) => [p.name, p])));
      })
      .catch(() => {
        if (!cancelled) setCatalog(new Map());
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return <CatalogContext.Provider value={catalog}>{children}</CatalogContext.Provider>;
}

export function useCatalog() {
  return useContext(CatalogContext);
}
