import type {
  FilterDesign,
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
}

/** Initial form state: the RADARSAT medium-resolution example from the course. */
export const DEFAULT_SIGNAL_PARAMS: SignalUiParams = {
  pulseDurationUs: 42,
  chirpRateMHzPerUs: 0.41,
  samplingRateMHz: 18.5,
  window: "kaiser",
  kaiserBeta: 2.5,
  taylorNbar: 4,
  taylorSidelobeLevel: 30,
  filterDesign: "replica",
  targetDelayNs: 0,
  chipSize: 32,
  upsampleFactor: 16,
  mainLobeFactor: 2.8,
};

export function toSignalDesignBody(ui: SignalUiParams): SignalDesignParams {
  return {
    pulse_duration: toSI("pulse_duration", ui.pulseDurationUs),
    chirp_rate: toSI("chirp_rate", ui.chirpRateMHzPerUs),
    sampling_rate: toSI("sampling_rate", ui.samplingRateMHz),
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
