import type { DatasetOut } from "@/lib/api/client";

const C = 299_792_458;
const FS = 18.962468e6;
const PULSE_DURATION = 37.12e-6;
// The API's mid-swath range of the 2048-column scene: m0 = round(2 R_eff f_s / c), R_mid = c (m0 + 1024) / (2 f_s).
const FIRST_SAMPLE = Math.round((2 * (850931 - (C * PULSE_DURATION) / 4) * FS) / C);
const MID_RANGE = (C * (FIRST_SAMPLE + 1024)) / (2 * FS);

/** GET /datasets entry of the ERS-1 scene as the API computes it (data note values; altitude 785 km). */
export const ERS1: DatasetOut = {
  id: "ers1",
  valid: true,
  reason: null,
  title: "ERS-1 raw scene (course data set)",
  sensor: "ERS-1",
  source: "ESA ERS-1 raw data distributed as a course data set",
  license: "not redistributable; not part of this repository",
  shape: [2048, 2048],
  prf: 1679.902,
  sampling_rate: FS,
  near_range: 850931,
  near_range_ref: "window_start",
  doppler_centroid: 490.51826,
  scenario: {
    platform: {
      altitude: 785e3,
      look_angle: Math.acos(785e3 / MID_RANGE),
      squint: Math.asin((490.51826 * 0.056666) / (2 * 7120.7327)),
      velocity: 7120.7327,
      prf: 1679.902,
    },
    antenna: {
      carrier_frequency: C / 0.056666,
      antenna_length: 12,
      antenna_height: 1,
      beam_pattern: "sinc2",
    },
    chirp: { pulse_duration: PULSE_DURATION, chirp_rate: 15.5083e6 / PULSE_DURATION, sampling_rate: FS },
  },
};

/** An invalid file as GET /datasets lists it. */
export const BROKEN: DatasetOut = { id: "broken", valid: false, reason: "sha256: mismatch" };
