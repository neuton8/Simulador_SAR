/** A target offset from the scene centre, meters (along-track dx, cross-track dy). */
export interface Offset {
  dx: number;
  dy: number;
}

/** Projects an offset radially onto the placement disc of the given radius; inside points are unchanged (R-TGT-35). */
export function clampToDisc(offset: Offset, radius: number): Offset {
  const length = Math.hypot(offset.dx, offset.dy);
  if (length <= radius) return offset;
  const scale = radius / length;
  return { dx: offset.dx * scale, dy: offset.dy * scale };
}

/** True when sqrt(dx^2 + dy^2) exceeds the placement radius (R-TGT-37). */
export function outsideDisc(offset: Offset, radius: number): boolean {
  return Math.hypot(offset.dx, offset.dy) > radius;
}

/** Splits the ground circle (angles in radians) into the flown arc and the rest; rest is null for a full turn or more (R-TGT-34). */
export function trackGroundArc(
  startAngle: number,
  arcSpan: number,
): { flown: [number, number]; rest: [number, number] | null } {
  return {
    flown: [startAngle, startAngle + Math.min(arcSpan, 2 * Math.PI)],
    rest: arcSpan >= 2 * Math.PI ? null : [startAngle + arcSpan, startAngle + 2 * Math.PI],
  };
}

/** The amber message when z is within 10 m of the lowest platform altitude (the API checks |z|), else null (R-TGT-40). */
export function heightIssue(heightM: number, lowestAltitudeM: number): string | null {
  if (Math.abs(heightM) < lowestAltitudeM - 10) return null;
  return `z must stay more than 10 m below the platform (lowest altitude ${String(Math.round(lowestAltitudeM))} m).`;
}
