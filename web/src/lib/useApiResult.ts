import { useEffect, useEffectEvent, useState } from "react";
import { errorMessage, failed, inputKey, isLoading, succeeded, type ApiResultState } from "@/lib/apiResult";

export interface ApiResult<T> {
  /** Last good result: kept while the next request loads, and on a failure when `keepOnError`. */
  data: T | undefined;
  /** Message of the last failed request; stays until a later request succeeds. */
  error: string | undefined;
  /** The current input's request has not settled yet. */
  loading: boolean;
}

export interface ApiResultOptions {
  /** Keep the last good result when a request fails (default true). */
  keepOnError?: boolean;
}

/**
 * The API result for `input`, fetched again whenever `input` changes by value (its JSON is the key); null fetches
 * nothing and keeps what is shown. One request in flight: a change aborts the previous one, and only the current
 * input's request writes state. `fetcher` must read nothing but its arguments: what it reads elsewhere is not in the
 * key, so a change to it would not refetch.
 */
export function useApiResult<I, T>(
  input: I | null,
  fetcher: (input: I, signal: AbortSignal) => Promise<T>,
  { keepOnError = true }: ApiResultOptions = {},
): ApiResult<T> {
  const key = inputKey(input);
  const [state, setState] = useState<ApiResultState<T>>({ key: null });
  // Reads the input and fetcher of the render that started the request; the effect calls it only when key !== null.
  const fetchInput = useEffectEvent((signal: AbortSignal) => fetcher(input as I, signal));

  useEffect(() => {
    if (key === null) return;
    const controller = new AbortController();
    fetchInput(controller.signal)
      .then((data) => {
        if (controller.signal.aborted) return;
        setState(succeeded(key, data));
      })
      .catch((err: unknown) => {
        if (controller.signal.aborted) return;
        setState((previous) => failed(previous, key, errorMessage(err), keepOnError));
      });
    return () => controller.abort();
  }, [key, keepOnError]);

  return { data: state.data, error: state.error, loading: isLoading(state, key) };
}
