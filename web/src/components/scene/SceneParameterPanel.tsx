"use client";

import { GlassPanel } from "@/components/glass/GlassPanel";
import { Group } from "@/components/params/Group";
import { NumberField } from "@/components/params/NumberField";
import { BEAM_PATTERNS, type SceneUiParams } from "@/lib/scenario/sceneParams";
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
          <label className="block text-xs">
            <span className="text-[var(--color-muted)]">Beam pattern</span>
            <select
              value={value.beamPattern}
              onChange={(event) => {
                const picked = BEAM_PATTERNS.find((pattern) => pattern.value === event.target.value);
                if (picked) set("beamPattern", picked.value);
              }}
              className="mt-1 w-full rounded-lg bg-white/8 px-2.5 py-1.5 text-sm ring-1 ring-white/10 outline-none focus:ring-white/40 [&>option]:bg-[#0b0f17]"
            >
              {BEAM_PATTERNS.map((pattern) => (
                <option key={pattern.value} value={pattern.value}>
                  {pattern.label}
                </option>
              ))}
            </select>
          </label>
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
