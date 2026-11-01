"use client";

import { ExplainButton } from "@/components/equation/ExplainButton";
import { TONES } from "@/components/params/DerivedValues";
import { LinePlot, type Series } from "@/components/plots/LinePlot";
import { PlotCard } from "@/components/plots/PlotCard";
import type { AntennaPlaneOut } from "@/lib/api/client";
import { ANTENNA_METRIC_HELP } from "@/lib/help/antennaHelp";
import { taperLabel, type AntennaMode, type ArrayPlaneUi } from "@/lib/scenario/antennaParams";
import { WeightEditor } from "./WeightEditor";

const SKY = "#38bdf8";
const ROSE = "#f472b6";
const DEG = 180 / Math.PI;

const ARRAY_PRIMITIVES = [
  "element_positions",
  "chebyshev_weights",
  "array_factor",
  "element_factor",
  "array_pattern",
  "array_main_lobe",
  "pattern_sidelobe_ratios",
  "taper_efficiency",
  "grating_lobe_angles",
];
const IDEAL_PRIMITIVES = ["beamwidth", "sinc_support_angle", "sinc_pattern", "pattern_sidelobe_ratios"];

interface PlaneCardProps {
  plane: "azimuth" | "elevation";
  mode: AntennaMode;
  /** The live plane from the store (the editor edits it). */
  ui: ArrayPlaneUi;
  out?: AntennaPlaneOut;
  /** Saves a plane edited with the weights editor. */
  onChange: (next: ArrayPlaneUi) => void;
}

interface Metric {
  key: keyof typeof ANTENNA_METRIC_HELP;
  label: string;
  value: string;
  badge?: { text: string; tone: keyof typeof TONES };
}

/** One plane of the antenna: weights (array only), the one-way cuts and the measured metrics. */
export function PlaneCard({ plane, mode, ui, out, onChange }: PlaneCardProps) {
  const isAzimuth = plane === "azimuth";
  const color = isAzimuth ? SKY : ROSE;
  const axis = isAzimuth ? "θaz (°)" : "θel (°)";
  const array = mode === "array";

  const orDash = (value: number | null, digits: number) => (value === null ? "—" : value.toFixed(digits));

  let content = <p className="text-sm text-[var(--color-muted)]">Computing…</p>;
  if (out) {
    const shown = ui.taper === "custom" && ui.weights !== null ? ui.weights : out.weights;
    const full: Series[] = [{ label: "p (one-way)", color, x: out.angles, y: out.pattern_db }];
    const main: Series[] = [{ label: "p (main lobe)", color, x: out.main_angles, y: out.main_pattern_db }];
    const gratingLines = out.grating_lobes.map((angle) => ({ x: angle, label: `GL ${(angle * DEG).toFixed(1)}°` }));
    const metrics: Metric[] = [
      { key: "beamwidth", label: "θ3dB", value: `${(out.beamwidth * DEG).toFixed(3)}°` },
      { key: "support", label: "First null θs", value: `${(out.support * DEG).toFixed(3)}°` },
      { key: "nullToNull", label: "Null-to-null 2θs", value: `${(2 * out.support * DEG).toFixed(3)}°` },
      { key: "length", label: "Length L", value: `${Number(out.length.toPrecision(4))} m` },
      { key: "equivalentLength", label: "Equivalent length L_eq", value: `${Number(out.equivalent_length.toPrecision(4))} m` },
      ...(array && out.spacing_wavelengths !== null
        ? [
            {
              key: "spacing",
              label: "Spacing d/λ",
              value: out.spacing_wavelengths.toFixed(3),
              badge:
                out.grating_lobes.length > 0
                  ? { text: "grating lobes", tone: "warn" }
                  : { text: "< 1", tone: "good" },
            } satisfies Metric,
          ]
        : []),
      { key: "pslr", label: "PSLR", value: out.pslr === null ? "—" : `${out.pslr.toFixed(2)} dB` },
      { key: "islr", label: "ISLR", value: out.islr === null ? "—" : `${out.islr.toFixed(2)} dB` },
      ...(array
        ? [{ key: "efficiency", label: "Taper efficiency η", value: orDash(out.taper_efficiency, 3) } satisfies Metric]
        : []),
    ];

    content = (
      <div className="space-y-4">
        {array && shown && (
          <div>
            <WeightEditor ui={ui} shown={shown} color={color} onChange={onChange} />
            <p className="mt-1 text-xs text-[var(--color-muted)] tabular-nums">
              N = {ui.numElements} · d = {ui.spacingMm} mm
              {out.spacing_wavelengths !== null && ` (${out.spacing_wavelengths.toFixed(3)} λ)`} · {taperLabel(ui)}
            </p>
          </div>
        )}
        <LinePlot
          series={full}
          xScale={DEG}
          xLabel={axis}
          yLabel="p (dB)"
          yDomain={[-60, 0]}
          height={200}
          hLines={[{ y: -3.01, label: "−3 dB" }, ...(out.pslr !== null ? [{ y: out.pslr, label: "PSL" }] : [])]}
          vLines={[
            { x: -out.support, label: "−θs" },
            { x: out.support, label: "θs" },
            ...gratingLines,
          ]}
        />
        <LinePlot
          series={main}
          xScale={DEG}
          xLabel={axis}
          yLabel="p (dB)"
          yDomain={[-40, 0]}
          height={170}
          hLines={[{ y: -3.01, label: "−3 dB" }]}
          vLines={[
            { x: -out.beamwidth / 2, label: "−θ3dB/2" },
            { x: out.beamwidth / 2, label: "θ3dB/2" },
            { x: -out.support, label: "−θs" },
            { x: out.support, label: "θs" },
          ]}
        />
        <dl className="grid grid-cols-2 gap-x-6 gap-y-3 border-t border-white/10 pt-3 text-sm">
          {metrics.map((metric) => (
            <div key={metric.key}>
              <dt className="flex items-center gap-1 text-xs text-[var(--color-muted)]">
                {metric.label}
                <ExplainButton title={metric.label} help={ANTENNA_METRIC_HELP[metric.key]} />
              </dt>
              <dd className="flex items-center gap-2 font-medium tabular-nums">
                {metric.value}
                {metric.badge && (
                  <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${TONES[metric.badge.tone]}`}>
                    {metric.badge.text}
                  </span>
                )}
              </dd>
            </div>
          ))}
        </dl>
      </div>
    );
  }

  return (
    <PlotCard
      title={isAzimuth ? "Azimuth (along track)" : "Elevation (cross track)"}
      subtitle="One-way pattern p(θ); the echo uses only |θ| < θs"
      primitives={array ? ARRAY_PRIMITIVES : IDEAL_PRIMITIVES}
    >
      {content}
    </PlotCard>
  );
}
