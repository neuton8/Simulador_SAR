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

const CIRCLE = { kind: "circular", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 } as never;
const STRAIGHT = { kind: "straight", radiusM: 300, startAngleDeg: 0, arcSpanDeg: 360, pitchM: 20 } as never;

/** The circle body of docs/theory/curved-trajectories.md eq. (2): radius 300 m, start 0, span 2 pi. */
function expectCircleBody(trajectory: unknown): void {
  const body = trajectory as { kind: string; radius: number; start_angle: number; arc_span: number };
  expect(body.kind).toBe("circular");
  expect(body.radius).toBeCloseTo(300, 12);
  expect(body.start_angle).toBeCloseTo(0, 12);
  expect(body.arc_span).toBeCloseTo(2 * Math.PI, 12);
  expect(body).not.toHaveProperty("pitch");
}

const bodyWith = (trajectory: never) =>
  toRawDataParams(
    DEFAULT_SCENE_PARAMS,
    DEFAULT_ANTENNA_PARAMS,
    DEFAULT_SIGNAL_PARAMS,
    DEFAULT_TARGETS,
    DEFAULT_FLIGHT,
    DEFAULT_LINK_BUDGET,
    trajectory,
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

  it("S6.3 (R-TGT-39, R-API-03): sends the target height in m", () => {
    const targets = [{ ...DEFAULT_TARGETS[0], heightM: 5 }] as never;
    const params = toRawDataParams(
      DEFAULT_SCENE_PARAMS,
      DEFAULT_ANTENNA_PARAMS,
      DEFAULT_SIGNAL_PARAMS,
      targets,
      DEFAULT_FLIGHT,
      DEFAULT_LINK_BUDGET,
    );
    expect(params.targets[0]).toMatchObject({ height: 5 });
  });

  it("S8.1 (R-API-03): sends a circular trajectory in SI (docs/theory/curved-trajectories.md eq. (2))", () => {
    expectCircleBody(bodyWith(CIRCLE).trajectory);
  });

  it("S8.2 (R-API-29): sends a null trajectory on the straight track", () => {
    expect(bodyWith(STRAIGHT).trajectory).toBeNull();
  });
});
