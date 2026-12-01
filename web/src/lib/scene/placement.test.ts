import { describe, expect, it } from "vitest";
import { clampToDisc, heightIssue, outsideDisc, trackGroundArc } from "./placement";

describe("clampToDisc", () => {
  it("S5.1 projects an outside point radially onto the disc (R-TGT-35)", () => {
    const out = clampToDisc({ dx: 30, dy: 40 }, 25);
    expect(out.dx).toBeCloseTo(15, 12);
    expect(out.dy).toBeCloseTo(20, 12);
  });

  it("S5.2 leaves an inside point unchanged (R-TGT-35)", () => {
    expect(clampToDisc({ dx: 3, dy: 4 }, 25)).toEqual({ dx: 3, dy: 4 });
  });

  it("S5.3 keeps the centre (R-TGT-35)", () => {
    expect(clampToDisc({ dx: 0, dy: 0 }, 25)).toEqual({ dx: 0, dy: 0 });
  });
});

describe("outsideDisc", () => {
  it("S5.4 flags a 50 m offset against 49.9 m and 50 m radii (R-TGT-37)", () => {
    expect(outsideDisc({ dx: 30, dy: 40 }, 49.9)).toBe(true);
    expect(outsideDisc({ dx: 30, dy: 40 }, 50)).toBe(false);
  });
});

describe("trackGroundArc", () => {
  it("S5.5 splits a half circle into flown and rest (R-TGT-34)", () => {
    const { flown, rest } = trackGroundArc(0, Math.PI);
    expect(flown[0]).toBeCloseTo(0, 12);
    expect(flown[1]).toBeCloseTo(Math.PI, 12);
    expect(rest).not.toBeNull();
    expect(rest?.[0]).toBeCloseTo(Math.PI, 12);
    expect(rest?.[1]).toBeCloseTo(2 * Math.PI, 12);
  });

  it("S5.5 has no rest after three turns (R-TGT-34)", () => {
    const { flown, rest } = trackGroundArc(0, 6 * Math.PI);
    expect(flown[0]).toBeCloseTo(0, 12);
    expect(flown[1]).toBeCloseTo(2 * Math.PI, 12);
    expect(rest).toBeNull();
  });
});

describe("heightIssue", () => {
  const message = "z must stay more than 10 m below the platform (lowest altitude 200 m).";

  it("S6.4 flags z = 190 m under a 200 m platform (R-TGT-40)", () => {
    expect(heightIssue(190, 200)).toBe(message);
  });

  it("S6.4 accepts z = 189 m (R-TGT-40)", () => {
    expect(heightIssue(189, 200)).toBeNull();
  });

  it("checks |z| like the API (R-TGT-40)", () => {
    expect(heightIssue(-190, 200)).toBe(heightIssue(190, 200));
  });
});
