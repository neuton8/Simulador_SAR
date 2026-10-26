import { GlassPanel } from "@/components/glass/GlassPanel";
import { ExplainButton } from "@/components/equation/ExplainButton";
import type { PointTargetOut, SignalDesignOut } from "@/lib/api/client";
import { SIGNAL_DERIVED_HELP } from "@/lib/help/signalHelp";
import type { HelpContent } from "@/lib/help/types";
import { formatValue } from "@/lib/units";

interface DerivedValuesProps {
  signal?: SignalDesignOut;
  pointTarget?: PointTargetOut;
}

export type Tone = "good" | "warn" | "bad";
export const TONES: Record<Tone, string> = {
  good: "bg-emerald-400/15 text-emerald-300",
  warn: "bg-amber-400/15 text-amber-300",
  bad: "bg-red-400/15 text-red-300",
};

export function oversamplingBadge(alpha: number): { text: string; tone: Tone } {
  if (alpha < 1) return { text: "aliasing", tone: "bad" };
  if (alpha < 1.1) return { text: "tight", tone: "warn" };
  if (alpha <= 1.4) return { text: "typical", tone: "good" };
  return { text: "oversampled", tone: "warn" };
}

interface CardProps {
  label: string;
  value: string;
  badge?: { text: string; tone: Tone };
  help: HelpContent;
}

function Card({ label, value, badge, help }: CardProps) {
  return (
    <GlassPanel radius={16} className="px-4 py-3">
      <div className="flex items-start justify-between gap-2">
        <div className="text-[11px] text-[var(--color-muted)]">{label}</div>
        <ExplainButton title={label} help={help} />
      </div>
      <div className="mt-0.5 flex items-center gap-2">
        <span className="text-lg font-semibold tabular-nums">{value}</span>
        {badge && (
          <span className={`rounded-full px-2 py-0.5 text-[10px] font-medium ${TONES[badge.tone]}`}>
            {badge.text}
          </span>
        )}
      </div>
    </GlassPanel>
  );
}

export function DerivedValues({ signal, pointTarget }: DerivedValuesProps) {
  if (!signal) return null;
  const tbp = signal.time_bandwidth_product;
  return (
    <div className="grid grid-cols-2 gap-3 md:grid-cols-3 xl:grid-cols-5">
      <Card
        label="Bandwidth B"
        value={`${formatValue(signal.bandwidth, 1e6)} MHz`}
        help={SIGNAL_DERIVED_HELP.bandwidth}
      />
      <Card
        label="Time-bandwidth product"
        value={formatValue(tbp, 1, 5)}
        badge={tbp > 100 ? { text: "POSP accurate", tone: "good" } : { text: "POSP approximate", tone: "warn" }}
        help={SIGNAL_DERIVED_HELP.timeBandwidth}
      />
      <Card
        label="Oversampling ratio"
        value={formatValue(signal.oversampling_ratio, 1)}
        badge={oversamplingBadge(signal.oversampling_ratio)}
        help={SIGNAL_DERIVED_HELP.oversampling}
      />
      <Card
        label="Samples Np / NFFT"
        value={`${signal.num_samples} / ${pointTarget?.fft_length ?? "…"}`}
        help={SIGNAL_DERIVED_HELP.samples}
      />
      <Card
        label="3 dB resolution (rect)"
        value={`${formatValue(signal.resolution_3db, 1e-9)} ns`}
        help={SIGNAL_DERIVED_HELP.resolution}
      />
    </div>
  );
}
