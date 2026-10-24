"use client";

import { GlassPanel } from "@/components/glass/GlassPanel";
import { Group } from "@/components/params/Group";
import { NumberField } from "@/components/params/NumberField";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import { UNITS } from "@/lib/units";

interface SceneParameterPanelProps {
  value: SceneUiParams;
  onChange: (next: SceneUiParams) => void;
}

export function SceneParameterPanel({ value, onChange }: SceneParameterPanelProps) {
  const set = <K extends keyof SceneUiParams>(key: K, next: SceneUiParams[K]) =>
    onChange({ ...value, [key]: next });

  return (
    <GlassPanel as="aside" radius={24} className="p-5">
      <div className="space-y-6">
        <Group title="Platform">
          <NumberField
            label="Altitude H"
            unit={UNITS.altitude.label}
            value={value.altitudeKm}
            onChange={(v) => set("altitudeKm", v)}
            min={0}
          />
          <NumberField
            label="Velocity Vr"
            unit="m/s"
            value={value.velocityMps}
            onChange={(v) => set("velocityMps", v)}
            min={0}
          />
        </Group>
        <Group title="Radar">
          <NumberField
            label="Carrier frequency f0"
            unit={UNITS.carrier_frequency.label}
            value={value.carrierFrequencyGHz}
            onChange={(v) => set("carrierFrequencyGHz", v)}
            min={0}
          />
          <NumberField
            label="Pulse repetition frequency"
            unit="Hz"
            value={value.prfHz}
            onChange={(v) => set("prfHz", v)}
            min={0}
          />
        </Group>
        <Group title="Antenna">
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
        <Group title="Pointing">
          <NumberField
            label="Look angle θl (off-nadir)"
            unit={UNITS.angle.label}
            value={value.lookAngleDeg}
            onChange={(v) => set("lookAngleDeg", v)}
            min={0}
          />
          <NumberField
            label="Squint θr,c (positive = forward)"
            unit={UNITS.angle.label}
            value={value.squintDeg}
            onChange={(v) => set("squintDeg", v)}
          />
        </Group>
      </div>
    </GlassPanel>
  );
}
