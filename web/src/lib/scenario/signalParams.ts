import type {
  Chirp,
  FilterDesign,
  PhaseErrorParams,
  PointTargetParams,
  SignalDesignParams,
  WindowName,
} from "@/lib/api/client";
import { toSI } from "@/lib/units";

/** Signal workspace parameters in engineering units (µs, MHz, MHz/µs, ns). */
export interface SignalUiParams {
  pulseDurationUs: number;
  chirpRateMHzPerUs: number;
  samplingRateMHz: number;
  window: WindowName;
  kaiserBeta: number;
  taylorNbar: number;
  taylorSidelobeLevel: number;
  filterDesign: FilterDesign;
  targetDelayNs: number;
  chipSize: number;
  upsampleFactor: number;
  mainLobeFactor: number;
  /** Matched-filter chirp-rate error dK/K in percent. */
  chirpRateErrorPercent: number;
}

/** Initial form state: the airborne X-band example of the handout's Table 2 (B = 100 MHz). */
export const DEFAULT_SIGNAL_PARAMS: SignalUiParams = {
  pulseDurationUs: 10,
  chirpRateMHzPerUs: 10,
  samplingRateMHz: 120,
  window: "kaiser",
  kaiserBeta: 2.5,
  taylorNbar: 4,
  taylorSidelobeLevel: 30,
  filterDesign: "replica",
  targetDelayNs: 0,
  chipSize: 32,
  upsampleFactor: 16,
  mainLobeFactor: 2.8,
  // QPE = 0.5π for this chirp.
  chirpRateErrorPercent: 0.2,
};

/** Options of the Signal form's select fields; stored or imported values outside them fall back to the default. */
export const WINDOW_NAMES: readonly WindowName[] = ["rectangular", "kaiser", "hamming", "hann", "taylor"];
export const FILTER_DESIGNS: readonly FilterDesign[] = ["replica", "analytic"];
export const CHIP_SIZES: readonly number[] = [16, 32, 64, 128];
export const UPSAMPLE_FACTORS: readonly number[] = [8, 16, 32];

/** The chirp group: pulse duration, chirp rate and sampling rate (SI). */
export function toChirpBody(ui: SignalUiParams): Chirp {
  return {
    pulse_duration: toSI("pulse_duration", ui.pulseDurationUs),
    chirp_rate: toSI("chirp_rate", ui.chirpRateMHzPerUs),
    sampling_rate: toSI("sampling_rate", ui.samplingRateMHz),
  };
}

export function toSignalDesignBody(ui: SignalUiParams): SignalDesignParams {
  return {
    chirp: toChirpBody(ui),
    window: ui.window,
    kaiser_beta: ui.kaiserBeta,
    taylor_nbar: ui.taylorNbar,
    taylor_sidelobe_level: ui.taylorSidelobeLevel,
  };
}

export function toPointTargetBody(ui: SignalUiParams): PointTargetParams {
  return {
    ...toSignalDesignBody(ui),
    filter_design: ui.filterDesign,
    target_delay: toSI("target_delay", ui.targetDelayNs),
    chip_size: ui.chipSize,
    upsample_factor: ui.upsampleFactor,
    main_lobe_factor: ui.mainLobeFactor,
  };
}

export function toPhaseErrorBody(ui: SignalUiParams): PhaseErrorParams {
  return {
    ...toPointTargetBody(ui),
    chirp_rate_error: (ui.chirpRateErrorPercent / 100) * toSI("chirp_rate", ui.chirpRateMHzPerUs),
  };
}
