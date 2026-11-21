"use client";

import { useRouter, useSearchParams } from "next/navigation";
import { useCallback, useEffect, useMemo, useState, type ReactNode } from "react";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { pillLinkClass } from "@/components/glass/NavPill";
import { useCatalog, useModelCatalog, useStageCatalog } from "@/lib/api/CatalogProvider";
import type { ModelOut } from "@/lib/api/client";
import { sameOptions, scenarioBranches, type ActiveBranches } from "@/lib/model/branches";
import { indexModel, NO_FILTERS, type ExploreFilters } from "@/lib/model/index";
import { layoutModel } from "@/lib/model/layout";
import { lightModel } from "@/lib/model/lighting";
import { modelUrl, parseModelUrl, type ModelMode } from "@/lib/model/urlState";
import { useScenario } from "@/lib/scenario/scenarioStore";
import { AuditGuide } from "./AuditGuide";
import { DetailsPanel } from "./DetailsPanel";
import { ExplorePanel } from "./ExplorePanel";
import { toModelFlow } from "./flow";
import { LegendCard } from "./LegendCard";
import { ModelCanvas } from "./ModelCanvas";
import { StoryView } from "./StoryView";

const FRAME =
  "fixed inset-x-4 top-24 bottom-4 overflow-hidden rounded-2xl border border-white/10 bg-[var(--color-canvas)]";
const NO_OVERRIDES: ActiveBranches = {};
const NO_LANES: ReadonlySet<string> = new Set();

function Message({ children }: { children: ReactNode }) {
  return (
    <div className={`${FRAME} flex items-center justify-center text-sm text-[var(--color-muted)]`}>{children}</div>
  );
}

/** The /model page: the equation model drawn in lanes, in Story or Explore mode. */
export function ModelWorkspace() {
  const model = useModelCatalog();
  if (model === null) return <Message>Loading the equation model…</Message>;
  if (model.nodes.length === 0) return <Message>The equation model is unavailable (the API did not answer).</Message>;
  return <ModelView model={model} />;
}

function ModelView({ model }: { model: ModelOut }) {
  const router = useRouter();
  const params = useSearchParams();
  const catalog = useCatalog();
  const stages = useStageCatalog();
  const scenario = useScenario();
  const index = useMemo(() => indexModel(model), [model]);
  const url = parseModelUrl(params, model);
  const chapter = Math.max(
    0,
    model.chapters.findIndex((c) => c.id === url.chapter),
  );

  const [hovered, setHovered] = useState<string | null>(null);
  const [noteFocus, setNoteFocus] = useState<{ chapter: string; id: string } | null>(null);
  const [collapsed, setCollapsed] = useState<ReadonlySet<string>>(NO_LANES);
  const [query, setQuery] = useState("");
  const [filters, setFilters] = useState<ExploreFilters>(NO_FILTERS);
  const [allEdges, setAllEdges] = useState(false);
  const [overrides, setOverrides] = useState<{ key: string; values: ActiveBranches }>({
    key: "",
    values: NO_OVERRIDES,
  });
  // A page opened on a node (a "Show in model" link) centres it; one opened in Explore fits the whole graph.
  const [pan, setPan] = useState<{ id: string; key: number } | null>(() =>
    url.mode === "explore" && url.node ? { id: url.node, key: 1 } : null,
  );
  const [fitAllKey, setFitAllKey] = useState(() => (url.mode === "explore" && !url.node ? 1 : 0));

  const base = useMemo(() => scenarioBranches(scenario), [scenario]);
  const baseKey = JSON.stringify(base);
  const effectiveOverrides = overrides.key === baseKey ? overrides.values : NO_OVERRIDES;
  const active: ActiveBranches = useMemo(() => ({ ...base, ...effectiveOverrides }), [base, effectiveOverrides]);
  const note = noteFocus !== null && noteFocus.chapter === url.chapter ? noteFocus.id : null;
  const drawnCollapsed = url.mode === "explore" ? collapsed : NO_LANES;

  const navigate = useCallback(
    (next: Partial<{ mode: ModelMode; chapter: string; node: string | null }>, replace?: boolean) => {
      const href = modelUrl({ mode: url.mode, chapter: url.chapter, node: url.node, ...next });
      if (replace) router.replace(href, { scroll: false });
      else router.push(href, { scroll: false });
    },
    [router, url.mode, url.chapter, url.node],
  );

  const selectNode = (id: string, withPan: boolean) => {
    navigate({ node: id });
    if (withPan) setPan((previous) => ({ id, key: (previous?.key ?? 0) + 1 }));
  };
  const clearNode = () => {
    if (url.node !== null) navigate({ node: null });
  };
  const setMode = (mode: ModelMode) => {
    if (mode === url.mode) return;
    setHovered(null);
    navigate({ mode });
    if (mode === "explore") {
      if (url.node === null) setFitAllKey((key) => key + 1);
      else {
        const id = url.node;
        setPan((previous) => ({ id, key: (previous?.key ?? 0) + 1 }));
      }
    }
  };
  const toggleLane = (laneId: string) => {
    const collapsing = !collapsed.has(laneId);
    const next = new Set(collapsed);
    if (collapsing) next.add(laneId);
    else next.delete(laneId);
    setCollapsed(next);
    if (collapsing && url.node !== null && index.nodes.get(url.node)?.lane === laneId) navigate({ node: null });
  };
  const setOption = (branch: string, option: string) => {
    const values: Record<string, readonly string[]> = { ...effectiveOverrides };
    if (sameOptions(base[branch], [option])) delete values[branch];
    else values[branch] = [option];
    setOverrides({ key: baseKey, values });
  };

  // Escape clears the selection and the focused note; StoryView owns the arrow keys.
  useEffect(() => {
    const onKeyDown = (event: KeyboardEvent) => {
      if (event.key === "Escape") {
        setNoteFocus(null);
        if (url.node !== null) {
          router.push(modelUrl({ mode: url.mode, chapter: url.chapter, node: null }), { scroll: false });
        }
      }
    };
    window.addEventListener("keydown", onKeyDown);
    return () => window.removeEventListener("keydown", onKeyDown);
  }, [router, url.mode, url.chapter, url.node]);

  const layout = useMemo(() => layoutModel(model, index, drawnCollapsed), [model, index, drawnCollapsed]);
  const lights = useMemo(
    () =>
      lightModel(model, index, {
        mode: url.mode,
        chapter,
        note,
        selected: url.node,
        hovered,
        query,
        filters,
        active,
        allEdges,
      }),
    [model, index, url.mode, chapter, note, url.node, hovered, query, filters, active, allEdges],
  );
  const flow = useMemo(
    () => toModelFlow({ model, index, layout, lights, catalog, stages, collapsible: url.mode === "explore" }),
    [model, index, layout, lights, catalog, stages, url.mode],
  );
  const chapterNodes = useMemo(() => model.chapters[chapter]?.nodes ?? [], [model, chapter]);
  const laneTitles = useMemo(() => new Map(model.lanes.map((lane) => [lane.id, lane.title])), [model]);
  const selected = url.node !== null ? index.nodes.get(url.node) : undefined;

  if (url.mode === "story") {
    // The mode toggle lives in StoryView's bar; going to Explore goes through setMode (hover reset, pan or fit).
    const storyNavigate = (next: Partial<{ mode: ModelMode; chapter: string; node: string | null }>, replace?: boolean) => {
      if (next.mode !== undefined && next.mode !== url.mode) setMode(next.mode);
      else navigate(next, replace);
    };
    return (
      <div className={FRAME}>
        <StoryView
          model={model}
          index={index}
          chapter={chapter}
          nodeId={url.node}
          active={active}
          base={base}
          catalog={catalog}
          stages={stages}
          note={note}
          onNote={(id) => setNoteFocus(id === null ? null : { chapter: url.chapter, id })}
          navigate={storyNavigate}
          legend={
            <LegendCard
              model={model}
              active={active}
              base={base}
              onOption={setOption}
              onReset={() => setOverrides({ key: baseKey, values: NO_OVERRIDES })}
              catalog={catalog}
              allEdges={allEdges}
              onAllEdges={setAllEdges}
              showAllEdges={false}
            />
          }
        />
      </div>
    );
  }

  return (
    <div className={FRAME}>
      <ModelCanvas
        nodes={flow.nodes}
        edges={flow.edges}
        mode={url.mode}
        chapterNodes={chapterNodes}
        chapterKey={`${url.mode}:${url.chapter}`}
        pan={pan}
        fitAllKey={fitAllKey}
        detailsOpen={selected !== undefined}
        onNodeClick={(id) => selectNode(id, false)}
        onNodeHover={setHovered}
        onPaneClick={clearNode}
        onToggleLane={toggleLane}
        onChipClick={(id) => selectNode(id, true)}
      />
      <div className="pointer-events-none absolute top-3 bottom-3 left-3 z-10 flex w-[21rem] flex-col gap-3">
        <div className="pointer-events-auto">
          <GlassPanel radius={20}>
            <div className="space-y-3 p-3">
              <div className="flex gap-1" role="group" aria-label="Mode">
                {(["story", "explore"] as const).map((mode) => (
                  <button
                    key={mode}
                    type="button"
                    aria-pressed={url.mode === mode}
                    onClick={() => setMode(mode)}
                    className={pillLinkClass(url.mode === mode)}
                  >
                    {mode === "story" ? "Story" : "Explore"}
                  </button>
                ))}
              </div>
              <div className="max-h-[52vh] overflow-y-auto pr-1">
                <ExplorePanel
                  model={model}
                  lanes={laneTitles}
                  query={query}
                  filters={filters}
                  onQuery={setQuery}
                  onFilters={setFilters}
                  onSelect={(id) => selectNode(id, true)}
                />
              </div>
            </div>
          </GlassPanel>
        </div>
        <div className="pointer-events-auto mt-auto">
          <GlassPanel radius={20}>
            <div className="p-3">
              <LegendCard
                model={model}
                active={active}
                base={base}
                onOption={setOption}
                onReset={() => setOverrides({ key: baseKey, values: NO_OVERRIDES })}
                catalog={catalog}
                allEdges={allEdges}
                onAllEdges={setAllEdges}
              />
            </div>
          </GlassPanel>
        </div>
      </div>
      <div className="absolute bottom-[104px] z-10" style={{ right: selected ? "calc(25.5rem + 15px)" : "15px" }}>
        <AuditGuide node={selected} catalog={catalog} stages={stages} />
      </div>
      {selected && (
        <div className="absolute top-3 right-3 bottom-3 z-10 w-[24rem]">
          <GlassPanel radius={20}>
            <div className="max-h-[calc(100dvh-8.5rem)] overflow-y-auto rounded-[20px] bg-[#080b12]/60 p-4">
              <DetailsPanel
                node={selected}
                model={model}
                index={index}
                active={active}
                catalog={catalog}
                stages={stages}
                onSelect={(id) => selectNode(id, true)}
                onClose={clearNode}
              />
            </div>
          </GlassPanel>
        </div>
      )}
    </div>
  );
}
