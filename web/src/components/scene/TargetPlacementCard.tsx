"use client";

import Link from "next/link";
import { useState } from "react";
import { CheckboxField } from "@/components/params/CheckboxField";
import { NumberField } from "@/components/params/NumberField";
import { PlotCard } from "@/components/plots/PlotCard";
import { useScenarioLocked } from "@/lib/jobStore";
import type { RawDataGridOut, SceneGeometryOut } from "@/lib/api/client";
import type { FlightUi } from "@/lib/scenario/flight";
import type { Radiometry } from "@/lib/scenario/linkBudget";
import {
  DEFAULT_RCS_DBSM,
  MAX_TARGETS,
  RCS_RANGE_DBSM,
  dbsmToSquareMeters,
  type TargetUi,
} from "@/lib/scenario/targets";
import { formatSamples, toSI } from "@/lib/units";
import { TargetMap } from "./TargetMap";

interface TargetPlacementCardProps {
  targets: TargetUi[];
  geometry: SceneGeometryOut;
  onChange: (next: TargetUi[]) => void;
  flight: FlightUi;
  grid?: RawDataGridOut;
  gridError?: string;
  velocityMps: number;
  onFlightChange: (next: FlightUi) => void;
  /** Which strength field the rows edit: σ in dBsm (radar equation) or A0 (normalized). */
  radiometry: Radiometry;
}

/** km with three decimals, or "—" for a null (a curved track has no flight window). */
const km = (m: number | null) => (m === null ? "—" : (m / 1e3).toFixed(3));

/** Interactive map plus numeric table to place the point targets of the raw data. */
export function TargetPlacementCard({
  targets,
  geometry,
  onChange,
  flight,
  grid,
  gridError,
  velocityMps,
  onFlightChange,
  radiometry,
}: TargetPlacementCardProps) {
  const locked = useScenarioLocked();
  const [selectedRaw, setSelected] = useState<number | null>(null);
  const [revision, setRevision] = useState(0);
  const [resetToken, setResetToken] = useState(0);
  // Remounts the Start/Stop fields when the map or the Auto toggle changes them.
  const [flightRevision, setFlightRevision] = useState(0);
  const selected = selectedRaw !== null && selectedRaw < targets.length ? selectedRaw : null;

  const near = geometry.near_ground_range - geometry.ground_range;
  const far = geometry.far_ground_range - geometry.ground_range;

  /** Changes that come from the map remount the table rows, because NumberField copies its value once. */
  const fromMap = (next: TargetUi[]) => {
    setRevision((value) => value + 1);
    onChange(next);
  };

  /** Grid result of target `index`, only while it still matches the target shown. */
  const info = (index: number) => {
    const entry = grid?.targets[index];
    const target = targets[index];
    return entry &&
      entry.along_track === target.alongTrackM &&
      entry.cross_track === target.crossTrackM &&
      entry.rcs === dbsmToSquareMeters(target.rcsDbsm)
      ? entry
      : undefined;
  };

  const toggleAuto = (auto: boolean) => {
    setFlightRevision((value) => value + 1);
    if (auto || !grid || grid.auto_flight_start === null || grid.auto_flight_stop === null) {
      onFlightChange({ ...flight, auto });
      return;
    }
    onFlightChange({
      auto: false,
      startKm: Math.floor(grid.auto_flight_start) / 1e3,
      stopKm: Math.ceil(grid.auto_flight_stop) / 1e3,
    });
  };

  const fromMapFlight = (startM: number, stopM: number) => {
    setFlightRevision((value) => value + 1);
    onFlightChange({ auto: false, startKm: startM / 1e3, stopKm: stopM / 1e3 });
  };

  const flightLength = grid && grid.flight_stop !== null && grid.flight_start !== null ? grid.flight_stop - grid.flight_start : 0;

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
    onChange([...targets, { alongTrackM: 0, crossTrackM: 0, amplitude: 1, rcsDbsm: DEFAULT_RCS_DBSM }]);
  };

  return (
    <PlotCard
      title="Target placement"
      subtitle="Top view, true scale: place targets between the Near and Far edges of the footprint"
      primitives={[
        "target_position",
        "beam_edge_angles",
        "ground_range",
        "footprint_boundary",
        "flight_pulse_window",
        "main_lobe_interval",
      ]}
    >
      <div className="mb-3 rounded-lg bg-white/5 p-3">
        <div className="flex flex-wrap items-end gap-3">
          <CheckboxField
            label="Auto flight"
            description="Covers every target's azimuth main lobe"
            checked={flight.auto}
            onChange={toggleAuto}
          />
          {flight.auto ? (
            <span className="text-xs tabular-nums">
              {grid ? `x from ${km(grid.auto_flight_start)} to ${km(grid.auto_flight_stop)} km` : "…"}
            </span>
          ) : (
            <>
              <div className="w-36">
                <NumberField
                  key={`start-${flightRevision}`}
                  label="Start x"
                  unit="km"
                  value={flight.startKm}
                  range={[-1000, flight.stopKm - 0.001]}
                  onChange={(value) => onFlightChange({ ...flight, startKm: value })}
                />
              </div>
              <div className="w-36">
                <NumberField
                  key={`stop-${flightRevision}`}
                  label="Stop x"
                  unit="km"
                  value={flight.stopKm}
                  range={[flight.startKm + 0.001, 1000]}
                  onChange={(value) => onFlightChange({ ...flight, stopKm: value })}
                />
              </div>
            </>
          )}
          {grid && (
            <span className="text-xs text-[var(--color-muted)] tabular-nums">
              Flight {km(flightLength)} km · {(flightLength / velocityMps).toFixed(2)} s · raw data{" "}
              {grid.num_pulses} × {grid.num_samples} samples
              {grid.num_pulses * grid.num_samples > grid.background_limit ? (
                <span className="text-rose-300">
                  {" "}
                  · over the {formatSamples(grid.background_limit)}-sample cap: set a presum on the Raw data block or shorten the flight
                </span>
              ) : (
                grid.num_pulses * grid.num_samples > grid.sample_limit && (
                  <span className="text-amber-300">
                    {" "}
                    · over the {formatSamples(grid.sample_limit)}-sample live cap: Processing runs it in the background with static views (a presum
                    on the Raw data block keeps it live)
                  </span>
                )
              )}
            </span>
          )}
        </div>
        {gridError && <p className="mt-2 text-xs text-amber-300">{gridError} The raw data will not run.</p>}
      </div>
      <div className="mb-2 flex flex-wrap items-center gap-2 text-xs">
        <button
          type="button"
          onClick={add}
          disabled={locked || targets.length >= MAX_TARGETS}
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
        flight={
          flight.auto
            ? grid && grid.auto_flight_start !== null && grid.auto_flight_stop !== null
              ? { start: grid.auto_flight_start, stop: grid.auto_flight_stop }
              : null
            : { start: toSI("along_track", flight.startKm), stop: toSI("along_track", flight.stopKm) }
        }
        flightEditable={!flight.auto}
        onFlightChange={fromMapFlight}
        illumination={targets.map((_, i) => {
          const t = info(i);
          return t && t.illumination_start !== null && t.illumination_end !== null
            ? { start: t.illumination_start, end: t.illumination_end }
            : undefined;
        })}
      />
      <div className="mt-4 space-y-2">
        {targets.map((target, index) => {
          const outside = target.crossTrackM < near || target.crossTrackM > far;
          const seen = info(index);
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
                {radiometry === "radar_equation" ? (
                  <NumberField
                    key={radiometry}
                    label="RCS σ"
                    unit="dBsm"
                    value={target.rcsDbsm}
                    range={RCS_RANGE_DBSM}
                    onChange={(value) => update(index, { rcsDbsm: value })}
                  />
                ) : (
                  <NumberField
                    key={radiometry}
                    label="Amplitude A0"
                    value={target.amplitude}
                    min={0}
                    onChange={(value) => update(index, { amplitude: value })}
                  />
                )}
                <button
                  type="button"
                  onClick={(event) => {
                    event.stopPropagation();
                    remove(index);
                  }}
                  disabled={locked || targets.length <= 1}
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
              {seen && (
                <p className="mt-1 text-xs tabular-nums">
                  <span className={seen.aperture_fraction === 1 ? "text-emerald-300" : "text-amber-300"}>
                    Aperture {(seen.aperture_fraction * 100).toFixed(1)} %
                  </span>
                  <span className="text-[var(--color-muted)]">
                    {" "}
                    · seen from x = {km(seen.illumination_start)} to {km(seen.illumination_end)} km
                  </span>
                  {seen.snr_in !== null && seen.image_snr !== null && (
                    <span className="text-[var(--color-muted)]">
                      {" "}
                      · SNR_in {seen.snr_in.toFixed(1)} dB · image SNR {seen.image_snr.toFixed(1)} dB
                    </span>
                  )}
                  {grid &&
                    grid.flight_start !== null &&
                    grid.flight_stop !== null &&
                    (target.alongTrackM < grid.flight_start || target.alongTrackM > grid.flight_stop) && (
                    <span className="text-amber-300">
                      {" "}
                      · its zero-Doppler position is outside the flight, so it focuses outside the image
                    </span>
                  )}
                </p>
              )}
            </div>
          );
        })}
      </div>
      <p className="mt-3 text-xs text-[var(--color-muted)]">
        Allowed cross-track Δy: {Math.ceil(near)} to {Math.floor(far)} m (footprint near/far edges of the current
        Scene); any along-track Δx. Offsets are from the scene centre (0, G). Strength: σ in dBsm (radar equation) or
        A0 (normalized), as set on the Link budget card.
      </p>
      <p className="mt-2 text-xs text-[var(--color-muted)]">
        Start/Stop: platform positions between which pulses are recorded (drag them in Manual). Bars under the
        targets: platform x that sees each target in the azimuth main lobe; green inside the flight, amber cut
        (coarser azimuth resolution), gray outside. A target focuses at its own x (zero Doppler).
      </p>
    </PlotCard>
  );
}
