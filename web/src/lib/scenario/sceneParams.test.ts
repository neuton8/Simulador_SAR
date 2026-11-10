import { describe, expect, it } from "vitest";
import { DEFAULT_SCENE_PARAMS, toPlatformBody } from "./sceneParams";

describe("toPlatformBody", () => {
  it("sends the platform group in SI", () => {
    const platform = toPlatformBody(DEFAULT_SCENE_PARAMS);
    expect(Object.keys(platform).sort()).toEqual(["altitude", "look_angle", "prf", "squint", "velocity"]);
    expect(platform.altitude).toBe(10000);
    expect(platform.look_angle).toBeCloseTo((70.5 * Math.PI) / 180, 12);
    expect(platform.squint).toBeCloseTo(Math.PI / 180, 12);
    expect(platform.velocity).toBe(250);
    expect(platform.prf).toBe(600);
  });
});
