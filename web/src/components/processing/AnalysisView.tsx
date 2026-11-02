"use client";

import { useState } from "react";
import * as d3 from "d3";
import { LinePlot } from "@/components/plots/LinePlot";
import { PlotCard } from "@/components/plots/PlotCard";
import { RasterPlot } from "@/components/plots/RasterPlot";
import type { PointTargetAnalysisOut } from "@/lib/api/client";
import { chipAxis } from "./axes";
import { ImageSnrCard } from "./ImageSnrCard";

const dash = "—";
const metres = (value: number | null | undefined) => (value == null ? dash : value.toFixed(3));
const decibels = (value: number | null | undefined) => (value == null ? dash : value.toFixed(2));
function irw(value: number | null | undefined, rho: number) {
  return value == null ? dash : `${value.toFixed(3)} (×${(value / rho).toFixed(2)})`;
}

const HEADINGS = [
  "#",
  "Δx (m)",
  "ΔR (m)",
  "IRW az (m)",
  "IRW rg (m)",
  "PSLR az (dB)",
  "PSLR rg (dB)",
  "ISLR az (dB)",
  "ISLR rg (dB)",
  "ISLR 2D (dB)",
];

/** Point-target analysis: a metrics table and the chip and cuts of the picked target. */
export function AnalysisView({
  analysis,
  primitives,
  noiseOn,
  idealSnr,
}: {
  analysis: PointTargetAnalysisOut;
  primitives: string[];
  noiseOn: boolean;
  idealSnr: (number | null)[];
}) {
  const [picked, setPicked] = useState(0);
  const { targets, range_resolution: rhoR, azimuth_resolution: rhoA } = analysis;
  const target = targets[Math.min(picked, targets.length - 1)];
  const azimuth = target?.chip_azimuth_axis ? chipAxis(target.chip_azimuth_axis, target.expected_along_track) : null;
  const range = target?.chip_range_axis ? chipAxis(target.chip_range_axis, target.expected_range) : null;

  return (
    <div className="space-y-6">
      <PlotCard
        title="Quality per target"
        subtitle={`ρ_r = ${rhoR.toFixed(3)} m, ρ_a = ${rhoA.toFixed(3)} m (unweighted). Click a row to plot it.`}
        primitives={primitives}
      >
        {noiseOn && (
          <p className="mb-2 text-xs text-[var(--color-muted)]">
            Receiver noise is on: PSLR and ISLR include the noise floor.
          </p>
        )}
        <div className="overflow-x-auto">
          <table className="w-full text-left text-xs tabular-nums">
            <thead className="text-[var(--color-muted)]">
              <tr>
                {HEADINGS.map((heading) => (
                  <th key={heading} className="py-1 pr-4 font-medium">
                    {heading}
                  </th>
                ))}
              </tr>
            </thead>
            <tbody>
              {targets.map((t, i) => (
                <tr
                  key={t.index}
                  onClick={() => setPicked(i)}
                  className={`cursor-pointer border-t border-white/10 ${t === target ? "bg-white/10" : ""}`}
                >
                  <td className="py-1 pr-4">{t.index + 1}</td>
                  <td className="pr-4">{metres(t.azimuth_error)}</td>
                  {t.error ? (
                    <td colSpan={8} className="pr-4 text-amber-300">
                      {t.error}
                    </td>
                  ) : (
                    <>
                      <td className="pr-4">{metres(t.range_error)}</td>
                      <td className="pr-4">{irw(t.irw_azimuth, rhoA)}</td>
                      <td className="pr-4">{irw(t.irw_range, rhoR)}</td>
                      <td className="pr-4">{decibels(t.pslr_azimuth)}</td>
                      <td className="pr-4">{decibels(t.pslr_range)}</td>
                      <td className="pr-4">{decibels(t.islr_azimuth)}</td>
                      <td className="pr-4">{decibels(t.islr_range)}</td>
                      <td className="pr-4">{decibels(t.islr_2d)}</td>
                    </>
                  )}
                </tr>
              ))}
            </tbody>
          </table>
        </div>
      </PlotCard>
      {noiseOn && <ImageSnrCard analysis={analysis} idealSnr={idealSnr} />}
      {target?.chip_png && azimuth && range && target.cut_azimuth_db && target.cut_range_db && (
        <div className="grid gap-6 xl:grid-cols-3">
          <PlotCard
            title={`Target ${target.index + 1}: chip`}
            subtitle="Centred on the expected position"
            primitives={primitives}
          >
            <RasterPlot
              src={target.chip_png}
              xDomain={range.domain}
              yDomain={azimuth.domain}
              xLabel="Slant range R − R₀ (m)"
              yLabel="Along-track x − x₀ (m)"
              height={300}
              colorbar={{
                domain: [-analysis.dynamic_range_db, 0],
                interpolate: d3.interpolateViridis,
                label: "dB",
                ticks: d3.range(-analysis.dynamic_range_db, 1, 10),
              }}
            />
          </PlotCard>
          <PlotCard title="Azimuth cut" primitives={primitives}>
            <LinePlot
              series={[{ label: "Azimuth", color: "#38bdf8", x: azimuth.values, y: target.cut_azimuth_db }]}
              xLabel="Along-track x − x₀ (m)"
              yLabel="Magnitude (dB)"
              yDomain={[-60, 3]}
              hLines={[{ y: -3.01, label: "−3 dB" }]}
            />
          </PlotCard>
          <PlotCard title="Range cut" primitives={primitives}>
            <LinePlot
              series={[{ label: "Range", color: "#f472b6", x: range.values, y: target.cut_range_db }]}
              xLabel="Slant range R − R₀ (m)"
              yLabel="Magnitude (dB)"
              yDomain={[-60, 3]}
              hLines={[{ y: -3.01, label: "−3 dB" }]}
            />
          </PlotCard>
        </div>
      )}
    </div>
  );
}
