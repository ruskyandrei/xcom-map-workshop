// The game's battle camera (web/game_camera.js; stage L3b): its pitch and yaw from the game's direction, its eight
// turns, the vertical field that keeps its 70 degrees across, the zoom that fits a radius (sheets.py's fit_zoom) and the
// pose in the page's axes. Its numbers are held to tests/twin_constants.json `gameCamera` (twin_constants_test.mjs).
// Run: node tools/viewer/tests/game_camera_test.mjs
import assert from 'node:assert/strict';
import { GAME_CAMERA, GAME_PITCH, GAME_YAW, fitZoom, gameCameraPose, gameDirection, verticalFov } from '../web/game_camera.js';

const near = (a, b, e = 1e-9) => assert.ok(Math.abs(a - b) < e, `${a} vs ${b}`);
near(GAME_PITCH, 38.25, 0.01);         // (research/made-shells-camera.md: 38.25 degrees down)
near(GAME_YAW, 138.6, 0.05);
const d0 = gameDirection(0), n = Math.hypot(...GAME_CAMERA.direction);
d0.forEach((v, i) => near(v, GAME_CAMERA.direction[i] / n, 1e-12));
const d8 = gameDirection(8);
d8.forEach((v, i) => near(v, d0[i], 1e-12));
near(Math.atan2(gameDirection(2)[1], gameDirection(2)[0]) * 180 / Math.PI, GAME_YAW + 90 - 360 * (GAME_YAW + 90 > 180), 1e-9);
// 70 degrees across: at 16:9, about 43 degrees high
near(verticalFov(16 / 9), 2 * Math.atan(Math.tan(35 * Math.PI / 180) * 9 / 16) * 180 / Math.PI, 1e-12);
near(verticalFov(1), 70, 1e-12);
assert.equal(verticalFov(NaN), verticalFov(16 / 9));
// the zoom that fits a radius, within the game's bounds
near(fitZoom(Math.tan(35 * Math.PI / 180) * 9 / 16 * 1256), 1, 1e-12);
assert.equal(fitZoom(1), 0.25);
assert.equal(fitZoom(1e9), 4);
// the pose: 1256 from the point looked at, along the game's way, in the page's axes (x, z up, y)
const pose = gameCameraPose([100, 200, 0], { turn: 0, zoom: 1, aspect: 2 });
const eyeGame = [pose.eye[0], pose.eye[2], pose.eye[1]];
near(Math.hypot(eyeGame[0] - 100, eyeGame[1] - 200, eyeGame[2]), 1256, 1e-9);
assert.ok(eyeGame[2] > 0, 'the camera is above the floor');
assert.deepEqual(pose.target, [100, 0, 200]);
near(pose.fov, verticalFov(2), 1e-12);
assert.equal(gameCameraPose([0, 0, 0], { zoom: 9 }).zoom, 4);
console.log('game_camera_test: ok');
