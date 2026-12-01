"use client";

import Link from "next/link";
import { CheckboxField } from "@/components/params/CheckboxField";
import { NumberField } from "@/components/params/NumberField";
import { SeedField } from "@/components/params/SeedField";
import { SelectField } from "@/components/params/SelectField";
import { useState } from "react";
import { useScenarioLocked } from "@/lib/jobStore";
import {
  FIELDS,
  isVisible,
  resolveParams,
  SIGNAL_LINKED,
  visibleBackprojectionFields,
  type BlockInstance,
  type FieldSpec,
  type ParamValue,
} from "@/lib/processing/blocks";
import type { SignalUiParams } from "@/lib/scenario/signalParams";

interface BlockParamsFormProps {
  instance: BlockInstance;
  signal: SignalUiParams;
  onParams: (params: Record<string, ParamValue>) => void;
  onFollowSignal: (follow: boolean) => void;
  /** Param keys shown but not editable. */
  disabledKeys?: readonly string[];
  /** Kind of the scenario's platform trajectory; the sub-aperture fields show on any kind but "straight" (R-PRC-84). The scenario's trajectory kind; curved kinds show the sub-aperture fields. */
  trajectoryKind?: string;
}

const RAD_TO_DEG = 180 / Math.PI;
/** A number to the digits a form field shows (rad to degrees leaves float noise). */
const shown = (value: number) => String(Number(value.toPrecision(10)));

/** Number field of an optional value: blank is null (auto); a typed number outside the range is flagged and not reported. */
function OptionalNumberField({
  label,
  unit,
  value,
  range,
  scale,
  disabled,
  onChange,
}: {
  label: string;
  unit?: string;
  value: number | null;
  range: [number, number];
  /** Displayed value = stored value × scale (degrees: 180/π). */
  scale: number;
  disabled: boolean;
  onChange: (value: number | null) => void;
}) {
  const locked = useScenarioLocked();
  const off = disabled || locked;
  const [text, setText] = useState(value === null ? "" : shown(value * scale));
  const [invalid, setInvalid] = useState(false);

  const handle = (raw: string) => {
    setText(raw);
    if (raw.trim() === "") {
      setInvalid(false);
      onChange(null);
      return;
    }
    const parsed = Number(raw);
    const stored = parsed / scale;
    if (!Number.isFinite(parsed) || stored < range[0] || stored > range[1]) {
      setInvalid(true);
      return;
    }
    setInvalid(false);
    onChange(stored);
  };

  return (
    <label className={`block text-xs ${off ? "opacity-50" : ""}`}>
      <span className="text-[var(--color-muted)]">{label}</span>
      <span
        className={`mt-1 flex items-center rounded-lg bg-white/8 ring-1 ${
          invalid ? "ring-red-400" : "ring-white/10 focus-within:ring-white/40"
        }`}
      >
        <input
          type="number"
          inputMode="decimal"
          step="any"
          disabled={off}
          value={text}
          placeholder="auto"
          onChange={(event) => handle(event.target.value)}
          className="min-w-0 w-full bg-transparent px-2.5 py-1.5 text-sm tabular-nums outline-none"
        />
        {unit && <span className="shrink-0 pr-2.5 whitespace-nowrap text-[var(--color-muted)]">{unit}</span>}
      </span>
    </label>
  );
}

/** The fields of a block shown for its params: Back-projection hides the ground-grid ones as its grid and the track say. */
function visibleFields(block: BlockInstance["block"], effective: Record<string, ParamValue>, curved: boolean): FieldSpec[] {
  if (block === "backprojection") {
    const keys = visibleBackprojectionFields(effective, curved);
    return FIELDS.backprojection.filter((field) => keys.includes(field.key));
  }
  return FIELDS[block].filter((field) => isVisible(field, effective));
}

const FOLLOW_TEXT: Record<string, string> = {
  range_compression: "Window and filter design follow the Signal workspace.",
  azimuth_compression: "The window follows the Signal workspace.",
  range_correlation: "The window follows the Signal workspace.",
  azimuth_correlation: "The window follows the Signal workspace.",
  backprojection: "The window follows the Signal workspace.",
};

/** Parameter fields of one block, with the 'Same as Signal' switch where the block has one. */
export function BlockParamsForm({
  instance,
  signal,
  onParams,
  onFollowSignal,
  disabledKeys = [],
  trajectoryKind = "straight",
}: BlockParamsFormProps) {
  const linked = SIGNAL_LINKED[instance.block] ?? [];
  const effective = resolveParams(instance, signal);
  const following = linked.length > 0 && instance.followSignal;
  const fields = visibleFields(instance.block, effective, trajectoryKind !== "straight");

  return (
    <div className="space-y-3">
      {linked.length > 0 && (
        <>
          <CheckboxField
            label="Same as Signal"
            description={FOLLOW_TEXT[instance.block]}
            checked={instance.followSignal}
            onChange={onFollowSignal}
          />
          {following && (
            <dl className="grid grid-cols-[auto_1fr] gap-x-3 gap-y-1 text-xs">
              {fields
                .filter((field) => linked.includes(field.key))
                .map((field) => (
                  <div key={field.key} className="contents">
                    <dt className="text-[var(--color-muted)]">{field.label}</dt>
                    <dd className="tabular-nums">
                      {field.kind === "select"
                        ? (field.labels?.[String(effective[field.key])] ?? String(effective[field.key]))
                        : String(effective[field.key])}
                    </dd>
                  </div>
                ))}
            </dl>
          )}
          <Link href="/signal" className="block text-xs text-sky-300 hover:underline">
            Edit in Signal
          </Link>
        </>
      )}
      {fields
        .filter((field) => !(following && linked.includes(field.key)))
        .map((field) => {
          const value = effective[field.key];
          if (field.kind === "dataset") return null;
          if (field.kind === "number" && field.optional) {
            const scale = field.degrees ? RAD_TO_DEG : 1;
            return (
              <OptionalNumberField
                key={field.key}
                label={field.label}
                unit={field.unit}
                value={value as number | null}
                range={field.range}
                scale={scale}
                disabled={disabledKeys.includes(field.key)}
                onChange={(v) => onParams({ ...instance.params, [field.key]: v })}
              />
            );
          }
          if (field.kind === "number") {
            return (
              <NumberField
                key={field.key}
                label={field.label}
                unit={field.unit}
                value={value as number}
                range={field.range}
                step={field.integer ? 1 : "any"}
                disabled={disabledKeys.includes(field.key)}
                onChange={(v) => onParams({ ...instance.params, [field.key]: field.integer ? Math.round(v) : v })}
              />
            );
          }
          if (field.kind === "select") {
            return (
              <SelectField<string | number>
                key={field.key}
                label={field.label}
                value={value as string | number}
                options={field.options}
                format={(option) => field.labels?.[String(option)] ?? String(option)}
                disabled={disabledKeys.includes(field.key)}
                onChange={(v) => onParams({ ...instance.params, [field.key]: v })}
              />
            );
          }
          if (field.kind === "seed") {
            return (
              <SeedField
                key={field.key}
                label={field.label}
                value={value as number}
                range={field.range}
                disabled={disabledKeys.includes(field.key)}
                onChange={(v) => onParams({ ...instance.params, [field.key]: v })}
              />
            );
          }
          return (
            <CheckboxField
              key={field.key}
              label={field.label}
              checked={value as boolean}
              onChange={(v) => onParams({ ...instance.params, [field.key]: v })}
            />
          );
        })}
    </div>
  );
}
