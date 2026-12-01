import type { SceneTrackOut } from "@/lib/api/client";
import type { TargetUi } from "@/lib/scenario/targets";

export type { SceneTrackOut };

export type Vec3 = [number, number, number];

/** True-scale points of the curved Scene 3D view, meters (R-SCN-64). */
export interface CurvedModel {
  track: Vec3[];
  groundTrack: Vec3[];
  centre: Vec3;
  start: Vec3;
  mid: Vec3;
  discRadius: number;
  targets: Vec3[];
}

/** A target at (dx, r_c + dy, z) given the scene centre's y (R-SCN-64). */
export function targetPoint(target: TargetUi, centreY: number): Vec3 {
  return [target.alongTrackM, centreY + target.crossTrackM, target.heightM];
}

/** Builds the 3D points from the track record: no stretch, ground track at z = 0, mid at index floor((n - 1) / 2) (R-SCN-64, R-SCN-39). */
export function buildCurvedModel(track: SceneTrackOut, targets: TargetUi[]): CurvedModel {
  const positions = track.positions as Vec3[];
  const centre = track.scene_centre as Vec3;
  return {
    track: positions,
    groundTrack: positions.map(([x, y]): Vec3 => [x, y, 0]),
    centre,
    start: positions[0],
    mid: positions[Math.floor((positions.length - 1) / 2)],
    discRadius: track.placement_radius,
    targets: targets.map((t) => targetPoint(t, centre[1])),
  };
}

// Requirements: R-SCN-01, R-SCN-39, R-SCN-64.
