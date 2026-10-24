"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { fetchCatalog, type PrimitiveOut, type StageOut } from "./client";

const CatalogContext = createContext<Map<string, PrimitiveOut> | null>(null);
const StageCatalogContext = createContext<Map<string, StageOut> | null>(null);

/** Loads the primitive catalog once; consumers see null until it arrives. */
export function CatalogProvider({ children }: { children: ReactNode }) {
  const [catalog, setCatalog] = useState<Map<string, PrimitiveOut> | null>(null);
  const [stages, setStages] = useState<Map<string, StageOut> | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchCatalog()
      .then((data) => {
        if (cancelled) return;
        setCatalog(new Map(data.primitives.map((p) => [p.name, p])));
        setStages(new Map(data.stages.map((stage) => [stage.name, stage])));
      })
      .catch(() => {
        if (cancelled) return;
        setCatalog(new Map());
        setStages(new Map());
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <CatalogContext.Provider value={catalog}>
      <StageCatalogContext.Provider value={stages}>{children}</StageCatalogContext.Provider>
    </CatalogContext.Provider>
  );
}

export function useCatalog() {
  return useContext(CatalogContext);
}

/** The catalog stages by name, with their step-by-step explanations; null until loaded. */
export function useStageCatalog() {
  return useContext(StageCatalogContext);
}
