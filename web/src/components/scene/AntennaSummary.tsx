import Link from "next/link";
import { Group } from "@/components/params/Group";
import type { SceneGeometryOut } from "@/lib/api/client";
import { antennaLabel, planeLengthM, type AntennaUiParams } from "@/lib/scenario/antennaParams";

const DEG = 180 / Math.PI;

interface AntennaSummaryProps {
  antenna: AntennaUiParams;
  geometry?: SceneGeometryOut;
}

/** Read-only antenna block of the Scene panel; the antenna is designed in Antenna. */
export function AntennaSummary({ antenna, geometry }: AntennaSummaryProps) {
  const ideal = antenna.mode === "ideal";
  const length = ideal ? antenna.antennaLengthM : planeLengthM(antenna.azimuth);
  const height = ideal ? antenna.antennaHeightM : planeLengthM(antenna.elevation);
  const rows: [string, string][] = [
    ["Mode", antennaLabel(antenna)],
    ["Size", `${Number(length.toPrecision(4))} × ${Number(height.toPrecision(4))} m`],
    ["Carrier", `${antenna.carrierFrequencyGHz} GHz`],
    ...(geometry
      ? [
          [
            "θ3dB",
            `az ${(geometry.azimuth_beamwidth * DEG).toFixed(2)}° · el ${(geometry.elevation_beamwidth * DEG).toFixed(2)}°`,
          ] as [string, string],
        ]
      : []),
  ];

  return (
    <Group
      title="Antenna"
      help={
        <Link href="/antenna" className="text-xs text-sky-300 hover:underline">
          Edit in Antenna
        </Link>
      }
    >
      <dl className="space-y-2 text-xs">
        {rows.map(([label, value]) => (
          <div key={label}>
            <dt className="text-[var(--color-muted)]">{label}</dt>
            <dd className="font-medium tabular-nums">{value}</dd>
          </div>
        ))}
      </dl>
    </Group>
  );
}
