import type { ReactNode } from "react";
import { oversamplingBadge, TONES, type Tone } from "@/components/params/DerivedValues";
import { PlotCard } from "@/components/plots/PlotCard";
import type { SceneGeometryOut } from "@/lib/api/client";
import { formatValue } from "@/lib/units";

interface SceneDerivedProps {
  geometry: SceneGeometryOut;
  /** Range IRW broadening γ_w measured on the Signal workspace's point target. */
  broadening: number;
  prfHz: number;
}

const deg = (radians: number, digits = 3) => `${((radians * 180) / Math.PI).toFixed(digits)}°`;

function Badge({ text, tone }: { text: string; tone: Tone }) {
  return (
    <span className={`ml-2 rounded-full px-2 py-0.5 text-[10px] font-medium ${TONES[tone]}`}>{text}</span>
  );
}

function Values({ items }: { items: [string, ReactNode][] }) {
  return (
    <dl className="grid grid-cols-2 gap-x-6 gap-y-3 text-sm md:grid-cols-3">
      {items.map(([label, value]) => (
        <div key={label}>
          <dt className="text-xs text-[var(--color-muted)]">{label}</dt>
          <dd className="font-medium tabular-nums">{value}</dd>
        </div>
      ))}
    </dl>
  );
}

/** Derived range sampling, range resolution and azimuth parameters of the scene. */
export function SceneDerived({ geometry: g, broadening, prfHz }: SceneDerivedProps) {
  const fits = g.swath_samples <= g.max_samples;
  const ambiguous = Math.abs(g.doppler_centroid) > prfHz / 2;
  const alpha = oversamplingBadge(g.azimuth_oversampling);

  return (
    <div className="grid gap-6 xl:grid-cols-2">
      <PlotCard
        title="Range sampling"
        subtitle="The PRF limits the swath width, not the absolute range"
        primitives={[
          "receive_window",
          "window_slant_extent",
          "echo_duration",
          "samples_in_window",
          "swath_samples",
          "pulses_in_flight",
        ]}
      >
        <Values
          items={[
            ["Receive window 1/PRF − T", `${formatValue(g.receive_window, 1e-6)} µs`],
            ["Longest slant swath", `${formatValue(g.window_slant_extent, 1e3)} km`],
            ["Echo of the swath", `${formatValue(g.echo_duration, 1e-6)} µs`],
            ["Samples in the window Nmax", g.max_samples],
            [
              "Samples needed Nswath",
              <>
                {g.swath_samples}
                <Badge text={fits ? "fits" : "exceeds window"} tone={fits ? "good" : "bad"} />
              </>,
            ],
            ["Pulses in flight", g.pulses_in_flight],
          ]}
        />
      </PlotCard>
      <PlotCard
        title="Range resolution"
        subtitle="From the chirp of the Signal workspace"
        primitives={[
          "resolution_3db",
          "slant_range_resolution",
          "ground_range_resolution",
          "beam_edge_angles",
        ]}
      >
        <Values
          items={[
            ["Window broadening γw", formatValue(broadening, 1, 4)],
            ["Time resolution", `${formatValue(g.time_resolution, 1e-9)} ns`],
            ["Slant ρr", `${formatValue(g.slant_resolution, 1, 4)} m`],
            ["Ground ρg, near", `${formatValue(g.ground_resolution_near, 1, 4)} m`],
            ["Ground ρg, centre", `${formatValue(g.ground_resolution_center, 1, 4)} m`],
            ["Ground ρg, far", `${formatValue(g.ground_resolution_far, 1, 4)} m`],
            ["Incidence angle, near", deg(g.near_angle)],
            ["Incidence angle, far", deg(g.far_angle)],
          ]}
        />
      </PlotCard>
      <PlotCard
        title="Azimuth"
        subtitle="Independent of the chirp: set by the antenna, velocity and PRF"
        className="xl:col-span-2"
        primitives={[
          "wavelength",
          "beamwidth",
          "doppler_centroid",
          "doppler_bandwidth",
          "azimuth_oversampling",
          "exposure_time",
          "azimuth_fm_rate",
          "synthetic_aperture_length",
          "azimuth_resolution",
          "azimuth_samples",
          "real_aperture_resolution",
        ]}
      >
        <Values
          items={[
            ["Wavelength λ", `${formatValue(g.wavelength, 1e-2, 4)} cm`],
            ["Azimuth beamwidth", deg(g.azimuth_beamwidth)],
            ["Elevation beamwidth", deg(g.elevation_beamwidth)],
            [
              "Doppler centroid",
              <>
                {formatValue(g.doppler_centroid, 1, 5)} Hz
                {ambiguous && <Badge text="ambiguous (> PRF/2)" tone="warn" />}
              </>,
            ],
            ["Doppler bandwidth", `${formatValue(g.doppler_bandwidth, 1, 5)} Hz`],
            [
              "Oversampling PRF/Δf",
              <>
                {formatValue(g.azimuth_oversampling, 1, 4)}
                <Badge text={alpha.text} tone={alpha.tone} />
              </>,
            ],
            ["Azimuth FM rate Ka", `${formatValue(g.azimuth_fm_rate, 1, 5)} Hz/s`],
            ["Exposure time Ta", `${formatValue(g.exposure_time, 1, 4)} s`],
            ["Synthetic aperture Ls", `${formatValue(g.synthetic_aperture, 1, 5)} m`],
            ["Azimuth resolution ρa", `${formatValue(g.azimuth_resolution, 1, 4)} m`],
            ["Azimuth samples per target", g.azimuth_samples],
            ["Real-aperture resolution", `${formatValue(g.real_aperture_resolution, 1, 5)} m`],
          ]}
        />
      </PlotCard>
    </div>
  );
}
