import { useEffect, useState } from "react";
import { fetchSystem, type SystemOut } from "@/lib/api/client";

export interface SystemStatus {
  system: SystemOut | undefined;
  /** Last failed fetch (the last good values stay shown). */
  error: string | undefined;
}

/** GET /system now and every `intervalMs` while the tab is visible; paused while hidden, fetched again on return. */
export function useSystemStatus(intervalMs = 5000): SystemStatus {
  const [status, setStatus] = useState<SystemStatus>({ system: undefined, error: undefined });

  useEffect(() => {
    const controller = new AbortController();
    let timer: ReturnType<typeof setTimeout> | undefined;
    let inFlight = false;

    const poll = () => {
      clearTimeout(timer);
      if (document.visibilityState !== "visible" || inFlight) return;
      inFlight = true;
      fetchSystem(controller.signal)
        .then((system) => setStatus({ system, error: undefined }))
        .catch((err: unknown) => {
          if (controller.signal.aborted) return;
          const message = err instanceof Error ? err.message : "Request failed.";
          setStatus((previous) => ({ ...previous, error: message }));
        })
        .finally(() => {
          inFlight = false;
          if (!controller.signal.aborted) timer = setTimeout(poll, intervalMs);
        });
    };

    document.addEventListener("visibilitychange", poll);
    poll();
    return () => {
      controller.abort();
      clearTimeout(timer);
      document.removeEventListener("visibilitychange", poll);
    };
  }, [intervalMs]);

  return status;
}
