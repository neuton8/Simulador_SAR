import { describe, expect, it } from "vitest";
import {
  DEFAULT_TRAJECTORY,
  parseTrajectory,
  toTrajectoryBody,
  trajectoryIssues,
  type TrajectoryUi,
} from "./trajectory";

const circular: TrajectoryUi = {
  kind: "circular",
  radiusM: 300,
  startAngleDeg: 90,
  arcSpanDeg: 360,
  pitchM: 20,
};

describe("toTrajectoryBody", () => {
  it("S3.1 converts a circular trajectory to SI without a pitch (R-API-29, R-SCN-58; docs/theory/curved-trajectories.md eq. (1))", () => {
    const body = toTrajectoryBody(circular);
    expect(body).not.toBeNull();
    expect(body?.kind).toBe("circular");
    expect(body?.radius).toBeCloseTo(300, 12);
    expect(body?.start_angle).toBeCloseTo(Math.PI / 2, 12);
    expect(body?.arc_span).toBeCloseTo(2 * Math.PI, 12);
    expect(body).not.toHaveProperty("pitch");
  });

  it("S3.2 adds the pitch on a helix (R-API-29; docs/theory/curved-trajectories.md eq. (3))", () => {
    const body = toTrajectoryBody({ ...circular, kind: "helical" });
    expect(body?.kind).toBe("helical");
    expect(body?.radius).toBeCloseTo(300, 12);
    expect(body?.start_angle).toBeCloseTo(Math.PI / 2, 12);
    expect(body?.arc_span).toBeCloseTo(2 * Math.PI, 12);
    expect(body?.pitch).toBeCloseTo(20, 12);
  });

  it("S3.3 gives null on a straight track (R-API-29)", () => {
    expect(toTrajectoryBody({ ...circular, kind: "straight" })).toBeNull();
  });
});

describe("trajectoryIssues", () => {
  it("S3.4 names the radius bound (R-SCN-59; R-RAW-60)", () => {
    const issues = trajectoryIssues({ ...DEFAULT_TRAJECTORY, kind: "circular", radiusM: 5 });
    expect(issues.radiusM).toBe("Radius must be 10 m to 1000 km.");
  });

  it("S3.4 names the arc span bound at 0 and above 3600 degrees (R-SCN-59; R-RAW-60)", () => {
    const message = "Arc span must be above 0° and at most 3600°.";
    expect(trajectoryIssues({ ...DEFAULT_TRAJECTORY, kind: "circular", arcSpanDeg: 0 }).arcSpanDeg).toBe(message);
    expect(trajectoryIssues({ ...DEFAULT_TRAJECTORY, kind: "circular", arcSpanDeg: 3700 }).arcSpanDeg).toBe(message);
  });

  it("S3.4 names the start angle bound (R-SCN-59; R-RAW-60)", () => {
    expect(trajectoryIssues({ ...DEFAULT_TRAJECTORY, kind: "circular", startAngleDeg: 400 }).startAngleDeg).toBe(
      "Start angle must be −360° to 360°.",
    );
    expect(trajectoryIssues({ ...DEFAULT_TRAJECTORY, kind: "circular", startAngleDeg: 300 }).startAngleDeg).toBeUndefined();
  });

  it("S3.4 names the pitch bound on a helix only (R-SCN-59; R-RAW-60)", () => {
    expect(trajectoryIssues({ ...DEFAULT_TRAJECTORY, kind: "helical", pitchM: 0 }).pitchM).toBe(
      "Pitch must be above 0 m and at most 10 km.",
    );
    expect(trajectoryIssues({ ...DEFAULT_TRAJECTORY, kind: "circular", pitchM: 0 }).pitchM).toBeUndefined();
  });

  it("S3.4 reports nothing on a straight track (R-SCN-59)", () => {
    expect(trajectoryIssues({ ...DEFAULT_TRAJECTORY, kind: "straight", radiusM: 5 })).toEqual({});
  });
});

describe("parseTrajectory", () => {
  it("S7.1 defaults a missing trajectory (R-API-32)", () => {
    expect(parseTrajectory(undefined)).toEqual(DEFAULT_TRAJECTORY);
  });

  it("S7.1 keeps the default kind for an unknown kind (R-API-32)", () => {
    expect(parseTrajectory({ kind: "loop" }).kind).toBe(DEFAULT_TRAJECTORY.kind);
  });

  it("S7.1 keeps the valid fields and defaults the rest (R-API-32)", () => {
    expect(parseTrajectory({ kind: "helical", radiusM: 250 })).toEqual({
      ...DEFAULT_TRAJECTORY,
      kind: "helical",
      radiusM: 250,
    });
  });
});
