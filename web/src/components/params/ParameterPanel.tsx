"use client";

import { GlassPanel } from "@/components/glass/GlassPanel";
import type { FilterDesign, WindowName } from "@/lib/api/client";
import { UNITS } from "@/lib/units";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import { ExplainButton } from "@/components/equation/ExplainButton";
import { SIGNAL_SECTION_HELP } from "@/lib/help/signalHelp";
import { Group } from "./Group";
import { NumberField } from "./NumberField";
import { SelectField } from "./SelectField";

const WINDOWS: WindowName[] = ["rectangular", "kaiser", "hamming", "hann", "taylor"];
const FILTERS: FilterDesign[] = ["replica", "analytic"];
const CHIP_SIZES = [16, 32, 64, 128];
const UPSAMPLE_FACTORS = [8, 16, 32];

interface ParameterPanelProps {
  value: SignalUiParams;
  onChange: (next: SignalUiParams) => void;
}

export function ParameterPanel({ value, onChange }: ParameterPanelProps) {
  const set = <K extends keyof SignalUiParams>(key: K, next: SignalUiParams[K]) =>
    onChange({ ...value, [key]: next });

  return (
    <GlassPanel as="aside" radius={24} className="p-5">
      <div className="space-y-6">
        <Group title="Pulse" help={<ExplainButton title="Pulse" help={SIGNAL_SECTION_HELP.pulse} />}>
          <NumberField
            label="Pulse duration T"
            unit={UNITS.pulse_duration.label}
            value={value.pulseDurationUs}
            onChange={(v) => set("pulseDurationUs", v)}
            min={0}
          />
          <NumberField
            label="Chirp rate K (negative = down-chirp)"
            unit={UNITS.chirp_rate.label}
            value={value.chirpRateMHzPerUs}
            onChange={(v) => set("chirpRateMHzPerUs", v)}
          />
          <NumberField
            label="Sampling rate fs"
            unit={UNITS.sampling_rate.label}
            value={value.samplingRateMHz}
            onChange={(v) => set("samplingRateMHz", v)}
            min={0}
          />
        </Group>
        <Group title="Window" help={<ExplainButton title="Window" help={SIGNAL_SECTION_HELP.window} />}>
          <SelectField
            label="Smoothing window"
            value={value.window}
            options={WINDOWS}
            onChange={(v) => set("window", v)}
          />
          {value.window === "kaiser" && (
            <NumberField
              label="Kaiser roll-off β"
              value={value.kaiserBeta}
              onChange={(v) => set("kaiserBeta", v)}
              min={0}
            />
          )}
          {value.window === "taylor" && (
            <>
              <NumberField
                label="Taylor n̄"
                value={value.taylorNbar}
                step={1}
                onChange={(v) => set("taylorNbar", Math.round(v))}
                min={1}
              />
              <NumberField
                label="Taylor sidelobe level"
                unit="dB"
                value={value.taylorSidelobeLevel}
                onChange={(v) => set("taylorSidelobeLevel", v)}
                min={0}
              />
            </>
          )}
        </Group>
        <Group title="Compression" help={<ExplainButton title="Compression" help={SIGNAL_SECTION_HELP.compression} />}>
          <SelectField
            label="Matched filter design"
            value={value.filterDesign}
            options={FILTERS}
            onChange={(v) => set("filterDesign", v)}
          />
          <NumberField
            label="Target delay"
            unit={UNITS.target_delay.label}
            value={value.targetDelayNs}
            onChange={(v) => set("targetDelayNs", v)}
          />
        </Group>
        <Group
          title="Point-target analysis"
          help={<ExplainButton title="Point-target analysis" help={SIGNAL_SECTION_HELP.pointTarget} />}
        >
          <SelectField
            label="Chip size (samples)"
            value={value.chipSize}
            options={CHIP_SIZES}
            onChange={(v) => set("chipSize", v)}
          />
          <SelectField
            label="Interpolation factor"
            value={value.upsampleFactor}
            options={UPSAMPLE_FACTORS}
            onChange={(v) => set("upsampleFactor", v)}
          />
          <NumberField
            label="Main-lobe width α (× IRW, for ISLR)"
            value={value.mainLobeFactor}
            onChange={(v) => set("mainLobeFactor", v)}
            min={0}
          />
        </Group>
        <Group title="Phase error" help={<ExplainButton title="Phase error" help={SIGNAL_SECTION_HELP.phaseError} />}>
          <NumberField
            label="Filter chirp-rate error ΔK/K"
            unit="%"
            value={value.chirpRateErrorPercent}
            onChange={(v) => set("chirpRateErrorPercent", v)}
          />
        </Group>
      </div>
    </GlassPanel>
  );
}
