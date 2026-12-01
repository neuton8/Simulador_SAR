"use client";

import { GlassPanel } from "@/components/glass/GlassPanel";
import { Group } from "@/components/params/Group";
import { NumberField } from "@/components/params/NumberField";
import { SelectField } from "@/components/params/SelectField";
import type { SceneGeometryOut } from "@/lib/api/client";
import { isCurved, trajectoryIssues, type TrajectoryKind, type TrajectoryUi } from "@/lib/scenario/trajectory";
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
  /** Platform track: straight, circular or helical. */
  trajectory: TrajectoryUi;
  onTrajectoryChange: (next: TrajectoryUi) => void;
}

const KINDS: readonly TrajectoryKind[] = ["straight", "circular", "helical"];
const KIND_LABELS: Record<TrajectoryKind, string> = { straight: "Straight", circular: "Circular", helical: "Helical" };

export function SceneParameterPanel({
  value,
  onChange,
  antenna,
  geometry,
  trajectory,
  onTrajectoryChange,
}: SceneParameterPanelProps) {
  const lock = useDatasetLock();
  const set = <K extends keyof SceneUiParams>(key: K, next: SceneUiParams[K]) =>
    onChange({ ...value, [key]: next });
  const setTrack = <K extends keyof TrajectoryUi>(key: K, next: TrajectoryUi[K]) =>
    onTrajectoryChange({ ...trajectory, [key]: next });
  const curved = isCurved(trajectory);
  const issues = trajectoryIssues(trajectory);
  const issue = (message: string | undefined) =>
    message && <p className="mt-1 text-xs text-amber-300">{message}</p>;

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
        <Group title="Trajectory">
          <SelectField
            label="Track"
            value={trajectory.kind}
            options={KINDS}
            format={(kind) => KIND_LABELS[kind]}
            onChange={(kind) => setTrack("kind", kind)}
          />
          {curved && (
            <>
              <div>
                <NumberField
                  label="Radius r_c"
                  unit="m"
                  value={trajectory.radiusM}
                  onChange={(v) => setTrack("radiusM", v)}
                />
                {issue(issues.radiusM)}
              </div>
              <div>
                <NumberField
                  label="Start angle φ₀"
                  unit={UNITS.angle.label}
                  value={trajectory.startAngleDeg}
                  onChange={(v) => setTrack("startAngleDeg", v)}
                />
                {issue(issues.startAngleDeg)}
              </div>
              <div>
                <NumberField
                  label="Arc span Δφ"
                  unit={UNITS.angle.label}
                  value={trajectory.arcSpanDeg}
                  onChange={(v) => setTrack("arcSpanDeg", v)}
                />
                {issue(issues.arcSpanDeg)}
              </div>
              {trajectory.kind === "helical" && (
                <div>
                  <NumberField
                    label="Pitch P"
                    unit="m/turn"
                    value={trajectory.pitchM}
                    onChange={(v) => setTrack("pitchM", v)}
                  />
                  {issue(issues.pitchM)}
                </div>
              )}
            </>
          )}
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
            disabled={curved}
          />
          <NumberField
            label="Squint θr,c (positive = forward)"
            unit={UNITS.angle.label}
            value={value.squintDeg}
            onChange={(v) => set("squintDeg", v)}
            disabled={curved}
          />
          {curved && (
            <p className="text-xs text-[var(--color-muted)]">Not used: the beam is steered at the scene centre</p>
          )}
        </Group>
      </div>
    </GlassPanel>
  );
}

// Requirements: R-SCN-58, R-SCN-59, R-SCN-60.
