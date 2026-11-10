import { describe, expect, it } from "vitest";
import { DEFAULT_ANTENNA_PARAMS, toAntennaBody } from "./antennaParams";
import { DEFAULT_FLIGHT } from "./flight";
import { DEFAULT_LINK_BUDGET, toHardwareBody } from "./linkBudget";
import { toRawDataParams } from "./rawDataParams";
import { DEFAULT_SCENE_PARAMS, toPlatformBody } from "./sceneParams";
import { DEFAULT_SIGNAL_PARAMS, toChirpBody } from "./signalParams";
import { DEFAULT_TARGETS } from "./targets";

const body = (flight = DEFAULT_FLIGHT) =>
  toRawDataParams(
    DEFAULT_SCENE_PARAMS,
    DEFAULT_ANTENNA_PARAMS,
    DEFAULT_SIGNAL_PARAMS,
    DEFAULT_TARGETS,
    flight,
    DEFAULT_LINK_BUDGET,
  );

describe("toRawDataParams", () => {
  it("nests the scenario into its groups", () => {
    const params = body();
    expect(Object.keys(params).sort()).toEqual(
      ["antenna", "chirp", "flight", "hardware", "platform", "radiometry", "targets"].sort(),
    );
    expect(params.platform).toEqual(toPlatformBody(DEFAULT_SCENE_PARAMS));
    expect(params.antenna).toEqual(toAntennaBody(DEFAULT_ANTENNA_PARAMS));
    expect(params.chirp).toEqual(toChirpBody(DEFAULT_SIGNAL_PARAMS));
    expect(params.hardware).toEqual(toHardwareBody(DEFAULT_LINK_BUDGET));
    expect(params.radiometry).toBe("radar_equation");
  });

  it("sends a null flight for Auto", () => {
    expect(body().flight).toBeNull();
  });

  it("sends the targets with their RCS in m^2", () => {
    const [target] = body().targets;
    expect(target).toMatchObject({ along_track: 0, cross_track: 0, amplitude: 1 });
    expect(target.rcs).toBeCloseTo(10, 9);
  });

  it("sends a manual flight in m", () => {
    const flight = body({ auto: false, startKm: -1, stopKm: 0.433 }).flight;
    expect(flight?.start).toBeCloseTo(-1000, 9);
    expect(flight?.stop).toBeCloseTo(433, 9);
  });
});
