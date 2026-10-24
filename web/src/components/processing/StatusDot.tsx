import type { NodeStatus } from "@/lib/useProcessingRun";

export const STATUS_LABEL: Record<NodeStatus, string> = {
  idle: "Idle",
  running: "Running…",
  done: "Done",
  error: "Error",
  blocked: "Blocked",
};

const COLOR: Record<NodeStatus, string> = {
  idle: "bg-white/30",
  running: "bg-sky-400 animate-pulse",
  done: "bg-teal-400",
  error: "bg-amber-400",
  blocked: "bg-rose-400/60",
};

export function StatusDot({ status }: { status: NodeStatus }) {
  return <span title={STATUS_LABEL[status]} className={`inline-block h-2 w-2 shrink-0 rounded-full ${COLOR[status]}`} />;
}
