"use client";

import Link from "next/link";
import { CheckboxField } from "@/components/params/CheckboxField";
import { NumberField } from "@/components/params/NumberField";
import { SeedField } from "@/components/params/SeedField";
import { SelectField } from "@/components/params/SelectField";
import { FIELDS, isVisible, resolveParams, SIGNAL_LINKED, type BlockInstance, type ParamValue } from "@/lib/processing/blocks";
import type { SignalUiParams } from "@/lib/scenario/signalParams";

interface BlockParamsFormProps {
  instance: BlockInstance;
  signal: SignalUiParams;
  onParams: (params: Record<string, ParamValue>) => void;
  onFollowSignal: (follow: boolean) => void;
  /** Param keys shown but not editable. */
  disabledKeys?: readonly string[];
}

const FOLLOW_TEXT: Record<string, string> = {
  range_compression: "Window and filter design follow the Signal workspace.",
  azimuth_compression: "The window follows the Signal workspace.",
  range_correlation: "The window follows the Signal workspace.",
  azimuth_correlation: "The window follows the Signal workspace.",
  backprojection: "The window follows the Signal workspace.",
};

/** Parameter fields of one block, with the 'Same as Signal' switch where the block has one. */
export function BlockParamsForm({ instance, signal, onParams, onFollowSignal, disabledKeys = [] }: BlockParamsFormProps) {
  const linked = SIGNAL_LINKED[instance.block] ?? [];
  const effective = resolveParams(instance, signal);
  const following = linked.length > 0 && instance.followSignal;
  const fields = FIELDS[instance.block].filter((field) => isVisible(field, effective));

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
