import type { Tone } from "@/components/params/DerivedValues";
import type { SceneGeometryOut, SceneTrackOut } from "@/lib/api/client";
import type { SceneUiParams } from "@/lib/scenario/sceneParams";

export type ElementId =
  | "sensorPath"
  | "radarTrack"
  | "p1"
  | "p2"
  | "nadir"
  | "slantRange"
  | "closestRange"
  | "squint"
  | "lookAngle"
  | "zeroDoppler"
  | "groundRange"
  | "alongTrack"
  | "beam"
  | "footprint"
  | "near"
  | "far"
  | "swath"
  | "samples"
  | "resolution"
  | "aperture"
  | "target"
  | "start"
  | "centreRange"
  | "depression"
  | "altitude"
  | "trackRadius"
  | "placementRadius";

export type ElementGroup = "Geometry" | "Beam and footprint" | "Sampling and resolution" | "Synthetic aperture";

export interface SceneElement {
  id: ElementId;
  group: ElementGroup;
  color: string;
  /** Short symbol drawn next to the element in 3D; without it the element is in the legend only. */
  tag?: string;
  label: string;
  /** True (not exaggerated) value. */
  value: string;
  status?: { text: string; tone: Tone };
  primitives: string[];
  /** Drawn elements that light up when this one is highlighted. */
  draws: ElementId[];
}

export const SKY = "#38bdf8";
export const VIOLET = "#a78bfa";
export const GREEN = "#34d399";
export const AMBER = "#fbbf24";
export const ROSE = "#f472b6";
export const SLATE = "#94a3b8";
export const WHITE = "#ffffff";

export const GROUPS: ElementGroup[] = ["Geometry", "Beam and footprint", "Sampling and resolution", "Synthetic aperture"];

const km = (meters: number, digits = 2) => `${(meters / 1e3).toFixed(digits)} km`;
const m = (meters: number, digits = 1) => `${meters.toFixed(digits)} m`;
const deg = (radians: number, digits = 2) => `${((radians * 180) / Math.PI).toFixed(digits)}°`;
/** A length of a curved scene, which can be well under a kilometre. */
const dist = (meters: number) => (Math.abs(meters) >= 1e3 ? km(meters) : m(meters));

/** Legend rows and 3D tags of the scene; every value is the true one from the API. */
export function sceneElements(g: SceneGeometryOut, scene: SceneUiParams): SceneElement[] {
  const fits = g.swath_samples <= g.max_samples;
  const rows: Omit<SceneElement, "draws">[] = [
    { id: "sensorPath", group: "Geometry", color: SKY, label: "Sensor path", value: `Vr = ${scene.velocityMps} m/s`, primitives: ["platform_position"] },
    { id: "radarTrack", group: "Geometry", color: SLATE, label: "Radar track (nadir line)", value: "z = 0", primitives: ["nadir_point"] },
    { id: "p1", group: "Geometry", color: VIOLET, tag: "P1", label: "P1 · beam-centre crossing", value: `ηc = ${g.beam_center_time.toFixed(3)} s`, primitives: ["beam_center_crossing_time", "platform_position"] },
    { id: "p2", group: "Geometry", color: GREEN, tag: "P2", label: "P2 · closest approach", value: "η = 0", primitives: ["platform_position", "closest_approach_range"] },
    { id: "nadir", group: "Geometry", color: SLATE, tag: "H", label: "Altitude H", value: km(g.p2[2], 2), primitives: ["nadir_point"] },
    { id: "slantRange", group: "Geometry", color: VIOLET, tag: "R(ηc)", label: "Slant range R(ηc)", value: km(g.beam_center_range), primitives: ["beam_center_range", "range_equation"] },
    { id: "closestRange", group: "Geometry", color: GREEN, tag: "R₀", label: "Closest-approach range R₀", value: km(g.closest_range), primitives: ["closest_approach_range"] },
    { id: "squint", group: "Geometry", color: VIOLET, label: "Squint θr,c", value: `${scene.squintDeg.toFixed(2)}°`, primitives: ["beam_center_range", "beam_center_crossing_time"] },
    { id: "lookAngle", group: "Geometry", color: GREEN, tag: "θl", label: "Look angle θl", value: `${scene.lookAngleDeg.toFixed(2)}°`, primitives: ["closest_approach_range", "ground_range"] },
    { id: "zeroDoppler", group: "Geometry", color: GREEN, label: "Plane of zero Doppler", value: "f = 0 at η = 0", primitives: ["doppler_centroid"] },
    { id: "groundRange", group: "Geometry", color: GREEN, tag: "G", label: "Ground range G", value: km(g.ground_range), primitives: ["ground_range"] },
    { id: "alongTrack", group: "Geometry", color: VIOLET, tag: "X", label: "Along-track offset X", value: m(Math.abs(g.p1[0])), primitives: ["beam_center_crossing_time"] },
    { id: "target", group: "Geometry", color: ROSE, label: "Reference target", value: "beam centre", primitives: ["ground_range"] },
    { id: "beam", group: "Beam and footprint", color: AMBER, label: "Beamwidths θaz / θel", value: `${deg(g.azimuth_beamwidth)} / ${deg(g.elevation_beamwidth)}`, primitives: ["beamwidth", "beam_edge_angles"] },
    { id: "footprint", group: "Beam and footprint", color: AMBER, label: "Footprint (azimuth × ground)", value: `${m(g.real_aperture_resolution, 0)} × ${km(g.ground_swath)}`, primitives: ["footprint_boundary", "real_aperture_resolution"] },
    { id: "near", group: "Beam and footprint", color: AMBER, tag: "Near", label: "Near edge (G · R)", value: `${km(g.near_ground_range)} · ${km(g.near_beam_center_range)}`, primitives: ["beam_edge_angles", "ground_range", "beam_center_range"] },
    { id: "far", group: "Beam and footprint", color: AMBER, tag: "Far", label: "Far edge (G · R)", value: `${km(g.far_ground_range)} · ${km(g.far_beam_center_range)}`, primitives: ["beam_edge_angles", "ground_range", "beam_center_range"] },
    { id: "swath", group: "Beam and footprint", color: AMBER, label: "Swath (ground · slant)", value: `${km(g.ground_swath)} · ${km(g.slant_swath)}`, primitives: ["swath_width"] },
    {
      id: "samples",
      group: "Sampling and resolution",
      color: AMBER,
      label: "Range samples (needed / in window)",
      value: `${g.swath_samples} / ${g.max_samples}`,
      status: fits ? { text: "fits", tone: "good" } : { text: "exceeds", tone: "bad" },
      primitives: ["receive_window", "samples_in_window", "swath_samples", "echo_duration"],
    },
    {
      id: "resolution",
      group: "Sampling and resolution",
      color: ROSE,
      label: "Resolution ρr · ρg (far–near) · ρa",
      value: `${m(g.slant_resolution, 2)} · ${g.ground_resolution_far.toFixed(2)}–${m(g.ground_resolution_near, 2)} · ${m(g.azimuth_resolution, 2)}`,
      primitives: ["slant_range_resolution", "ground_range_resolution", "azimuth_resolution"],
    },
    { id: "aperture", group: "Synthetic aperture", color: WHITE, tag: "Ls", label: "Synthetic aperture Ls · Ta", value: `${m(g.synthetic_aperture)} · ${g.exposure_time.toFixed(3)} s`, primitives: ["synthetic_aperture_length", "exposure_time"] },
  ];
  const draws: Partial<Record<ElementId, ElementId[]>> = {
    samples: ["footprint", "swath", "near", "far"],
    resolution: ["footprint"],
    squint: ["squint", "slantRange", "p1"],
    lookAngle: ["lookAngle", "closestRange", "p2"],
    alongTrack: ["alongTrack", "p1", "p2"],
  };
  return rows.map((row) => ({ ...row, draws: draws[row.id] ?? [row.id] }));
}

/** Legend rows and 3D tags of a curved scene; every value is the true one from the API (R-SCN-66). */
export function curvedSceneElements(t: SceneTrackOut): SceneElement[] {
  const rows: Omit<SceneElement, "draws">[] = [
    { id: "start", group: "Geometry", color: SKY, tag: "Start", label: "Start of the track", value: `φ₀ = ${deg(t.start_angle)} · arc ${deg(t.arc_span, 0)}`, primitives: ["platform_track"] },
    { id: "centreRange", group: "Geometry", color: AMBER, tag: "Rc", label: "Centre range Rc (mid-arc)", value: dist(t.centre_range), primitives: ["centre_range"] },
    { id: "depression", group: "Geometry", color: GREEN, tag: "ψ", label: "Depression angle ψ (mid-arc)", value: deg(t.depression_angle), primitives: ["depression_angle"] },
    { id: "altitude", group: "Geometry", color: VIOLET, tag: "H", label: "Altitude H (mid-arc)", value: dist(t.mid_altitude), primitives: ["platform_track"] },
    { id: "trackRadius", group: "Geometry", color: SLATE, tag: "rc", label: "Track radius rc", value: dist(t.radius), primitives: ["platform_track"] },
    { id: "placementRadius", group: "Geometry", color: ROSE, tag: "ρfp", label: "Placement radius ρfp", value: dist(t.placement_radius), primitives: ["placement_radius"] },
  ];
  const draws: Partial<Record<ElementId, ElementId[]>> = { depression: ["depression", "centreRange"] };
  return rows.map((row) => ({ ...row, draws: draws[row.id] ?? [row.id] }));
}

/** Whether a drawn element is lit for the current highlight (everything is lit without one). */
export function isLit(id: ElementId, highlight: ElementId | null, elements: SceneElement[]): boolean {
  if (highlight === null) return true;
  const draws = elements.find((element) => element.id === highlight)?.draws ?? [highlight];
  return draws.includes(id);
}
