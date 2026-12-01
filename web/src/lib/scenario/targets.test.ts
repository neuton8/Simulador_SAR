import { describe, expect, it } from "vitest";
import { parseTargets } from "./targets";

describe("parseTargets height", () => {
  it("S6.1 (R-TGT-39, R-API-32): a stored target without heightM gets 0", () => {
    const [target] = parseTargets([{ alongTrackM: 0, crossTrackM: 0, amplitude: 1, rcsDbsm: 10 }]);
    expect(target.heightM).toBe(0);
  });

  it("S6.2 (R-TGT-39): heightM is kept in whole metres", () => {
    const [target] = parseTargets([{ alongTrackM: 0, crossTrackM: 0, amplitude: 1, rcsDbsm: 10, heightM: 12.6 }]);
    expect(target.heightM).toBe(13);
  });

  it("R-TGT-39: a non-finite heightM gives 0", () => {
    const [target] = parseTargets([{ alongTrackM: 0, crossTrackM: 0, amplitude: 1, rcsDbsm: 10, heightM: Infinity }]);
    expect(target.heightM).toBe(0);
  });
});
