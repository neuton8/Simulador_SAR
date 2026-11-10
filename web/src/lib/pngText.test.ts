import { describe, expect, it } from "vitest";
import { crc32, itxtChunk, withTextChunks } from "./pngText";

function ascii(s: string): Uint8Array {
  return new TextEncoder().encode(s);
}

/** A 45-byte PNG skeleton: signature, a zeroed IHDR with a dummy checksum, and an IEND chunk. */
const PNG = new Uint8Array([
  137, 80, 78, 71, 13, 10, 26, 10,
  0, 0, 0, 13,
  ...ascii("IHDR"),
  ...new Array<number>(13).fill(0),
  1, 2, 3, 4,
  0, 0, 0, 0,
  ...ascii("IEND"),
  0xae, 0x42, 0x60, 0x82,
]);

describe("crc32", () => {
  it("matches the known checksums", () => {
    expect(crc32(ascii("123456789"))).toBe(0xcbf43926);
    expect(crc32(ascii("IEND"))).toBe(0xae426082);
    expect(crc32(new Uint8Array())).toBe(0);
  });
});

describe("itxtChunk", () => {
  it("builds the bytes of a small chunk", () => {
    expect([...itxtChunk("Title", "x")]).toEqual([
      0, 0, 0, 11, 105, 84, 88, 116, 84, 105, 116, 108, 101, 0, 0, 0, 0, 0, 120, 225, 51, 119, 7,
    ]);
  });

  it("stores the text as UTF-8", () => {
    expect(itxtChunk("Comment", "µ").length).toBe(26);
  });

  it("accepts a keyword of 79 characters", () => {
    expect(itxtChunk("x".repeat(79), "").length).toBe(96);
  });

  it.each(["", " a", "a ", "x".repeat(80), "é", "a\tb"])("rejects the keyword %j", (keyword) => {
    expect(() => itxtChunk(keyword, "x")).toThrow(`Invalid PNG keyword: ${keyword}`);
  });
});

describe("withTextChunks", () => {
  it("inserts one chunk per entry right after IHDR", () => {
    const out = withTextChunks(PNG, { Title: "x", Author: "y" });
    expect(out.length).toBe(92);
    expect([...out.subarray(0, 33)]).toEqual([...PNG.subarray(0, 33)]);
    expect(out.subarray(33, 56)).toEqual(itxtChunk("Title", "x"));
    expect(out.subarray(56, 80)).toEqual(itxtChunk("Author", "y"));
    expect([...out.subarray(80)]).toEqual([...PNG.subarray(33)]);
  });

  it("returns a copy of the PNG for no entries", () => {
    const out = withTextChunks(PNG, {});
    expect(out).toEqual(PNG);
    expect(out.length).toBe(45);
  });

  it("throws when the bytes are not a PNG with an IHDR chunk", () => {
    expect(() => withTextChunks(new Uint8Array(45), {})).toThrow("Not a PNG with an IHDR chunk.");
    expect(() => withTextChunks(PNG.subarray(0, 32), {})).toThrow("Not a PNG with an IHDR chunk.");
  });
});
