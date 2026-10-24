"use client";

import Link from "next/link";
import { useState } from "react";
import { NumberField } from "@/components/params/NumberField";
import { PlotCard } from "@/components/plots/PlotCard";
import type { SceneGeometryOut } from "@/lib/api/client";
import { MAX_TARGETS, type TargetUi } from "@/lib/scenario/targets";
import { TargetMap } from "./TargetMap";

interface TargetPlacementCardProps {
  targets: TargetUi[];
  geometry: SceneGeometryOut;
  onChange: (next: TargetUi[]) => void;
}

/** Interactive map plus numeric table to place the point targets of the raw data. */
export function TargetPlacementCard({ targets, geometry, onChange }: TargetPlacementCardProps) {
  const [selectedRaw, setSelected] = useState<number | null>(null);
  const [revision, setRevision] = useState(0);
  const [resetToken, setResetToken] = useState(0);
  const selected = selectedRaw !== null && selectedRaw < targets.length ? selectedRaw : null;

  const near = geometry.near_ground_range - geometry.ground_range;
  const far = geometry.far_ground_range - geometry.ground_range;

  /** Changes that come from the map remount the table rows, because NumberField copies its value once. */
  const fromMap = (next: TargetUi[]) => {
    setRevision((value) => value + 1);
    onChange(next);
  };

  const update = (index: number, patch: Partial<TargetUi>) =>
    onChange(targets.map((target, i) => (i === index ? { ...target, ...patch } : target)));

  const remove = (index: number) => {
    setRevision((value) => value + 1);
    setSelected(null);
    onChange(targets.filter((_, i) => i !== index));
  };

  const add = () => {
    setRevision((value) => value + 1);
    setSelected(targets.length);
    onChange([...targets, { alongTrackM: 0, crossTrackM: 0, amplitude: 1 }]);
  };

  return (
    <PlotCard
      title="Target placement"
      subtitle="Top view, true scale: place targets between the Near and Far edges of the footprint"
      primitives={["target_position", "beam_edge_angles", "ground_range", "footprint_boundary"]}
    >
      <div className="mb-2 flex flex-wrap items-center gap-2 text-xs">
        <button
          type="button"
          onClick={add}
          disabled={targets.length >= MAX_TARGETS}
          className="rounded-full border border-white/15 px-3 py-1 text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white disabled:opacity-40"
        >
          Add at centre
        </button>
        <button
          type="button"
          onClick={() => setResetToken((value) => value + 1)}
          className="rounded-full border border-white/15 px-3 py-1 text-[var(--color-muted)] transition-colors hover:border-white/40 hover:text-white"
        >
          Reset view
        </button>
        <span className="text-[var(--color-muted)]">
          {targets.length}/{MAX_TARGETS} targets
        </span>
        <Link href="/processing" className="ml-auto text-sky-300 hover:underline">
          View raw data
        </Link>
      </div>
      <TargetMap
        targets={targets}
        geometry={geometry}
        selected={selected}
        onSelect={setSelected}
        onChange={fromMap}
        resetToken={resetToken}
      />
      <div className="mt-4 space-y-2">
        {targets.map((target, index) => {
          const outside = target.crossTrackM < near || target.crossTrackM > far;
          return (
            <div
              key={`${revision}-${index}`}
              onClick={() => setSelected(index)}
              className={`rounded-lg p-2 ${selected === index ? "ring-1 ring-white/30" : ""}`}
            >
              <div className="grid grid-cols-[auto_1fr_1fr_1fr_auto] items-end gap-3">
                <span className="mb-2 flex h-5 w-5 items-center justify-center rounded-full bg-white/10 text-[11px] font-semibold">
                  {index + 1}
                </span>
                <NumberField
                  label="Along-track Δx"
                  unit="m"
                  value={target.alongTrackM}
                  onChange={(value) => update(index, { alongTrackM: value })}
                />
                <NumberField
                  label="Cross-track Δy"
                  unit="m"
                  value={target.crossTrackM}
                  onChange={(value) => update(index, { crossTrackM: value })}
                />
                <NumberField
                  label="Amplitude A0"
                  value={target.amplitude}
                  min={0}
                  onChange={(value) => update(index, { amplitude: value })}
                />
                <button
                  type="button"
                  onClick={(event) => {
                    event.stopPropagation();
                    remove(index);
                  }}
                  disabled={targets.length <= 1}
                  className="mb-1.5 text-xs text-[var(--color-muted)] hover:text-white disabled:opacity-40"
                >
                  Remove
                </button>
              </div>
              {outside && (
                <p className="mt-1 text-xs text-amber-300">
                  Outside the footprint (Δy from {Math.ceil(near)} to {Math.floor(far)} m): the raw data will not run.
                </p>
              )}
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-xs text-[var(--color-muted)]">
        Allowed cross-track Δy: {Math.ceil(near)} to {Math.floor(far)} m (footprint near/far edges of the current
        Scene); any along-track Δx. Offsets are from the scene centre (0, G).
      </p>
    </PlotCard>
  );
}
