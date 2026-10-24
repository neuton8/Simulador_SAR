"use client";

import dynamic from "next/dynamic";
import { useMemo, useState } from "react";
import { LinePlot, type Series } from "@/components/plots/LinePlot";
import { PlotCard } from "@/components/plots/PlotCard";
import type { AntennaPatternOut } from "@/lib/api/client";
import type { PatternScale } from "./BeamPattern3D";

const BeamPattern3D = dynamic(() => import("./BeamPattern3D").then((module) => module.BeamPattern3D), {
  ssr: false,
  loading: () => (
    <div className="flex h-[360px] items-center justify-center rounded-xl border border-white/10 bg-[var(--color-canvas)] text-sm text-[var(--color-muted)]">
      Loading 3D pattern…
    </div>
  ),
});

const SKY = "#38bdf8";
const ROSE = "#f472b6";
const DEG = 180 / Math.PI;

/** Cut through the centre of the pattern in dB, null where the main-lobe-only pattern is zero. */
function toDb(weights: number[]): (number | null)[] {
  return weights.map((w) => (w > 0 ? 20 * Math.log10(w) : null));
}

interface BeamPatternCardProps {
  pattern: AntennaPatternOut;
}

/** The beam pattern the raw data uses: 3D lobe surface plus the azimuth and elevation cuts. */
export function BeamPatternCard({ pattern }: BeamPatternCardProps) {
  const [scale, setScale] = useState<PatternScale>("db");

  const cuts = useMemo(() => {
    const centerRow = Math.floor(pattern.elevation_angles.length / 2);
    const centerColumn = Math.floor(pattern.azimuth_angles.length / 2);
    return {
      azimuth: [
        {
          label: "azimuth cut",
          color: SKY,
          x: pattern.azimuth_angles,
          y: toDb(pattern.pattern[centerRow]),
        },
      ] satisfies Series[],
      elevation: [
        {
          label: "elevation cut",
          color: ROSE,
          x: pattern.elevation_angles,
          y: toDb(pattern.pattern.map((row) => row[centerColumn])),
        },
      ] satisfies Series[],
    };
  }, [pattern]);

  const halfPower = (beamwidth: number) => [
    { x: -beamwidth / 2, label: "−θbw/2" },
    { x: beamwidth / 2, label: "θbw/2" },
  ];

  return (
    <PlotCard
      title="Antenna beam pattern (two-way)"
      subtitle="The weight w applied to every echo of the raw data · axes normalised per plane"
      primitives={["sinc_beam_pattern", "two_way_pattern", "sinc_support_angle", "beamwidth"]}
    >
      <div className="mb-2 flex items-center gap-2 text-xs">
        <span className="text-[var(--color-muted)]">Height</span>
        {(["db", "linear"] as const).map((option) => (
          <button
            key={option}
            type="button"
            onClick={() => setScale(option)}
            aria-pressed={scale === option}
            className={`rounded-full border px-2.5 py-0.5 ${
              scale === option
                ? "border-white/40 text-white"
                : "border-white/15 text-[var(--color-muted)] hover:text-white"
            }`}
          >
            {option === "db" ? "dB" : "Linear"}
          </button>
        ))}
        <span className="ml-auto text-[var(--color-muted)]">
          θbw az {(pattern.azimuth_beamwidth * DEG).toFixed(2)}° · el {(pattern.elevation_beamwidth * DEG).toFixed(2)}°
        </span>
      </div>
      <div className="grid gap-4 lg:grid-cols-[3fr_2fr]">
        <BeamPattern3D pattern={pattern} scale={scale} />
        <div className="space-y-3">
          <LinePlot
            series={cuts.azimuth}
            xLabel="θaz (°)"
            yLabel="w (dB)"
            xScale={DEG}
            yDomain={[-40, 0]}
            hLines={[{ y: -6.02, label: "−6 dB" }]}
            vLines={halfPower(pattern.azimuth_beamwidth)}
            height={170}
          />
          <LinePlot
            series={cuts.elevation}
            xLabel="θel (°)"
            yLabel="w (dB)"
            xScale={DEG}
            yDomain={[-40, 0]}
            hLines={[{ y: -6.02, label: "−6 dB" }]}
            vLines={halfPower(pattern.elevation_beamwidth)}
            height={170}
          />
        </div>
      </div>
    </PlotCard>
  );
}
