"use client";

import { useRef, useState } from "react";
import { LinePlot } from "@/components/plots/LinePlot";
import { PlotCard } from "@/components/plots/PlotCard";
import { RasterPlot } from "@/components/plots/RasterPlot";
import type { PointTargetAnalysisOut } from "@/lib/api/client";
import { chipAxis } from "./axes";
import {
  chipFigure,
  chipLabels,
  CUT_LINES,
  CUT_Y_DOMAIN,
  cutNames,
  saveChipImage,
  saveCutImage,
  type FigureSource,
} from "./figures";
import { ImageSnrCard } from "./ImageSnrCard";

const dash = "—";
const metres = (value: number | null | undefined) => (value == null ? dash : value.toFixed(3));
const decibels = (value: number | null | undefined) => (value == null ? dash : value.toFixed(2));
function irw(value: number | null | undefined, rho: number) {
  return value == null ? dash : `${value.toFixed(3)} (×${(value / rho).toFixed(2)})`;
}

/** A measured value followed by the theoretical one ("exp.") when the API gives it. */
function withExpected(text: string, expected: number | null | undefined, digits: number) {
  return expected == null ? text : `${text} · exp. ${expected.toFixed(digits)}`;
}

/** Table headings; a ground image names its axes cross-range v (rows) and ground range u (columns). */
function headings(grid: PointTargetAnalysisOut["grid"]): string[] {
  const [a, r] = grid === "ground" ? ["v", "u"] : ["az", "rg"];
  return [
    "#",
    grid === "ground" ? "Δv (m)" : "Δx (m)",
    grid === "ground" ? "Δu (m)" : "ΔR (m)",
    `IRW ${a} (m)`,
    `IRW ${r} (m)`,
    `PSLR ${a} (dB)`,
    `PSLR ${r} (dB)`,
    `ISLR ${a} (dB)`,
    `ISLR ${r} (dB)`,
    "ISLR 2D (dB)",
  ];
}

/** Point-target analysis: a metrics table and the chip and cuts of the picked target. */
export function AnalysisView({
  analysis,
  primitives,
  noiseOn,
  idealSnr,
  source,
}: {
  analysis: PointTargetAnalysisOut;
  primitives: string[];
  noiseOn: boolean;
  idealSnr: (number | null)[];
  /** Which node and request the saved figures belong to. */
  source: FigureSource;
}) {
  const [picked, setPicked] = useState(0);
  const { targets, range_resolution: rhoR, azimuth_resolution: rhoA } = analysis;
  const target = targets[Math.min(picked, targets.length - 1)];
  const azimuth = target?.chip_azimuth_axis ? chipAxis(target.chip_azimuth_axis, target.expected_along_track) : null;
  const range = target?.chip_range_axis ? chipAxis(target.chip_range_axis, target.expected_range) : null;
  const chip = target ? chipFigure(analysis, target) : null;
  const labels = chipLabels(analysis.grid);
  const names = cutNames(analysis.grid);
  const azimuthDomain = useRef<[number, number] | null>(null);
  const rangeDomain = useRef<[number, number] | null>(null);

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
                {headings(analysis.grid).map((heading) => (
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
                      <td className="pr-4">{withExpected(irw(t.irw_azimuth, rhoA), t.expected_irw_azimuth, 3)}</td>
                      <td className="pr-4">{withExpected(irw(t.irw_range, rhoR), t.expected_irw_range, 3)}</td>
                      <td className="pr-4">{withExpected(decibels(t.pslr_azimuth), t.expected_pslr_azimuth, 2)}</td>
                      <td className="pr-4">{withExpected(decibels(t.pslr_range), t.expected_pslr_range, 2)}</td>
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
            onSave={() => saveChipImage({ source, analysis, target })}
          >
            {chip && <RasterPlot {...chip} height={300} />}
          </PlotCard>
          <PlotCard
            title={`${names.azimuth} cut`}
            primitives={primitives}
            onSave={() =>
              saveCutImage({ source, target, axis: "azimuth", xDomain: azimuthDomain.current, grid: analysis.grid })
            }
          >
            <LinePlot
              series={[{ label: names.azimuth, color: "#38bdf8", x: azimuth.values, y: target.cut_azimuth_db }]}
              xLabel={labels.azimuth}
              yLabel="Magnitude (dB)"
              yDomain={CUT_Y_DOMAIN}
              hLines={CUT_LINES}
              onXDomain={(d) => {
                azimuthDomain.current = d;
              }}
            />
          </PlotCard>
          <PlotCard
            title={`${names.range} cut`}
            primitives={primitives}
            onSave={() =>
              saveCutImage({ source, target, axis: "range", xDomain: rangeDomain.current, grid: analysis.grid })
            }
          >
            <LinePlot
              series={[{ label: names.range, color: "#f472b6", x: range.values, y: target.cut_range_db }]}
              xLabel={labels.range}
              yLabel="Magnitude (dB)"
              yDomain={CUT_Y_DOMAIN}
              hLines={CUT_LINES}
              onXDomain={(d) => {
                rangeDomain.current = d;
              }}
            />
          </PlotCard>
        </div>
      )}
    </div>
  );
}
