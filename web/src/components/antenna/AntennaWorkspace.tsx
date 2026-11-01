"use client";

import { useState } from "react";
import { ExplainButton } from "@/components/equation/ExplainButton";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { BeamPatternCard } from "@/components/scene/BeamPatternCard";
import { ANTENNA_METRIC_HELP } from "@/lib/help/antennaHelp";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import {
  setAntennaParams,
  useHydrated,
  useScenario,
  useScenarioRevision,
} from "@/lib/scenario/scenarioStore";
import { useAntennaDesign } from "@/lib/useAntennaDesign";
import { useAntennaPattern } from "@/lib/useAntennaPattern";
import { useDebouncedValue } from "@/lib/useDebouncedValue";
import type { AntennaPlaneOut } from "@/lib/api/client";
import { AntennaParameterPanel } from "./AntennaParameterPanel";
import { PlaneCard } from "./PlaneCard";

const DEG = 180 / Math.PI;

/** "±a°, ±b°" for the grating lobes of one plane (the angles are symmetric). */
function gratingAngles(out: AntennaPlaneOut): string {
  return out.grating_lobes
    .filter((angle) => angle > 0)
    .map((angle) => `±${(angle * DEG).toFixed(1)}°`)
    .join(", ");
}

export function AntennaWorkspace() {
  const { antenna, scene } = useScenario();
  const hydrated = useHydrated();
  const revision = useScenarioRevision();
  const [formRevision, setFormRevision] = useState(0);
  const debouncedAntenna = useDebouncedValue(antenna, 300);
  const debouncedScene = useDebouncedValue(scene, 300);
  const { design, error, loading } = useAntennaDesign(debouncedAntenna);
  const { pattern, error: patternError } = useAntennaPattern(debouncedScene, debouncedAntenna);

  /** Saves an antenna changed outside the sidebar fields and remounts the sidebar so its NumberFields show it. */
  const replaceAntenna = (next: AntennaUiParams) => {
    setAntennaParams(next);
    setFormRevision((r) => r + 1);
  };

  const gratingWarnings = design
    ? (["azimuth", "elevation"] as const)
        .filter((plane) => design[plane].grating_lobes.length > 0)
        .map((plane) => `${gratingAngles(design[plane])} (${plane})`)
    : [];

  return (
    <div className="grid gap-6 px-6 pt-32 pb-10 lg:grid-cols-[320px_1fr]">
      <div className="self-start lg:sticky lg:top-24">
        {/* NumberField copies its value into state once; remount after hydration and after a preset so the values show. */}
        <AntennaParameterPanel
          key={`${hydrated ? "stored" : "default"}-${revision}-${formRevision}`}
          value={antenna}
          onChange={setAntennaParams}
          onReplace={replaceAntenna}
          design={design}
        />
      </div>
      <div className="min-w-0 space-y-6">
        {(error || loading) && (
          <GlassPanel radius={16} className="px-4 py-3 text-sm">
            {error ? (
              <span className="text-amber-300">
                {error} <span className="text-[var(--color-muted)]">Showing the last valid result.</span>
              </span>
            ) : (
              <span className="text-[var(--color-muted)]">Updating…</span>
            )}
          </GlassPanel>
        )}
        <div className="grid gap-6 xl:grid-cols-2">
          <PlaneCard
            plane="azimuth"
            mode={debouncedAntenna.mode}
            ui={antenna.azimuth}
            out={design?.azimuth}
            onChange={(next) => replaceAntenna({ ...antenna, azimuth: next })}
          />
          <PlaneCard
            plane="elevation"
            mode={debouncedAntenna.mode}
            ui={antenna.elevation}
            out={design?.elevation}
            onChange={(next) => replaceAntenna({ ...antenna, elevation: next })}
          />
        </div>
        {design && (
          <GlassPanel radius={24} className="p-5">
            <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm md:grid-cols-4">
              <div>
                <dt className="text-xs text-[var(--color-muted)]">Wavelength λ</dt>
                <dd className="font-medium tabular-nums">{(design.wavelength * 100).toFixed(3)} cm</dd>
              </div>
              <div>
                <dt className="flex items-center gap-1 text-xs text-[var(--color-muted)]">
                  Directivity D
                  <ExplainButton title="Directivity D" help={ANTENNA_METRIC_HELP.directivity} />
                </dt>
                <dd className="font-medium tabular-nums">
                  {design.directivity.toFixed(1)} dBi{" "}
                  <span className="text-xs font-normal text-[var(--color-muted)]">
                    aperture formula, information only
                  </span>
                </dd>
              </div>
            </dl>
            {gratingWarnings.length > 0 && (
              <p className="mt-3 text-sm text-amber-300">
                Grating lobes at {gratingWarnings.join(", ")} are not simulated: the echo uses the main lobe
                only.
              </p>
            )}
          </GlassPanel>
        )}
        {pattern ? (
          <BeamPatternCard pattern={pattern} />
        ) : (
          patternError && <p className="text-sm text-amber-300">Beam pattern: {patternError}</p>
        )}
      </div>
    </div>
  );
}
