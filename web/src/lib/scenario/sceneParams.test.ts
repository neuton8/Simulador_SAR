import { describe, expect, it } from "vitest";
import { DEFAULT_ANTENNA_PARAMS, toAntennaBody } from "./antennaParams";
import {
  DEFAULT_SCENE_PARAMS,
  toAntennaPatternBody,
  toPlatformBody,
  toSceneGeometryBody,
} from "./sceneParams";
import { DEFAULT_SIGNAL_PARAMS, toChirpBody } from "./signalParams";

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

describe("toSceneGeometryBody", () => {
  it("nests platform, antenna and chirp beside the broadening factor", () => {
    const body = toSceneGeometryBody(DEFAULT_SCENE_PARAMS, DEFAULT_ANTENNA_PARAMS, DEFAULT_SIGNAL_PARAMS, 1.18);
    expect(Object.keys(body).sort()).toEqual(["antenna", "broadening_factor", "chirp", "platform"]);
    expect(body.platform).toEqual(toPlatformBody(DEFAULT_SCENE_PARAMS));
    expect(body.antenna).toEqual(toAntennaBody(DEFAULT_ANTENNA_PARAMS));
    expect(body.chirp).toEqual(toChirpBody(DEFAULT_SIGNAL_PARAMS));
    expect(body.broadening_factor).toBe(1.18);
  });
});

describe("toAntennaPatternBody", () => {
  it("nests platform and antenna", () => {
    const body = toAntennaPatternBody(DEFAULT_SCENE_PARAMS, DEFAULT_ANTENNA_PARAMS);
    expect(Object.keys(body).sort()).toEqual(["antenna", "platform"]);
    expect(body.platform).toEqual(toPlatformBody(DEFAULT_SCENE_PARAMS));
    expect(body.antenna).toEqual(toAntennaBody(DEFAULT_ANTENNA_PARAMS));
  });
});
