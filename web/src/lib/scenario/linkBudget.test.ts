import { describe, expect, it } from "vitest";
import { DEFAULT_ANTENNA_PARAMS, toAntennaBody } from "./antennaParams";
import { DEFAULT_LINK_BUDGET, toHardwareBody, toLinkBudgetBody } from "./linkBudget";
import { DEFAULT_SCENE_PARAMS, toPlatformBody } from "./sceneParams";
import { DEFAULT_SIGNAL_PARAMS, toChirpBody } from "./signalParams";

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
});
