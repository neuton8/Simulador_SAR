"use client";

import { Fragment } from "react";
import { API_URL, isLocalApi, type GpuOut, type SystemOut } from "@/lib/api/client";
import { formatBytes } from "@/lib/units";
import { useSystemStatus } from "@/lib/useSystemStatus";
import { GlassPanel } from "./GlassPanel";

/** Fill colour of the RAM bar: teal under 80 % used, amber to 90 %, rose above. */
function ramColor(used: number): string {
  if (used > 0.9) return "bg-rose-400";
  if (used >= 0.8) return "bg-amber-400";
  return "bg-teal-400";
}

function gpuText(gpu: GpuOut): string {
  let text = `GPU ${gpu.name}`;
  if (gpu.memory_used != null && gpu.memory_total != null) {
    text += ` · ${formatBytes(gpu.memory_used)} of ${formatBytes(gpu.memory_total)} VRAM`;
  } else if (gpu.kind === "integrated") {
    text += " · integrated, shares system RAM";
  }
  if (gpu.utilization != null) text += ` · ${Math.round(100 * gpu.utilization)} %`;
  return text;
}

function Readings({ system }: { system: SystemOut }) {
  const used = system.total_ram > 0 ? Math.min(1, Math.max(0, 1 - system.available_ram / system.total_ram)) : 0;
  return (
    <div className="flex items-center gap-4">
      <span className="text-white/80" title={API_URL}>
        {isLocalApi() ? "local" : "server"} · {system.hostname}
      </span>
      <span className="flex items-center gap-2">
        RAM
        <span className="h-1.5 w-20 overflow-hidden rounded-full bg-white/10">
          <span className={`block h-full rounded-full ${ramColor(used)}`} style={{ width: `${100 * used}%` }} />
        </span>
        {formatBytes(system.available_ram)} of {formatBytes(system.total_ram)} free
      </span>
      {system.api_rss != null && (
        <span className="hidden sm:inline">
          · simulator {formatBytes(system.api_rss + (system.job_rss ?? 0))}
          {system.job_rss != null && ` (job ${formatBytes(system.job_rss)})`}
        </span>
      )}
      <span>
        {system.gpus.length === 0
          ? "GPU none visible"
          : system.gpus.map((gpu, index) => (
              <Fragment key={gpu.pci_address}>
                {index > 0 && " · "}
                {gpuText(gpu)}
              </Fragment>
            ))}
      </span>
    </div>
  );
}

/** Fixed strip at the very top of every page: RAM and GPUs of the machine running the API. */
export function SystemStrip() {
  const { system, error } = useSystemStatus();
  return (
    <div className="fixed inset-x-0 top-0 z-50">
      <GlassPanel
        radius={0}
        className="flex h-7 items-center justify-center gap-4 overflow-hidden px-4 text-xs whitespace-nowrap tabular-nums text-[var(--color-muted)]"
      >
        {system ? (
          <Readings system={system} />
        ) : error ? (
          <span>Machine status unavailable: is the API running?</span>
        ) : (
          <span>Reading the machine…</span>
        )}
      </GlassPanel>
    </div>
  );
}
