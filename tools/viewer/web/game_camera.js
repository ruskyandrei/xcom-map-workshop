// The game's battle camera (the asset library plan, 9.1; stage L3b): the pose the asset view's Game camera button puts
// the view in, beside its free orbit. The numbers are the game's own script defaults, as tools/shapes/sheets.py reads
// them for an agent's pictures (research/made-shells-camera.md; both held to tests/twin_constants.json `gameCamera`):
// XGCameraView's m_vDirection (-0.59, 0.52, -0.62), so a pitch of 38.25 degrees down and a yaw of 138.6 degrees at the
// start; its m_fFOV of 70 degrees across; its m_fDistance of 1256 from the point looked at, at a zoom of 1 (the zoom,
// 0.25 to 4, multiplies it); and its turns, 45 degrees a press, eight of them. Pure: the page's axes are made here
// from the game's (x, y, z up) as (x, z, y).
export const GAME_CAMERA = Object.freeze({ direction: Object.freeze([-0.59, 0.52, -0.62]), fov: 70, distance: 1256,
                                           zoom: Object.freeze([0.25, 4]), turn: 45, turns: 8 });
const D = GAME_CAMERA.direction;
export const GAME_PITCH = Math.atan2(-D[2], Math.hypot(D[0], D[1])) * 180 / Math.PI;
export const GAME_YAW = Math.atan2(D[1], D[0]) * 180 / Math.PI;

/** The way the camera looks at `turn` (0 to 7, 45 degrees a press), the game's axes: a unit vector. */
export function gameDirection(turn = 0) {
  const a = (GAME_YAW + GAME_CAMERA.turn * turn) * Math.PI / 180, p = GAME_PITCH * Math.PI / 180;
  return [Math.cos(a) * Math.cos(p), Math.sin(a) * Math.cos(p), -Math.sin(p)];
}

/** The vertical field of view (degrees) that shows the game's 70 degrees across in a view of `aspect` (width over
 *  height): the game holds its field across. */
export function verticalFov(aspect) {
  const a = Number.isFinite(aspect) && aspect > 0 ? aspect : 16 / 9;
  return 2 * Math.atan(Math.tan(GAME_CAMERA.fov * Math.PI / 360) / a) * 180 / Math.PI;
}

/** The zoom (0.25 to 4) at which a sphere of `radius` round the point looked at fills the game's view at 16:9 up and
 *  down, as sheets.py's fit_zoom works it out. */
export function fitZoom(radius) {
  const t = Math.tan(GAME_CAMERA.fov * Math.PI / 360) * 9 / 16;
  return Math.min(Math.max(radius / t / GAME_CAMERA.distance, GAME_CAMERA.zoom[0]), GAME_CAMERA.zoom[1]);
}

/** The battle camera's pose looking at `target` (the game's axes) at `turn` and `zoom` in a view of `aspect`:
 *  { eye, target, fov } with eye and target in the page's axes and fov vertical, degrees. */
export function gameCameraPose(target, { turn = 0, zoom = 1, aspect = 16 / 9 } = {}) {
  const z = Math.min(Math.max(Number.isFinite(zoom) ? zoom : 1, GAME_CAMERA.zoom[0]), GAME_CAMERA.zoom[1]);
  const d = gameDirection(((turn % GAME_CAMERA.turns) + GAME_CAMERA.turns) % GAME_CAMERA.turns), r = GAME_CAMERA.distance * z;
  const eye = [target[0] - d[0] * r, target[1] - d[1] * r, target[2] - d[2] * r];
  return { eye: [eye[0], eye[2], eye[1]], target: [target[0], target[2], target[1]], fov: verticalFov(aspect), zoom: z };
}
