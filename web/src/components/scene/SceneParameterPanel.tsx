"use client";

import { GlassPanel } from "@/components/glass/GlassPanel";
import { Group } from "@/components/params/Group";
import { NumberField } from "@/components/params/NumberField";
import type { SceneGeometryOut } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";
import { useDatasetLock } from "@/lib/datasets/useDatasetLock";
import { UNITS } from "@/lib/units";
import { AntennaSummary } from "./AntennaSummary";

interface SceneParameterPanelProps {
  value: SceneUiParams;
  onChange: (next: SceneUiParams) => void;
  /** Antenna designed in Antenna, shown read-only. */
  antenna: AntennaUiParams;
  geometry?: SceneGeometryOut;
}

export function SceneParameterPanel({ value, onChange, antenna, geometry }: SceneParameterPanelProps) {
  const lock = useDatasetLock();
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
            badge={lock("scene", "altitudeKm")}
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
            label="Pulse repetition frequency"
            unit="Hz"
            value={value.prfHz}
            onChange={(v) => set("prfHz", v)}
            min={0}
            badge={lock("scene", "prfHz")}
          />
        </Group>
        <AntennaSummary antenna={antenna} geometry={geometry} />
        <Group title="Pointing">
          <NumberField
            label="Look angle θl (off-nadir)"
            unit={UNITS.angle.label}
            value={value.lookAngleDeg}
            onChange={(v) => set("lookAngleDeg", v)}
            min={0}
            badge={lock("scene", "lookAngleDeg")}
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
