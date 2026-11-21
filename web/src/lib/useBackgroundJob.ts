import { useCallback, useEffect, useRef, useState } from "react";
import {
  clearStore,
  fetchMachine,
  fetchStore,
  type JobOut,
  type MachineOut,
  type ProcessingRequest,
  type StoreOut,
} from "@/lib/api/client";
import { errorMessage } from "@/lib/apiResult";
import { cancelBackgroundJob, getJob, onJobChange, startBackgroundJob, useJob } from "@/lib/jobStore";

export interface BackgroundJob {
  job: JobOut | undefined;
  store: StoreOut | undefined;
  /** Cores, memory and limits of the API machine, fetched with the store. */
  machine: MachineOut | undefined;
  /** Last failed start/cancel/clear, shown in the bar. */
  error: string | undefined;
  /** `fresh` recomputes every node except Raw data. */
  start: (request: ProcessingRequest, fresh?: boolean) => void;
  cancel: () => void;
  clear: () => void;
}

/** Changes whenever the job starts, stores a node or ends. */
function refreshKey(job: JobOut): string {
  const done = Object.values(job.nodes ?? {}).filter((status) => status === "done").length;
  return `${job.id}:${job.state}:${done}`;
}

/**
 * Background job and store while `active`: the job comes from the app-wide job store (`jobStore`), the store and
 * machine are fetched on activation and again whenever the job stores a node or ends.
 * `onRefresh` receives a new key whenever the job stores a node or ends; it is called from the job store's fetch
 * callbacks, never synchronously in an effect body (lint rule `set-state-in-effect`).
 */
export function useBackgroundJob(active: boolean, onRefresh: (key: string) => void): BackgroundJob {
  const job = useJob();
  const [store, setStore] = useState<StoreOut>();
  const [machine, setMachine] = useState<MachineOut>();
  const [error, setError] = useState<string>();
  const clears = useRef(0);

  const refetchStore = useCallback(() => {
    fetchStore()
      .then(setStore)
      .catch(() => undefined);
    fetchMachine()
      .then(setMachine)
      .catch(() => undefined);
  }, []);

  useEffect(() => {
    if (!active) return;
    const controller = new AbortController();
    fetchStore(controller.signal)
      .then(setStore)
      .catch(() => undefined);
    fetchMachine(controller.signal)
      .then(setMachine)
      .catch(() => undefined);
    return () => controller.abort();
  }, [active]);

  useEffect(() => {
    if (!active) return;
    const current = getJob();
    let lastKey = current ? refreshKey(current) : null;
    return onJobChange((next) => {
      const key = refreshKey(next);
      if (key === lastKey) return;
      lastKey = key;
      refetchStore();
      onRefresh(key);
    });
  }, [active, onRefresh, refetchStore]);

  const start = useCallback((request: ProcessingRequest, fresh = false) => {
    setError(undefined);
    startBackgroundJob(request, fresh).catch((err: unknown) => setError(errorMessage(err)));
  }, []);

  const cancel = useCallback(() => {
    setError(undefined);
    cancelBackgroundJob().catch((err: unknown) => setError(errorMessage(err)));
  }, []);

  const clear = useCallback(() => {
    setError(undefined);
    clearStore()
      .then((cleared) => {
        setStore(cleared);
        clears.current += 1;
        onRefresh(`clear:${clears.current}`);
      })
      .catch((err: unknown) => setError(errorMessage(err)));
  }, [onRefresh]);

  return { job, store, machine, error, start, cancel, clear };
}
