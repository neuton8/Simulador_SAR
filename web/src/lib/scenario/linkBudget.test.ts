import { describe, expect, it } from "vitest";
import { DEFAULT_ANTENNA_PARAMS, toAntennaBody } from "./antennaParams";
import { DEFAULT_LINK_BUDGET, toHardwareBody, toLinkBudgetBody } from "./linkBudget";
import { DEFAULT_SCENE_PARAMS, toPlatformBody } from "./sceneParams";
import { DEFAULT_SIGNAL_PARAMS, toChirpBody } from "./signalParams";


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

describe("toHardwareBody", () => {
  it("sends the five hardware fields in SI", () => {
    const hardware = toHardwareBody(DEFAULT_LINK_BUDGET);
    expect(Object.keys(hardware)).toHaveLength(5);
    expect(hardware.transmit_power).toBe(1000);
    expect(hardware.system_loss).toBe(3);
    expect(hardware.atmospheric_attenuation).toBeCloseTo(1.3e-5, 12);
    expect(hardware.noise_figure).toBe(3);
    expect(hardware.antenna_temperature).toBe(290);
  });
});

describe("toLinkBudgetBody", () => {
  it("nests the four groups beside the reference RCS", () => {
    const body = toLinkBudgetBody(
      DEFAULT_SCENE_PARAMS,
      DEFAULT_ANTENNA_PARAMS,
      DEFAULT_SIGNAL_PARAMS,
      DEFAULT_LINK_BUDGET,
    );
    expect(Object.keys(body).sort()).toEqual(["antenna", "chirp", "hardware", "platform", "rcs"]);
    expect(body.platform).toEqual(toPlatformBody(DEFAULT_SCENE_PARAMS));
    expect(body.antenna).toEqual(toAntennaBody(DEFAULT_ANTENNA_PARAMS));
    expect(body.chirp).toEqual(toChirpBody(DEFAULT_SIGNAL_PARAMS));
    expect(body.hardware).toEqual(toHardwareBody(DEFAULT_LINK_BUDGET));
    expect(body.rcs).toBeCloseTo(10, 9);
  });

  it("S8.1 (R-API-04): sends a circular trajectory in SI (docs/theory/curved-trajectories.md eq. (2))", () => {
    const body = toLinkBudgetBody(
      DEFAULT_SCENE_PARAMS,
      DEFAULT_ANTENNA_PARAMS,
      DEFAULT_SIGNAL_PARAMS,
      DEFAULT_LINK_BUDGET,
      CIRCLE,
    );
    expectCircleBody(body.trajectory);
  });

  it("S8.2 (R-API-29): sends a null trajectory on the straight track", () => {
    const body = toLinkBudgetBody(
      DEFAULT_SCENE_PARAMS,
      DEFAULT_ANTENNA_PARAMS,
      DEFAULT_SIGNAL_PARAMS,
      DEFAULT_LINK_BUDGET,
      STRAIGHT,
    );
    expect(body.trajectory).toBeNull();
  });
});
