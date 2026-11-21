import { useSyncExternalStore } from "react";
import { cancelJob, fetchCurrentJob, startJob, type JobOut, type ProcessingRequest } from "@/lib/api/client";

/** Poll intervals: while a job runs, and otherwise (a job started elsewhere locks this tab within 5 s). */
const RUNNING_POLL_MS = 1000;
const IDLE_POLL_MS = 5000;

let job: JobOut | undefined;
/** Bumped by every write, so a poll sent before a start or cancel cannot overwrite its answer. */
let version = 0;
let timer: ReturnType<typeof setTimeout> | undefined;
let inFlight = false;
/** React subscribers; polling runs while there is one. */
const listeners = new Set<() => void>();
const jobListeners = new Set<(job: JobOut) => void>();

function set(next: JobOut): void {
  version += 1;
  job = next;
  listeners.forEach((listener) => listener());
  jobListeners.forEach((listener) => listener(next));
}

function schedule(): void {
  clearTimeout(timer);
  if (listeners.size === 0) return;
  timer = setTimeout(poll, job?.state === "running" ? RUNNING_POLL_MS : IDLE_POLL_MS);
}

function poll(): void {
  clearTimeout(timer);
  if (listeners.size === 0 || document.visibilityState !== "visible" || inFlight) return;
  inFlight = true;
  const seen = version;
  fetchCurrentJob()
    .then((next) => {
      if (version === seen) set(next);
    })
    .catch(() => undefined) // a failed or slow poll keeps the last state
    .finally(() => {
      inFlight = false;
      schedule();
    });
}

function subscribe(listener: () => void): () => void {
  listeners.add(listener);
  if (listeners.size === 1) {
    document.addEventListener("visibilitychange", poll);
    poll();
  }
  return () => {
    listeners.delete(listener);
    if (listeners.size === 0) {
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", poll);
    }
  };
}

/** The background job as last polled; undefined until the first answer (and during SSR). */
export function getJob(): JobOut | undefined {
  return job;
}

export function useJob(): JobOut | undefined {
  return useSyncExternalStore(subscribe, getJob, () => undefined);
}

/** True while a background job runs: the scenario then refuses edits that change the processing request. */
export function isScenarioLocked(): boolean {
  return job?.state === "running";
}

export function useScenarioLocked(): boolean {
  return useSyncExternalStore(subscribe, isScenarioLocked, () => false);
}

/** Calls `listener` with every job written (poll, start, cancel); does not start polling. */
export function onJobChange(listener: (job: JobOut) => void): () => void {
  jobListeners.add(listener);
  return () => {
    jobListeners.delete(listener);
  };
}

/**
 * Starts a job; its answer locks the scenario at once. Rejects with the API message (409 while one runs).
 * `fresh` makes the worker delete the graph's stored nodes except Raw data first.
 */
export async function startBackgroundJob(request: ProcessingRequest, fresh = false): Promise<void> {
  set(await startJob(request, fresh));
  schedule();
}

/** Cancels the running job; its answer lifts the lock at once. */
export async function cancelBackgroundJob(): Promise<void> {
  set(await cancelJob());
  schedule();
}

/** Blocks finished (done, error or blocked) and the total in a job's status. */
export function jobCounts(job: JobOut): { finished: number; total: number } {
  const statuses = Object.values(job.nodes ?? {});
  return { finished: statuses.filter((s) => s !== "queued" && s !== "running").length, total: statuses.length };
}
