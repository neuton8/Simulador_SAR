import { describe, expect, it } from "vitest";
import {
  DEFAULT_SIGNAL_PARAMS,
  toChirpBody,
  toPhaseErrorBody,
  toPointTargetBody,
  toSignalDesignBody,
} from "./signalParams";

describe("toChirpBody", () => {
  it("sends the chirp group in SI", () => {
    const chirp = toChirpBody(DEFAULT_SIGNAL_PARAMS);
    expect(Object.keys(chirp).sort()).toEqual(["chirp_rate", "pulse_duration", "sampling_rate"]);
    expect(chirp.pulse_duration).toBeCloseTo(1e-5, 15);
    expect(chirp.chirp_rate).toBeCloseTo(1e13, 0);
    expect(chirp.sampling_rate).toBeCloseTo(1.2e8, 0);
  });
});

describe("toSignalDesignBody", () => {
  it("nests the chirp and adds the window settings", () => {
    const body = toSignalDesignBody(DEFAULT_SIGNAL_PARAMS);
    expect(Object.keys(body).sort()).toEqual(["chirp", "kaiser_beta", "taylor_nbar", "taylor_sidelobe_level", "window"]);
    expect(body.chirp).toEqual(toChirpBody(DEFAULT_SIGNAL_PARAMS));
    expect(body.window).toBe("kaiser");
    expect(body.kaiser_beta).toBe(2.5);
    expect(body.taylor_nbar).toBe(4);
    expect(body.taylor_sidelobe_level).toBe(30);
  });
});

describe("toPointTargetBody", () => {
  it("adds the analysis settings to the signal body", () => {
    const body = toPointTargetBody(DEFAULT_SIGNAL_PARAMS);
    expect(body.chirp).toEqual(toChirpBody(DEFAULT_SIGNAL_PARAMS));
    expect(body.filter_design).toBe("replica");
    expect(body.target_delay).toBe(0);
    expect(body.chip_size).toBe(32);
    expect(body.upsample_factor).toBe(16);
    expect(body.main_lobe_factor).toBe(2.8);
  });
});

describe("toPhaseErrorBody", () => {
  it("adds the chirp-rate error in Hz/s", () => {
    const body = toPhaseErrorBody(DEFAULT_SIGNAL_PARAMS);
    expect(body.chirp_rate_error).toBeCloseTo(2e10, 0);
    expect(body.chirp).toEqual(toChirpBody(DEFAULT_SIGNAL_PARAMS));
  });
});
