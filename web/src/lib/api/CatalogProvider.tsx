"use client";

import { createContext, useContext, useEffect, useState, type ReactNode } from "react";
import { fetchCatalog, type BlockOut, type ModelOut, type PipelineOut, type PrimitiveOut, type StageOut } from "./client";

const CatalogContext = createContext<Map<string, PrimitiveOut> | null>(null);
const StageCatalogContext = createContext<Map<string, StageOut> | null>(null);

/** Processing blocks and pipelines (algorithm groups) of the catalog, by name. */
export interface ProcessingCatalog {
  blocks: Map<string, BlockOut>;
  pipelines: Map<string, PipelineOut>;
}
const ProcessingCatalogContext = createContext<ProcessingCatalog | null>(null);
const ModelContext = createContext<ModelOut | null>(null);

const EMPTY_MODEL: ModelOut = {
  lanes: [],
  branches: [],
  notes: [],
  nodes: [],
  edges: [],
  chapters: [],
  unplaced: [],
  unused: [],
};

/** Loads the primitive catalog once; consumers see null until it arrives. */
export function CatalogProvider({ children }: { children: ReactNode }) {
  const [catalog, setCatalog] = useState<Map<string, PrimitiveOut> | null>(null);
  const [stages, setStages] = useState<Map<string, StageOut> | null>(null);
  const [processing, setProcessing] = useState<ProcessingCatalog | null>(null);
  const [model, setModel] = useState<ModelOut | null>(null);

  useEffect(() => {
    let cancelled = false;
    fetchCatalog()
      .then((data) => {
        if (cancelled) return;
        setCatalog(new Map(data.primitives.map((p) => [p.name, p])));
        setStages(new Map(data.stages.map((stage) => [stage.name, stage])));
        setProcessing({
          blocks: new Map(data.blocks.map((block) => [block.name, block])),
          pipelines: new Map(data.pipelines.map((pipeline) => [pipeline.name, pipeline])),
        });
        setModel(data.model);
      })
      .catch(() => {
        if (cancelled) return;
        setCatalog(new Map());
        setStages(new Map());
        setProcessing({ blocks: new Map(), pipelines: new Map() });
        setModel(EMPTY_MODEL);
      });
    return () => {
      cancelled = true;
    };
  }, []);

  return (
    <CatalogContext.Provider value={catalog}>
      <StageCatalogContext.Provider value={stages}>
        <ProcessingCatalogContext.Provider value={processing}>
          <ModelContext.Provider value={model}>{children}</ModelContext.Provider>
        </ProcessingCatalogContext.Provider>
      </StageCatalogContext.Provider>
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

/** The processing blocks and pipelines of the catalog; null until loaded. */
export function useProcessingCatalog() {
  return useContext(ProcessingCatalogContext);
}

/** The equation model of the catalog; null until loaded, empty lists when the catalog failed. */
export function useModelCatalog() {
  return useContext(ModelContext);
}
