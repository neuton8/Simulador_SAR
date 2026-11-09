const SIGNATURE = [137, 80, 78, 71, 13, 10, 26, 10];
const CRC_TABLE = (() => {
  const table = new Uint32Array(256);
  for (let n = 0; n < 256; n++) {
    let c = n;
    for (let k = 0; k < 8; k++) c = c & 1 ? 0xedb88320 ^ (c >>> 1) : c >>> 1;
    table[n] = c >>> 0;
  }
  return table;
})();

/** CRC-32 (ISO 3309, the PNG chunk checksum) of `bytes`. */
export function crc32(bytes: Uint8Array): number {
  let c = 0xffffffff;
  for (const b of bytes) c = CRC_TABLE[(c ^ b) & 0xff] ^ (c >>> 8);
  return (c ^ 0xffffffff) >>> 0;
}

/** One uncompressed iTXt chunk (UTF-8 text, empty language tag). Throws on a keyword that is not 1-79 printable ASCII characters without leading or trailing spaces. */
export function itxtChunk(keyword: string, text: string): Uint8Array<ArrayBuffer> {
  if (!/^[\x20-\x7e]{1,79}$/.test(keyword) || keyword.startsWith(" ") || keyword.endsWith(" ")) {
    throw new Error(`Invalid PNG keyword: ${keyword}`);
  }
  const encoder = new TextEncoder();
  const key = encoder.encode(keyword);
  const value = encoder.encode(text);
  const dataLength = key.length + 5 + value.length; // key, NUL, flag 0, method 0, "" + NUL, "" + NUL, text
  const chunk = new Uint8Array(12 + dataLength);
  const view = new DataView(chunk.buffer);
  view.setUint32(0, dataLength);
  chunk.set(encoder.encode("iTXt"), 4);
  chunk.set(key, 8);
  chunk.set(value, 8 + key.length + 5);
  view.setUint32(8 + dataLength, crc32(chunk.subarray(4, 8 + dataLength)));
  return chunk;
}

/** `png` with one iTXt chunk per entry inserted right after IHDR (in entry order). Throws when `png` is not a PNG starting with IHDR. */
export function withTextChunks(png: Uint8Array, entries: Record<string, string>): Uint8Array<ArrayBuffer> {
  if (png.length < 33 || SIGNATURE.some((b, i) => png[i] !== b) || String.fromCharCode(...png.subarray(12, 16)) !== "IHDR") {
    throw new Error("Not a PNG with an IHDR chunk.");
  }
  const chunks = Object.entries(entries).map(([keyword, text]) => itxtChunk(keyword, text));
  const out = new Uint8Array(png.length + chunks.reduce((n, c) => n + c.length, 0));
  out.set(png.subarray(0, 33), 0); // signature (8) + IHDR (4 + 4 + 13 + 4)
  let offset = 33;
  for (const c of chunks) {
    out.set(c, offset);
    offset += c.length;
  }
  out.set(png.subarray(33), offset);
  return out;
}
