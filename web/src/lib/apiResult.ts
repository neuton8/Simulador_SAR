/** State of one keyed API request: `key` of the request that last settled, its last good result and its error. */
export interface ApiResultState<T> {
  key: string | null;
  data?: T;
  error?: string;
}

/** The key of an input: its JSON, so inputs equal by value share a key; null for no input. */
export function inputKey<I>(input: I | null): string | null {
  return input === null ? null : JSON.stringify(input);
}

/** The message shown for a failed request. */
export function errorMessage(err: unknown): string {
  return err instanceof Error ? err.message : "Request failed.";
}

/** State after the request of `key` returned `data`: the new result and no error. */
export function succeeded<T>(key: string, data: T): ApiResultState<T> {
  return { key, data };
}

/** State after the request of `key` failed: its error, plus the previous result when `keepOnError`. */
export function failed<T>(
  previous: ApiResultState<T>,
  key: string,
  message: string,
  keepOnError: boolean,
): ApiResultState<T> {
  return keepOnError ? { ...previous, key, error: message } : { key, error: message };
}

/** True while the request of `key` has not settled; a null key (nothing to fetch) never loads. */
export function isLoading(state: ApiResultState<unknown>, key: string | null): boolean {
  return key !== null && state.key !== key;
}
