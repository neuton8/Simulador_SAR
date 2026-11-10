import { describe, expect, it } from "vitest";
import { DEFAULT_ANTENNA_PARAMS, toAntennaBody, toAntennaDesignBody } from "./antennaParams";

describe("toAntennaBody", () => {
  it("sends the ideal aperture without an array", () => {
    const body = toAntennaBody(DEFAULT_ANTENNA_PARAMS);
    expect(body.carrier_frequency).toBeCloseTo(9.4e9, 0);
    expect(body).toEqual({
      carrier_frequency: body.carrier_frequency,
      antenna_length: 1,
      antenna_height: 0.24,
      beam_pattern: "sinc2",
      array: null,
    });
  });

  it("sends the phased array with L = N d", () => {
    const body = toAntennaBody({ ...DEFAULT_ANTENNA_PARAMS, mode: "array" });
    expect(body.beam_pattern).toBe("array");
    expect(body.antenna_length).toBeCloseTo(1, 12);
    expect(body.antenna_height).toBeCloseTo(0.24, 12);
    expect(body.array?.azimuth.num_elements).toBe(64);
    expect(body.array?.azimuth.spacing).toBeCloseTo(0.015625, 12);
    expect(body.array?.azimuth.weights).toBeNull();
    expect(body.array?.elevation.num_elements).toBe(15);
  });
});

describe("toAntennaDesignBody", () => {
  it("wraps the antenna group", () => {
    expect(toAntennaDesignBody(DEFAULT_ANTENNA_PARAMS)).toEqual({ antenna: toAntennaBody(DEFAULT_ANTENNA_PARAMS) });
  });
});
