import { describe, expect, it } from "vitest";
import { errorMessage, failed, inputKey, isLoading, succeeded } from "./apiResult";

describe("inputKey", () => {
  it("returns null for a null input", () => {
    expect(inputKey(null)).toBeNull();
  });

  it("gives inputs equal by value the same key", () => {
    const first = inputKey({ a: 1, b: [2, 3] });
    const second = inputKey({ a: 1, b: [2, 3] });
    expect(first).toBe(second);
    expect(first).toBe('{"a":1,"b":[2,3]}');
  });

  it("gives different values different keys", () => {
    expect(inputKey({ a: 1 })).not.toBe(inputKey({ a: 2 }));
  });
});

describe("errorMessage", () => {
  it("returns an Error's message", () => {
    expect(errorMessage(new Error("boom"))).toBe("boom");
  });

  it("falls back for anything else", () => {
    expect(errorMessage("boom")).toBe("Request failed.");
    expect(errorMessage(undefined)).toBe("Request failed.");
  });
});

describe("succeeded", () => {
  it("stores the key and data with no error", () => {
    const state = succeeded("k2", 2);
    expect(state).toEqual({ key: "k2", data: 2 });
    expect(state.error).toBeUndefined();
  });
});

describe("failed", () => {
  it("keeps the last good data when keepOnError", () => {
    expect(failed({ key: "k1", data: 1 }, "k2", "boom", true)).toEqual({ key: "k2", data: 1, error: "boom" });
  });

  it("replaces an older error", () => {
    expect(failed({ key: "k1", data: 1, error: "old" }, "k2", "new", true)).toEqual({
      key: "k2",
      data: 1,
      error: "new",
    });
  });

  it("drops the data when keepOnError is false", () => {
    const state = failed({ key: "k1", data: 1 }, "k2", "boom", false);
    expect(state).toEqual({ key: "k2", error: "boom" });
    expect(state.data).toBeUndefined();
  });

  it("has no data when the first request fails", () => {
    const state = failed<number>({ key: null }, "k1", "boom", true);
    expect(state).toEqual({ key: "k1", error: "boom" });
    expect(state.data).toBeUndefined();
  });

  it("leaves the previous state unchanged", () => {
    const previous = { key: "k1", data: 1 };
    failed(previous, "k2", "boom", true);
    expect(previous).toEqual({ key: "k1", data: 1 });
  });
});

describe("isLoading", () => {
  it("is true before the first request settles", () => {
    expect(isLoading({ key: null }, "k1")).toBe(true);
  });

  it("is false once the current key settled, with data or with an error", () => {
    expect(isLoading({ key: "k1", data: 1 }, "k1")).toBe(false);
    expect(isLoading({ key: "k1", error: "x" }, "k1")).toBe(false);
  });

  it("is true while a new key loads", () => {
    expect(isLoading({ key: "k1", data: 1 }, "k2")).toBe(true);
  });

  it("is false for a null key", () => {
    expect(isLoading({ key: "k1" }, null)).toBe(false);
    expect(isLoading({ key: null }, null)).toBe(false);
  });
});
