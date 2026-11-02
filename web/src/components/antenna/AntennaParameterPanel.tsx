"use client";

import { ExplainButton } from "@/components/equation/ExplainButton";
import { GlassPanel } from "@/components/glass/GlassPanel";
import { Group } from "@/components/params/Group";
import { NumberField } from "@/components/params/NumberField";
import { SelectField } from "@/components/params/SelectField";
import type { AntennaDesignOut, AntennaPlaneOut, ArrayTaper } from "@/lib/api/client";
import { useScenarioLocked } from "@/lib/jobStore";
import { ANTENNA_SECTION_HELP } from "@/lib/help/antennaHelp";
import {
  ARRAY_TAPERS_UI,
  MAX_ARRAY_ELEMENTS,
  matchIdealAperture,
  planeLengthM,
  selectTaper,
  withElementCount,
  type AntennaMode,
  type AntennaUiParams,
  type ArrayPlaneUi,
} from "@/lib/scenario/antennaParams";
import { UNITS } from "@/lib/units";

interface AntennaParameterPanelProps {
  value: AntennaUiParams;
  onChange: (next: AntennaUiParams) => void;
  /** Saves an antenna changed by a button and remounts the fields so they show it. */
  onReplace: (next: AntennaUiParams) => void;
  design?: AntennaDesignOut;
}

const MODES: { value: AntennaMode; label: string }[] = [
  { value: "ideal", label: "Ideal aperture (sinc²)" },
  { value: "array", label: "Phased array" },
];

const TAPER_LABELS: Record<ArrayTaper, string> = {
  uniform: "Uniform",
  taylor: "Taylor",
  chebyshev: "Chebyshev",
  kaiser: "Kaiser",
  hamming: "Hamming",
  hann: "Hann",
  custom: "Custom",
};

interface PlaneFieldsProps {
  value: ArrayPlaneUi;
  onChange: (next: ArrayPlaneUi) => void;
  out?: AntennaPlaneOut;
}

/** N, d and taper fields of one plane of the array. */
function PlaneFields({ value, onChange, out }: PlaneFieldsProps) {
  const set = <K extends keyof ArrayPlaneUi>(key: K, next: ArrayPlaneUi[K]) =>
    onChange({ ...value, [key]: next });
  const spacingWavelengths = out?.spacing_wavelengths;

  return (
    <>
      <NumberField
        label="Elements N"
        value={value.numElements}
        step={1}
        range={[1, MAX_ARRAY_ELEMENTS]}
        onChange={(v) => onChange(withElementCount(value, Math.round(v)))}
      />
      <NumberField
        label="Spacing d"
        unit={UNITS.spacing.label}
        value={value.spacingMm}
        onChange={(v) => set("spacingMm", v)}
        min={0}
      />
      <p className="text-[11px] text-[var(--color-muted)] tabular-nums">
        L = N·d = {Number(planeLengthM(value).toPrecision(5))} m
        {spacingWavelengths != null && ` · d/λ = ${spacingWavelengths.toFixed(3)}`}
      </p>
      <SelectField
        label="Taper"
        value={value.taper}
        options={ARRAY_TAPERS_UI}
        format={(taper) => TAPER_LABELS[taper]}
        onChange={(taper) => onChange(selectTaper(value, taper, out?.weights))}
      />
      {value.taper === "custom" && (
        <p className="text-[11px] text-[var(--color-muted)]">Paint or paste the weights on the plane card.</p>
      )}
      {value.taper === "taylor" && (
        <>
          <NumberField
            label="Taylor n̄"
            value={value.taylorNbar}
            step={1}
            onChange={(v) => set("taylorNbar", Math.round(v))}
            min={1}
          />
          <NumberField
            label="Sidelobe level"
            unit="dB"
            value={value.sidelobeLevelDb}
            onChange={(v) => set("sidelobeLevelDb", v)}
            min={0}
          />
        </>
      )}
      {value.taper === "chebyshev" && (
        <NumberField
          label="Sidelobe level"
          unit="dB"
          value={value.sidelobeLevelDb}
          onChange={(v) => set("sidelobeLevelDb", v)}
          min={0}
        />
      )}
      {value.taper === "kaiser" && (
        <NumberField label="Kaiser β" value={value.kaiserBeta} onChange={(v) => set("kaiserBeta", v)} min={0} />
      )}
    </>
  );
}

export function AntennaParameterPanel({ value, onChange, onReplace, design }: AntennaParameterPanelProps) {
  const locked = useScenarioLocked();
  const set = <K extends keyof AntennaUiParams>(key: K, next: AntennaUiParams[K]) =>
    onChange({ ...value, [key]: next });

  return (
    <GlassPanel as="aside" radius={24} className="p-5">
      <div className="space-y-6">
        <Group title="Carrier" help={<ExplainButton title="Carrier" help={ANTENNA_SECTION_HELP.carrier} />}>
          <NumberField
            label="Carrier frequency f0"
            unit={UNITS.carrier_frequency.label}
            value={value.carrierFrequencyGHz}
            onChange={(v) => set("carrierFrequencyGHz", v)}
            min={0}
          />
          {design && (
            <p className="text-[11px] text-[var(--color-muted)] tabular-nums">
              λ = {(design.wavelength * 100).toFixed(3)} cm
            </p>
          )}
        </Group>
        <Group title="Mode" help={<ExplainButton title="Mode" help={ANTENNA_SECTION_HELP.mode} />}>
          <div className="flex flex-wrap items-center gap-2 text-xs">
            {MODES.map((option) => (
              <button
                key={option.value}
                type="button"
                onClick={() => set("mode", option.value)}
                aria-pressed={value.mode === option.value}
                disabled={locked}
                className={`rounded-full border px-2.5 py-0.5 disabled:opacity-40 ${
                  value.mode === option.value
                    ? "border-white/40 text-white"
                    : "border-white/15 text-[var(--color-muted)] hover:text-white"
                }`}
              >
                {option.label}
              </button>
            ))}
          </div>
          {value.mode === "array" && (
            <div className="space-y-1.5">
              <button
                type="button"
                onClick={() => onReplace(matchIdealAperture(value))}
                disabled={locked}
                className="rounded-full border border-white/15 px-2.5 py-0.5 text-xs text-[var(--color-muted)] hover:text-white disabled:opacity-40"
              >
                Match ideal aperture
              </button>
              <p className="text-[11px] text-[var(--color-muted)]">Matches N·d to the ideal L_a × W_a.</p>
            </div>
          )}
        </Group>
        {value.mode === "ideal" ? (
          <Group title="Aperture" help={<ExplainButton title="Aperture" help={ANTENNA_SECTION_HELP.aperture} />}>
            <NumberField
              label="Length La (azimuth)"
              unit="m"
              value={value.antennaLengthM}
              onChange={(v) => set("antennaLengthM", v)}
              min={0}
            />
            <NumberField
              label="Height Wa (elevation)"
              unit="m"
              value={value.antennaHeightM}
              onChange={(v) => set("antennaHeightM", v)}
              min={0}
            />
          </Group>
        ) : (
          <>
            <Group
              title="Azimuth array"
              help={<ExplainButton title="Azimuth array" help={ANTENNA_SECTION_HELP.azimuth} />}
            >
              <PlaneFields value={value.azimuth} onChange={(next) => set("azimuth", next)} out={design?.azimuth} />
            </Group>
            <Group
              title="Elevation array"
              help={<ExplainButton title="Elevation array" help={ANTENNA_SECTION_HELP.elevation} />}
            >
              <PlaneFields
                value={value.elevation}
                onChange={(next) => set("elevation", next)}
                out={design?.elevation}
              />
            </Group>
          </>
        )}
      </div>
    </GlassPanel>
  );
}
