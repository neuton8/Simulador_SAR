"use client";

import { type NodeProps } from "@xyflow/react";
import { useContext } from "react";
import { SaveButton } from "@/components/plots/SaveButton";
import { CanvasActions } from "./CanvasActions";
import { dropClass, type BlockFlowNode } from "./flow";
import { DropZone, InPort, OutPort } from "./Ports";
import { StatusDot } from "./StatusDot";

const ACCENT: Record<string, string> = {
  source: "border-l-slate-300",
  transform: "border-l-sky-400",
  range: "border-l-teal-400",
  azimuth: "border-l-violet-400",
  analysis: "border-l-amber-400",
};

export function Thumbnail({ src, status }: { src: string | null; status: string }) {
  return (
    <div
      className="mt-1.5 flex h-[96px] items-center justify-center rounded-md bg-black/40 bg-[length:100%_100%] bg-no-repeat text-[11px] text-[var(--color-muted)]"
      style={src ? { backgroundImage: `url(${src})` } : undefined}
    >
      {!src && (status === "running" ? "Running…" : "No image yet")}
    </div>
  );
}

/** Block time, path total and Back-projection line under a card's caption; a line shows only when non-empty. */
export function TimingLines({ timing, total, bpLine }: { timing: string; total: string; bpLine: string }) {
  const first = [timing, total].filter(Boolean).join(" · ");
  return (
    <>
      {first && (
        <p title={first} className="line-clamp-1 text-[10px] text-[var(--color-muted)]">
          {first}
        </p>
      )}
      {bpLine && (
        <p title={bpLine} className="line-clamp-1 text-[10px] text-[var(--color-muted)]">
          {bpLine}
        </p>
      )}
    </>
  );
}

/** A processing block: title, status, dB thumbnail and a one-line caption. */
export function BlockNode({ id, data, selected, isConnectable }: NodeProps<BlockFlowNode>) {
  const actions = useContext(CanvasActions);
  return (
    <div
      className={`flex h-full w-full flex-col rounded-xl border border-l-4 bg-[#101622] p-2 text-xs ${
        selected ? "border-sky-400" : "border-white/15"
      } ${ACCENT[data.category] ?? ACCENT.transform} transition-opacity ${dropClass(data.drop)}`}
    >
      {!data.isSource && <InPort connectable={isConnectable} muted={data.inGroup} />}
      <div className="flex items-center justify-between gap-2">
        <span className="truncate font-semibold">{data.title}</span>
        <span className="flex shrink-0 items-center gap-1.5">
          {data.thumbnail && actions && (
            <SaveButton compact label={`Save ${data.title} as PNG`} onSave={() => actions.saveImage(id)} />
          )}
          <StatusDot status={data.status} />
        </span>
      </div>
      <Thumbnail src={data.thumbnail} status={data.status} />
      <p
        title={data.caption}
        className={`mt-1 line-clamp-1 ${data.status === "error" ? "text-amber-300" : "text-[var(--color-muted)]"}`}
      >
        {data.caption}
      </p>
      {data.warning && (
        <p title={data.warning} className="line-clamp-1 text-[10px] text-amber-300">
          {data.warning}
        </p>
      )}
      <TimingLines timing={data.timing} total={data.total} bpLine={data.bpLine} />
      {!data.isSink && <OutPort connectable={isConnectable} muted={data.inGroup} />}
      <DropZone nodeId={id} drop={data.drop} connectable={isConnectable} />
    </div>
  );
}
