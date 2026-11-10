import { describe, expect, it } from "vitest";
import { DEFAULT_SIGNAL_PARAMS, toChirpBody, toSignalDesignBody } from "./signalParams";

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
  it("adds the window settings to the chirp", () => {
    const body = toSignalDesignBody(DEFAULT_SIGNAL_PARAMS);
    expect({ pulse_duration: body.pulse_duration, chirp_rate: body.chirp_rate, sampling_rate: body.sampling_rate }).toEqual(
      toChirpBody(DEFAULT_SIGNAL_PARAMS),
    );
    expect(body.window).toBe("kaiser");
    expect(body.kaiser_beta).toBe(2.5);
    expect(body.taylor_nbar).toBe(4);
    expect(body.taylor_sidelobe_level).toBe(30);
  });
});
