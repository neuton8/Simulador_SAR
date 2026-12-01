"use client";

import Link from "next/link";
import type { ReactNode } from "react";
import { StepsButton } from "@/components/equation/StepsButton";
import { Tex } from "@/components/equation/Tex";
import { NumberField } from "@/components/params/NumberField";
import { SelectField } from "@/components/params/SelectField";
import { PlotCard } from "@/components/plots/PlotCard";
import { useStageCatalog } from "@/lib/api/CatalogProvider";
import type { LinkBudgetOut } from "@/lib/api/client";
import type { AntennaUiParams } from "@/lib/scenario/antennaParams";
import { LINK_RANGES, RADIOMETRIES, type LinkBudgetUi, type Radiometry } from "@/lib/scenario/linkBudget";
import { isCurved, type TrajectoryUi } from "@/lib/scenario/trajectory";
import type { SignalUiParams } from "@/lib/scenario/signalParams";
import { formatValue, formatWatts } from "@/lib/units";

interface LinkBudgetCardProps {
  link: LinkBudgetUi;
  onChange: (next: LinkBudgetUi) => void;
  budget?: LinkBudgetOut;
  error?: string;
  signal: SignalUiParams;
  antenna: AntennaUiParams;
  /** Seed of the receiver noise the Raw data block adds, or null when it adds none. */
  noiseSeed: number | null;
  /** Platform track: a curved one changes the range row and the subtitle. */
  trajectory: TrajectoryUi;
}

const RADIOMETRY_LABELS: Record<Radiometry, string> = {
  radar_equation: "Radar equation (σ, √W at the receiver)",
  normalized: "Normalized (A0, unitless)",
};

const PENDING = "…";

/** One row of the symbol table: an editable field, or a value inherited from another workspace. */
interface SymbolRow {
  symbol: string;
  quantity: string;
  value: ReactNode;
  /** Where the value comes from: text, or a link to the workspace that sets it. */
  from: ReactNode;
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

/** Radar equation of a reference target at the scene centre: fields, inherited values and the filled-in budget. */
export function LinkBudgetCard({ link, onChange, budget, error, signal, antenna, noiseSeed, trajectory }: LinkBudgetCardProps) {
  const curved = isCurved(trajectory);
  const stages = useStageCatalog();
  const equation = stages?.get("link_budget")?.steps.find((step) => step.title === "The radar equation")?.equation;

  /** A numeric field of the link budget; the label stays for screen readers, the Quantity column shows it. */
  const field = (key: keyof typeof LINK_RANGES, label: string, unit: string) => (
    <div className="w-40 [&_label>span:first-child]:sr-only">
      <NumberField
        label={label}
        unit={unit}
        value={link[key]}
        range={[...LINK_RANGES[key]]}
        onChange={(value) => onChange({ ...link, [key]: value })}
      />
    </div>
  );
  const inherited = (text: string | undefined) => text ?? PENDING;

  const rows: SymbolRow[] = [
    { symbol: "P_t", quantity: "Peak transmit power", value: field("transmitPowerW", "Peak transmit power", "W"), from: "This card" },
    {
      symbol: "G",
      quantity: "Antenna gain (directivity D)",
      value: inherited(budget && `${budget.gain.toFixed(2)} dBi`),
      from: <Link href="/antenna" className="text-sky-300 hover:underline">Antenna</Link>,
    },
    {
      symbol: "\\lambda",
      quantity: "Wavelength",
      value: inherited(
        budget && `${formatValue(budget.wavelength, 1e-2, 4)} cm (${antenna.carrierFrequencyGHz} GHz)`,
      ),
      from: <Link href="/antenna" className="text-sky-300 hover:underline">Antenna</Link>,
    },
    { symbol: "\\sigma", quantity: "Reference RCS", value: field("referenceRcsDbsm", "Reference RCS", "dBsm"), from: "This card" },
    {
      symbol: "R",
      quantity: curved
        ? "Slant range to the scene centre R_c (middle of the arc)"
        : "Slant range at the beam centre R(η_c)",
      value: inherited(budget && `${formatValue(budget.beam_center_range, 1e3, 6)} km`),
      from: curved ? "Scene (H, r_c)" : "Scene (H, θl, θr,c)",
    },
    { symbol: "L_s", quantity: "System loss", value: field("systemLossDb", "System loss", "dB"), from: "This card" },
    {
      symbol: "\\alpha",
      quantity: "One-way atmospheric attenuation",
      value: (
        <div className="space-y-1">
          {field("attenuationDbPerKm", "One-way atmospheric attenuation", "dB/km")}
          {budget && (
            <span className="text-xs text-[var(--color-muted)]">
              L_atm = {(10 * Math.log10(budget.atmospheric_loss_factor)).toFixed(3)} dB
            </span>
          )}
        </div>
      ),
      from: "This card",
    },
    { symbol: "k", quantity: "Boltzmann constant", value: "1.380649e-23 J/K", from: "Constant" },
    {
      symbol: "T_{ant}",
      quantity: "Antenna noise temperature",
      value: field("antennaTemperatureK", "Antenna noise temperature", "K"),
      from: "This card",
    },
    { symbol: "T_0", quantity: "Reference temperature", value: "290 K", from: "Constant" },
    { symbol: "F", quantity: "Noise figure", value: field("noiseFigureDb", "Noise figure", "dB"), from: "This card" },
    {
      symbol: "B",
      quantity: "Chirp bandwidth |K|T",
      value: inherited(budget && `${formatValue(budget.bandwidth, 1e6)} MHz`),
      from: <Link href="/signal" className="text-sky-300 hover:underline">Signal</Link>,
    },
    {
      symbol: "T",
      quantity: "Pulse duration",
      value: `${signal.pulseDurationUs} µs`,
      from: <Link href="/signal" className="text-sky-300 hover:underline">Signal</Link>,
    },
  ];

  return (
    <PlotCard
      title="Link budget"
      subtitle={
        curved
          ? "Radar equation of a reference target at the scene centre"
          : "Radar equation of a reference target at the scene centre, at its beam-centre crossing"
      }
      primitives={[
        "aperture_directivity",
        "beam_center_range",
        "two_way_atmospheric_loss",
        "received_power",
        "system_noise_temperature",
        "bandwidth",
        "thermal_noise_power",
        "pulse_snr",
        "time_bandwidth_product",
        "exposure_time",
        "azimuth_samples",
        "image_snr",
      ]}
    >
      <div className="flex flex-wrap items-end gap-3">
        <div className="w-80">
          <SelectField
            label="Amplitude model"
            value={link.radiometry}
            options={RADIOMETRIES}
            format={(value) => RADIOMETRY_LABELS[value]}
            onChange={(radiometry) => onChange({ ...link, radiometry })}
          />
        </div>
        <StepsButton stage="link_budget" title="Link budget" />
      </div>
      {link.radiometry === "normalized" && (
        <p className="mt-2 text-xs text-amber-300">
          Normalized: the raw data uses each target&apos;s unitless A0 and ignores these values; the budget below is
          only a prediction.
        </p>
      )}

      <div className="mt-4 overflow-x-auto">
        {equation ? (
          <Tex tex={equation} display />
        ) : (
          <p className="text-xs text-[var(--color-muted)]">Loading equation…</p>
        )}
      </div>

      <div className="mt-4 overflow-x-auto">
        <table className="w-full text-left text-xs">
          <thead className="text-[var(--color-muted)]">
            <tr>
              {["Symbol", "Quantity", "Value", "From"].map((heading) => (
                <th key={heading} className="py-1 pr-4 font-medium">
                  {heading}
                </th>
              ))}
            </tr>
          </thead>
          <tbody>
            {rows.map((row) => (
              <tr key={row.symbol} className="border-t border-white/10 align-middle">
                <td className="py-1.5 pr-4">
                  <Tex tex={row.symbol} />
                </td>
                <td className="pr-4">{row.quantity}</td>
                <td className="pr-4 tabular-nums">{row.value}</td>
                <td className="pr-4 text-[var(--color-muted)]">{row.from}</td>
              </tr>
            ))}
          </tbody>
        </table>
      </div>

      <div className="mt-4">
        <Values
          items={[
            ["Gain G", budget ? `${budget.gain.toFixed(2)} dBi` : PENDING],
            ["Received power P_r", budget ? formatWatts(budget.received_power) : PENDING],
            ["System temperature T_sys", budget ? `${budget.system_temperature.toFixed(1)} K` : PENDING],
            ["Noise power N", budget ? formatWatts(budget.noise_power) : PENDING],
            ["SNR_in", budget ? `${budget.snr_in.toFixed(2)} dB` : PENDING],
            [
              "Range gain",
              budget
                ? `${budget.range_gain.toFixed(2)} dB (BT = ${formatValue(budget.time_bandwidth_product, 1, 5)})`
                : PENDING,
            ],
            [
              "Azimuth samples N_a",
              budget ? `${budget.azimuth_samples} (${budget.azimuth_gain.toFixed(2)} dB)` : PENDING,
            ],
            ["Image SNR (ideal)", budget ? `${budget.image_snr.toFixed(2)} dB` : PENDING],
          ]}
        />
      </div>

      {budget && (
        <div className="mt-4 space-y-2">
          {(["received_power", "noise_power", "snr_in", "image_snr"] as const).map((name) => (
            <div key={name} className="overflow-x-auto">
              <Tex tex={budget.latex[name]} display />
            </div>
          ))}
        </div>
      )}

      <p className="mt-3 text-xs text-[var(--color-muted)]">
        Ideal: rectangular windows, no beam or window loss. Per-target values (Target placement) include the
        elevation weight.
        {link.radiometry === "radar_equation" && (
          <>
            {" "}
            {noiseSeed !== null
              ? `The Raw data block adds this noise N to every sample (seed ${noiseSeed}).`
              : "Receiver noise is off on the Raw data block."}{" "}
            <Link href="/processing" className="text-sky-300 hover:underline">
              Open Processing
            </Link>
          </>
        )}
      </p>
      {error && <p className="mt-2 text-xs text-amber-300">{error} Showing the last valid budget.</p>}
    </PlotCard>
  );
}

// Requirements: R-LNK-39.
