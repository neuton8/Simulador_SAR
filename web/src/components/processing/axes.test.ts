import { describe, expect, it } from "vitest";
import { axisScale, groundAxisLabel, groundHeader, type GroundGridOut } from "./axes";

const GROUND = { domain: "ground", start: -0.16, step: 0.0025, count: 128 } as const;

const CURVED: GroundGridOut = {
  origin: [0, 300, 0],
  angle: Math.PI / 2,
  span: (10 * Math.PI) / 180,
  focus_height: 1,
  depression: 0.588,
  mean_wavenumber: [0, 334.4],
  curved: true,
  window: ["rectangular", 2.5, 4, 30],
};

describe("axisScale on a ground axis (R-PRC-85)", () => {
  it("labels the range axis 'Ground range u (m)' in metres (S8.4)", () => {
    expect(axisScale(GROUND, "range", 15)).toEqual({ scale: 1, label: "Ground range u (m)" });
  });

  it("labels the azimuth axis 'Cross-range v (m)' in metres (S8.4)", () => {
    expect(axisScale(GROUND, "azimuth", 15)).toEqual({ scale: 1, label: "Cross-range v (m)" });
  });
});

describe("groundAxisLabel (R-PRC-85)", () => {
  it("names each axis of a ground image (S8.4)", () => {
    expect(groundAxisLabel("range")).toBe("Ground range u (m)");
    expect(groundAxisLabel("azimuth")).toBe("Cross-range v (m)");
  });
});

describe("groundHeader (R-PRC-85)", () => {
  it("shows the angle, the sub-aperture span and the focus height on a curved track (S8.4)", () => {
    expect(groundHeader(CURVED)).toBe("φ_c = 90.0°, Δφ_s = 10.0°, z_f = 1.00 m");
  });

  it("leaves out the span on a straight track (S8.4)", () => {
    const straight: GroundGridOut = { ...CURVED, angle: -Math.PI / 2, span: null, focus_height: 0, curved: false };
    expect(groundHeader(straight)).toBe("φ_c = −90.0°, z_f = 0.00 m");
  });
});
