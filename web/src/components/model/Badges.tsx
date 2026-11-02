import type { ReviewStatus } from "@/lib/api/client";

export const REVIEW_LABEL: Record<ReviewStatus, string> = {
  unreviewed: "Unreviewed",
  ok: "OK",
  issue: "Issue",
};

const REVIEW_DOT: Record<ReviewStatus, string> = {
  unreviewed: "bg-white/30",
  ok: "bg-teal-400",
  issue: "bg-rose-400",
};

/** Review status of a node: gray unreviewed, teal ok, rose issue. */
export function ReviewDot({ status }: { status: ReviewStatus }) {
  return <span title={REVIEW_LABEL[status]} className={`h-2 w-2 shrink-0 rounded-full ${REVIEW_DOT[status]}`} />;
}

/** Number of assumptions and constraints on a node; nothing at zero. */
export function NoteBadge({ count }: { count: number }) {
  if (count === 0) return null;
  return (
    <span
      title={`${count} ${count === 1 ? "note" : "notes"}`}
      className="shrink-0 rounded-full bg-amber-400/15 px-1.5 text-[10px] text-amber-300"
    >
      ⚠ {count}
    </span>
  );
}

/** The scenario branch option a node belongs to. */
export function BranchBadge({ title }: { title: string }) {
  return (
    <span
      title={title}
      className="max-w-[7rem] shrink-0 truncate rounded-full border border-white/15 px-1.5 text-[10px] text-[var(--color-muted)]"
    >
      {title}
    </span>
  );
}
