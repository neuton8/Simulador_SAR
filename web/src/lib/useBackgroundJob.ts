import { useCallback, useEffect, useRef, useState } from "react";
import {
  cancelJob,
  clearStore,
  fetchCurrentJob,
  fetchMachine,
  fetchStore,
  startJob,
  type JobOut,
  type MachineOut,
  type ProcessingRequest,
  type StoreOut,
} from "@/lib/api/client";

export interface BackgroundJob {
  job: JobOut | undefined;
  store: StoreOut | undefined;
  /** Cores, memory and limits of the API machine, fetched with the store. */
  machine: MachineOut | undefined;
  /** Last failed start/cancel/clear, shown in the bar. */
  error: string | undefined;
  start: (request: ProcessingRequest) => void;
  cancel: () => void;
  clear: () => void;
}

const POLL_MS = 1000;

/** Changes whenever the job starts, stores a node or ends. */
function refreshKey(job: JobOut): string {
  const done = Object.values(job.nodes ?? {}).filter((status) => status === "done").length;
  return `${job.id}:${job.state}:${done}`;
}

function message(err: unknown): string {
  return err instanceof Error ? err.message : "Request failed.";
}

/**
 * Background job and store while `active`: fetched once on activation, then the job polled every 1 s while running.
 * `onRefresh` receives a new key whenever the job stores a node or ends; it is called from the fetch callbacks,
 * never synchronously in an effect body (lint rule `set-state-in-effect`).
 */
export function useBackgroundJob(active: boolean, onRefresh: (key: string) => void): BackgroundJob {
  const [job, setJob] = useState<JobOut>();
  const [store, setStore] = useState<StoreOut>();
  const [machine, setMachine] = useState<MachineOut>();
  const [error, setError] = useState<string>();
  const lastKey = useRef<string | null>(null);
  const clears = useRef(0);

  const refetchStore = useCallback(() => {
    fetchStore()
      .then(setStore)
      .catch(() => undefined);
    fetchMachine()
      .then(setMachine)
      .catch(() => undefined);
  }, []);

  /** Shows a job; when it changed since the last one, refetches the store and tells the caller. */
  const apply = useCallback(
    (next: JobOut, notify: boolean) => {
      setJob(next);
      const key = refreshKey(next);
      if (key === lastKey.current) return;
      lastKey.current = key;
      refetchStore();
      if (notify) onRefresh(key);
    },
    [onRefresh, refetchStore],
  );

  useEffect(() => {
    if (!active) return;
    const controller = new AbortController();
    fetchCurrentJob(controller.signal)
      .then((current) => {
        if (controller.signal.aborted) return;
        lastKey.current = null;
        apply(current, false);
      })
      .catch(() => undefined);
    fetchStore(controller.signal)
      .then(setStore)
      .catch(() => undefined);
    fetchMachine(controller.signal)
      .then(setMachine)
      .catch(() => undefined);
    return () => controller.abort();
  }, [active, apply]);

  const running = job?.state === "running";
  useEffect(() => {
    if (!active || !running) return;
    let stopped = false;
    let timer: ReturnType<typeof setTimeout>;
    const tick = () => {
      fetchCurrentJob()
        .then((current) => {
          if (!stopped) apply(current, true);
        })
        .catch(() => undefined)
        .finally(() => {
          if (!stopped) timer = setTimeout(tick, POLL_MS);
        });
    };
    timer = setTimeout(tick, POLL_MS);
    return () => {
      stopped = true;
      clearTimeout(timer);
    };
  }, [active, running, apply]);

  const start = useCallback(
    (request: ProcessingRequest) => {
      setError(undefined);
      startJob(request)
        .then((started) => apply(started, true))
        .catch((err: unknown) => setError(message(err)));
    },
    [apply],
  );

  const cancel = useCallback(() => {
    setError(undefined);
    cancelJob()
      .then((cancelled) => apply(cancelled, true))
      .catch((err: unknown) => setError(message(err)));
  }, [apply]);

  const clear = useCallback(() => {
    setError(undefined);
    clearStore()
      .then((cleared) => {
        setStore(cleared);
        clears.current += 1;
        onRefresh(`clear:${clears.current}`);
      })
      .catch((err: unknown) => setError(message(err)));
  }, [onRefresh]);

  return { job, store, machine, error, start, cancel, clear };
}
