import { describe, expect, it } from "vitest";
import type { TargetUi } from "@/lib/scenario/targets";
import { buildCurvedModel, targetPoint, type SceneTrackOut } from "./curvedModel";

function target(alongTrackM: number, crossTrackM: number, heightM: number): TargetUi {
  return { alongTrackM, crossTrackM, heightM, amplitude: 1, rcsDbsm: 10 } as never;
}

const track: SceneTrackOut = {
  kind: "circular",
  radius: 300,
  start_angle: 0,
  arc_span: 2 * Math.PI,
  pitch: null,
  climb_rate: 0,
  scene_centre: [0, 300, 0],
  positions: [
    [300, 300, 200],
    [0, 600, 200],
    [-300, 300, 200],
  ],
  arc_duration: 125.664,
  num_pulses: 50266,
  mid_altitude: 200,
  centre_range: 360.555,
  depression_angle: 0.588003,
  placement_radius: 44.9,
  doppler_bandwidth: 239.2,
  prf_below_doppler_bandwidth: false,
};

describe("buildCurvedModel", () => {
  it("S4.1 keeps the track at true scale with its ground projection and the centre (R-SCN-64; docs/theory/curved-trajectories.md eq. (2))", () => {
    const model = buildCurvedModel(track, [target(0, 0, 0)]);
    expect(model.track).toEqual(track.positions);
    expect(model.groundTrack).toEqual(track.positions.map(([x, y]) => [x, y, 0]));
    expect(model.centre).toEqual([0, 300, 0]);
  });

  it("S4.1 marks the start, the mid-arc position and the disc radius (R-SCN-64, R-SCN-39)", () => {
    const model = buildCurvedModel(track, []);
    const n = track.positions.length;
    expect(model.start).toEqual(track.positions[0]);
    expect(model.mid).toEqual(track.positions[Math.floor((n - 1) / 2)]);
    expect(model.discRadius).toBe(44.9);
  });
});

describe("targetPoint", () => {
  it("S4.2 places a target at (dx, r_c + dy, z) (R-SCN-64)", () => {
    const p = targetPoint(target(10, -5, 3), 300);
    expect(p[0]).toBeCloseTo(10, 9);
    expect(p[1]).toBeCloseTo(295, 9);
    expect(p[2]).toBeCloseTo(3, 9);
  });

  it("S4.3 keeps a high target above a far scene centre (R-SCN-64)", () => {
    const p = targetPoint(target(0, 0, 500), 28284);
    expect(p[0]).toBeCloseTo(0, 9);
    expect(p[1]).toBeCloseTo(28284, 9);
    expect(p[2]).toBeCloseTo(500, 9);
  });
});
