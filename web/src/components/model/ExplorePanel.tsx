"use client";

import type { ModelNodeKind, ModelOut, ReviewStatus } from "@/lib/api/client";
import { filtersActive, matchesFilters, matchesSearch, NO_FILTERS, type ExploreFilters } from "@/lib/model/index";

const KIND_LABEL: Record<ModelNodeKind, string> = { input: "Input", primitive: "Equation", step: "Stage step" };
const FIELD =
  "w-full rounded-lg border border-white/15 bg-white/5 px-2 py-1 text-xs outline-none focus:border-white/40";
const MAX_RESULTS = 12;

/** Explore mode: search, filters and the match count. */
export function ExplorePanel({
  model,
  lanes,
  query,
  filters,
  onQuery,
  onFilters,
  onSelect,
}: {
  model: ModelOut;
  /** Lane id -> title. */
  lanes: Map<string, string>;
  query: string;
  filters: ExploreFilters;
  onQuery: (q: string) => void;
  onFilters: (f: ExploreFilters) => void;
  onSelect: (id: string) => void;
}) {
  const searching = query.trim() !== "";
  const narrowed = searching || filtersActive(filters);
  const results = searching ? model.nodes.filter((n) => matchesSearch(n, query) && matchesFilters(n, filters)) : [];
  const matching = narrowed
    ? model.nodes.filter((n) => (!searching || matchesSearch(n, query)) && matchesFilters(n, filters)).length
    : model.nodes.length;
  return (
    <div className="space-y-3">
      <input
        type="search"
        value={query}
        onChange={(event) => onQuery(event.target.value)}
        placeholder="Search equations"
        aria-label="Search equations"
        className={FIELD}
      />
      {searching && (
        <ul className="max-h-40 space-y-0.5 overflow-y-auto">
          {results.length === 0 && <li className="text-xs text-[var(--color-muted)]">No match.</li>}
          {results.slice(0, MAX_RESULTS).map((node) => (
            <li key={node.id}>
              <button
                type="button"
                onClick={() => onSelect(node.id)}
                className="w-full rounded-lg px-2 py-1 text-left text-xs transition-colors hover:bg-white/10"
              >
                {node.title}
                <span className="text-[var(--color-muted)]">
                  {" "}
                  · {lanes.get(node.lane) ?? node.lane} · {KIND_LABEL[node.kind]}
                </span>
              </button>
            </li>
          ))}
          {results.length > MAX_RESULTS && (
            <li className="px-2 text-[11px] text-[var(--color-muted)]">
              {results.length - MAX_RESULTS} more; refine the search.
            </li>
          )}
        </ul>
      )}
      <div className="grid grid-cols-2 gap-2">
        <label className="space-y-1 text-[11px] text-[var(--color-muted)]">
          Review
          <select
            value={filters.review}
            onChange={(event) => onFilters({ ...filters, review: event.target.value as ReviewStatus | "any" })}
            className={FIELD}
          >
            <option value="any">Any</option>
            <option value="unreviewed">Unreviewed</option>
            <option value="ok">OK</option>
            <option value="issue">Issue</option>
          </select>
        </label>
        <label className="space-y-1 text-[11px] text-[var(--color-muted)]">
          Kind
          <select
            value={filters.kind}
            onChange={(event) => onFilters({ ...filters, kind: event.target.value as ModelNodeKind | "any" })}
            className={FIELD}
          >
            <option value="any">Any</option>
            <option value="input">Input</option>
            <option value="primitive">Equation</option>
            <option value="step">Stage step</option>
          </select>
        </label>
      </div>
      <div className="flex items-center justify-between gap-2">
        <label className="flex items-center gap-2 text-xs">
          <input
            type="checkbox"
            checked={filters.notesOnly}
            onChange={(event) => onFilters({ ...filters, notesOnly: event.target.checked })}
            className="h-3.5 w-3.5 accent-sky-400"
          />
          Has notes
        </label>
        <button
          type="button"
          disabled={!narrowed}
          onClick={() => {
            onQuery("");
            onFilters(NO_FILTERS);
          }}
          className="rounded-full border border-white/15 px-3 py-0.5 text-xs text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40 disabled:hover:border-white/15 disabled:hover:text-[var(--color-muted)]"
        >
          Clear
        </button>
      </div>
      {narrowed && (
        <p className="text-xs text-[var(--color-muted)]">
          {matching} of {model.nodes.length} nodes match
        </p>
      )}
      <p className="text-[11px] leading-relaxed text-[var(--color-muted)]">
        Hover a node for its direct inputs and outputs; click it for its whole chain. Click a lane title to collapse
        it.
      </p>
    </div>
  );
}
