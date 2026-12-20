// The grid registered earlier. Preserve the separate capture listeners, their order and each tool's release rules.
import { LEVEL } from './constants.js';
import { anyGizmoBusy } from './view_gizmo.js';
import {
  allRoots, assetOpen, assigning, breaking, coverDrag, diagonalOn, effectsOn, lightDrag, lightsOn, lookPicking, normalZones,
  tacticalOn, patchesOn, pickBox, pickDrag, pickedSpawn, pickedZone, placing, roots, selected, setGhostDirty, setPointer,
  setTipDirty, sizeDrag, spawnPlacing, spawnsOn, textureDrag, volumeDrag, volumesOn, wallDrag, wallDrawing,
  zonePlacing, zonesOn
} from './editor_state.js';

export function createPointerWiring({
  tactical, paint, assignOwner, breakAt, controls, coverHandleNear, diagonalClick, effectAt, effectsShown, endCoverDrag, endLightDrag,
  endPickDrag, endSizeDrag, endSunDrag, endTextureDrag, endVolumeDrag, endWallDrag, endWallDraw, exaltModelAt,
  flashHint, floorTileSelect, frame, frameEffect, gizmo, handlesNear, hoverCoverHandle, hoverDiagonal, hoverHandle,
  hoverSizeHandle, hoverSun, hoverTextureHandle, hoverVolumeHandle, hoverWallHandle, isLanding, lookPickAt,
  moveCoverDrag, moveLightDrag, movePickDrag, moveSizeDrag, moveSunDrag, moveTextureDrag, moveVolumeDrag,
  moveWallDrag, moveWallDraw, patchClick, pick, pickBoxEdge, pickEffectAt, pickLight, pickMoveNear, pickOwn,
  pickSpawnBox, pickSpawnMarker, pickSurface, pickZone, placeAt, placeSpawn, placeZone, renderer, select,
  setPickedSpawn, sizeHandleNear, spawnClick, spawnVolumeHandle, spawnsShown, startCoverDrag, startLightDrag,
  startPickDrag, startSizeDrag, startSunDrag, startTextureDrag, startVolumeDrag, startWallDrag, sunDrag,
  textureHandleNear, volumeClick, volumeHandleNear, wallGhost, wallHandleNear, wallHint, zoneHit
}) {
  let pointerStart;
  // The Buildings view's drags (a box's face handle, the New box tool) take the press first.
  // A cover piece's handles likewise (cover-block-handles-plan.md). A made piece's texture handles, while its Texture
  // mapping fold is open, before them all (they show alone).
  const startHandleDrag = e => {
    if (tacticalOn || assetOpen) return;
    if (!paint?.start(e) && !startTextureDrag(e) && !startVolumeDrag(e) && !startCoverDrag(e) && !startWallDrag(e) && !startSizeDrag(e) && !startPickDrag(e)) return;
    pointerStart = null; e.stopImmediatePropagation(); e.preventDefault();
  };
  renderer.domElement.addEventListener('pointerdown', startHandleDrag, { capture: true });
  const moveHandleDrag = e => {
    if (assetOpen) return;      // (the asset view's own handles: asset_view.js)
    if (tacticalOn) { if (!e.buttons) tactical.hover(e); return; }
    if (paint?.move(e)) { e.stopImmediatePropagation(); return; }
    if (textureDrag) { if (e.pointerId === textureDrag.pointerId) moveTextureDrag(e); e.stopImmediatePropagation(); return; }
    if (volumeDrag) { if (e.pointerId === volumeDrag.pointerId) moveVolumeDrag(e); e.stopImmediatePropagation(); return; }
    if (coverDrag) { if (e.pointerId === coverDrag.pointerId) moveCoverDrag(e); e.stopImmediatePropagation(); return; }
    if (wallDrag) { if (e.pointerId === wallDrag.pointerId) moveWallDrag(e); e.stopImmediatePropagation(); return; }
    if (sizeDrag) { if (e.pointerId === sizeDrag.pointerId) moveSizeDrag(e); e.stopImmediatePropagation(); return; }
    if (wallDrawing?.start) { if (e.pointerId === wallDrawing.pointerId) moveWallDraw(e); e.stopImmediatePropagation(); return; }
    if (pickDrag) { if (e.pointerId === pickDrag.pointerId) movePickDrag(e); e.stopImmediatePropagation(); return; }
    if (diagonalOn && !gizmo.controls.dragging && e.buttons === 0) hoverDiagonal(e);
    if ((volumesOn || pickBox || spawnVolumeHandle()) && !gizmo.controls.dragging && e.buttons === 0)
      hoverVolumeHandle(volumeHandleNear(e.clientX, e.clientY) ?? (pickBox && pickMoveNear(e.clientX, e.clientY) ? 'move' : null));
    else if (!gizmo.controls.dragging && e.buttons === 0) {
      hoverCoverHandle(coverHandleNear(e.clientX, e.clientY)); hoverWallHandle(wallHandleNear(e.clientX, e.clientY));
      hoverSizeHandle(sizeHandleNear(e.clientX, e.clientY));
      hoverTextureHandle(textureHandleNear(e.clientX, e.clientY));
    }
  };
  renderer.domElement.addEventListener('pointermove', moveHandleDrag, { capture: true });
  const finishHandleDrag = e => {
    if (paint?.release(e)) { e.stopImmediatePropagation(); return; }
    if (textureDrag && e.pointerId === textureDrag.pointerId) { e.stopImmediatePropagation(); endTextureDrag(true); return; }
    if (pickDrag && e.pointerId === pickDrag.pointerId) { e.stopImmediatePropagation(); endPickDrag(true); return; }
    if (coverDrag && e.pointerId === coverDrag.pointerId) { e.stopImmediatePropagation(); endCoverDrag(true); return; }
    if (wallDrag && e.pointerId === wallDrag.pointerId) { e.stopImmediatePropagation(); endWallDrag(true); return; }
    if (sizeDrag && e.pointerId === sizeDrag.pointerId) { e.stopImmediatePropagation(); endSizeDrag(true); return; }
    if (wallDrawing?.start && e.pointerId === wallDrawing.pointerId) { e.stopImmediatePropagation(); endWallDraw(e.shiftKey); return; }
    if (!volumeDrag || e.pointerId !== volumeDrag.pointerId) return;
    e.stopImmediatePropagation(); endVolumeDrag(true);
  };
  renderer.domElement.addEventListener('pointerup', finishHandleDrag, { capture: true });
  const cancelHandleDrag = () => {
    paint?.cancel();
    endTextureDrag(false); endVolumeDrag(false); endCoverDrag(false); endWallDrag(false); endSizeDrag(false); endPickDrag(false);
    if (wallDrawing?.start) { wallDrawing.start = null; wallDrawing.pointerId = null; wallGhost.visible = false; wallHint(); }
  };
  renderer.domElement.addEventListener('pointercancel', cancelHandleDrag);
  // The sun or moon's marker (sun_wiring.js, in the Lights view and while Map settings is open) takes a press on it first:
  // dragged along its arc it sets the time of day, one undo step.
  const pressSun = e => {
    if (assetOpen || !startSunDrag(e)) return;
    pointerStart = null; e.stopImmediatePropagation(); e.preventDefault();
  };
  renderer.domElement.addEventListener('pointerdown', pressSun, { capture: true });
  const dragSun = e => {
    const drag = sunDrag();
    if (drag) { if (e.pointerId === drag.pointerId) moveSunDrag(e); e.stopImmediatePropagation(); return; }
    if (!assetOpen) hoverSun(e);
  };
  renderer.domElement.addEventListener('pointermove', dragSun, { capture: true });
  const releaseSun = e => {
    if (sunDrag()?.pointerId === e.pointerId) { e.stopImmediatePropagation(); endSunDrag(true); }
  };
  renderer.domElement.addEventListener('pointerup', releaseSun, { capture: true });
  const cancelSun = () => endSunDrag(false);
  renderer.domElement.addEventListener('pointercancel', cancelSun);
  // A light's drag handle under the press takes it, ahead of the gizmo, the camera and picking (capture listeners run
  // before the controls' own on the canvas).
  const pressLight = e => {
    if (tacticalOn || assetOpen) return;
    if (!startLightDrag(e)) return;
    pointerStart = null; e.stopImmediatePropagation(); e.preventDefault();
  };
  renderer.domElement.addEventListener('pointerdown', pressLight, { capture: true });
  const dragLight = e => {
    if (tacticalOn || assetOpen) return;
    if (lightDrag) { if (e.pointerId === lightDrag.pointerId) moveLightDrag(e); return; }
    if (!gizmo.controls.dragging && e.buttons === 0) hoverHandle(handlesNear(e.clientX, e.clientY)[0]?.h.key ?? null);
  };
  renderer.domElement.addEventListener('pointermove', dragLight, { capture: true });
  const releaseLight = e => {
    if (!lightDrag || e.pointerId !== lightDrag.pointerId) return;
    e.stopImmediatePropagation(); endLightDrag(true);
  };
  renderer.domElement.addEventListener('pointerup', releaseLight, { capture: true });
  const cancelLight = () => endLightDrag(false);
  renderer.domElement.addEventListener('pointercancel', cancelLight);
  // A press on a gizmo handle (any gizmo's: view_gizmo.js) never also picks the piece behind it; nor does any press
  // while the asset view is open (the map is out of sight: asset_view.js)
  const startPick = e => {
    pointerStart = anyGizmoBusy() || assetOpen ? null : [e.clientX, e.clientY];
  };
  renderer.domElement.addEventListener('pointerdown', startPick);
  const finishPick = e => {
    if (!pointerStart || Math.hypot(e.clientX-pointerStart[0], e.clientY-pointerStart[1]) > 4) return;
    if (tacticalOn) { if (e.button === 0) tactical.click(e); return; }
    // While placing (a paste, or from the piece list), a click places the piece instead of picking one.
    if (placing) { if (e.button === 0) placeAt([e.clientX, e.clientY], e.shiftKey); return; }
    // the Buildings view: only its boxes are picked
    if (volumesOn) { if (e.button === 0) volumeClick(e); return; }
    if (assigning) { const target = pick(e.clientX, e.clientY); if (target) assignOwner(target); else flashHint('Click the glowing piece'); return; }
    if (zonePlacing) { if (e.button === 0) placeZone(e.clientX, e.clientY); return; }
    if (spawnPlacing) { if (e.button === 0) placeSpawn(e.clientX, e.clientY); return; }
    if (breaking) { if (e.button === 0) breakAt(e.clientX, e.clientY); return; }
    if (lookPicking) { if (e.button === 0) lookPickAt(e.clientX, e.clientY, e.shiftKey); return; }
    // the Landing zones view: only zones are picked; a click beside them lets the picked one go
    if (zonesOn) { if (e.button === 0) { const z = zoneHit(e.clientX, e.clientY); pickZone(z ? z.id : null); } return; }
    // the Effects view: only its markers are picked; a click beside them lets the picked one go
    if (effectsOn) { if (e.button === 0) pickEffectAt(e.clientX, e.clientY, e.ctrlKey || e.shiftKey || e.metaKey); return; }
    // the Spawns view: only its markers (and, to describe them, landing zones) are picked, never a piece
    if (spawnsOn) { if (e.button === 0) spawnClick(e); return; }
    // the Diagonal cover view: only its marks are picked (a picked mark's corner dot switches its corner), and a mark
    // asked for from the Add panel is put down
    if (diagonalOn) { if (e.button === 0) diagonalClick(e); return; }
    // the Patches view: only the picked level's parts are picked (a piece, or a rework area)
    if (patchesOn) { if (e.button === 0) patchClick(e); return; }
    // a made piece's Texture mapping fold open: a click on it picks the surface it falls on
    if (e.button === 0 && pickSurface(e)) return;
    // with the Normal button's Effects switch, a marker is picked ahead of the light or piece behind it
    const fx = effectsShown() && !lightsOn ? effectAt(e.clientX, e.clientY) : null;
    if (fx) { select(fx.userData.source.id, e.ctrlKey || e.shiftKey || e.metaKey); return; }
    // a light's marker is picked ahead of the piece behind it
    const light = pickLight(e.clientX, e.clientY);
    if (light) { select(light.userData.source.id, e.ctrlKey || e.shiftKey || e.metaKey); return; }
    // the Lights view: only lights are picked
    if (lightsOn) return;
    // with the Normal button's Spawn points switch, a marker ahead of the piece behind it, or a no-spawn volume's box by
    // its edge (as a floor box's); a click elsewhere lets the picked one go
    // (and an EXALT part's model, switch or not, picked as a piece is: spawns_wiring.js exaltModelAt)
    const spawnHit = (spawnsShown() ? pickSpawnMarker(e.clientX, e.clientY) ?? pickSpawnBox(e.clientX, e.clientY) : null)
      ?? exaltModelAt(e.clientX, e.clientY);
    if (spawnHit) { setPickedSpawn(spawnHit); return; }
    if (pickedSpawn) setPickedSpawn(null);
    // with the Normal button's Landing zones switch, a zone's number (drawn over everything) picks it, and one of its
    // soldier points ahead of the piece behind it or lying on it lower than half a storey, a puddle or a kerb (zoneHit:
    // the faint evac zone picks nothing here, so the floor under it stays the floor's); a click elsewhere lets the
    // picked one go
    const zone = zoneHit(e.clientX, e.clientY), hit = pick(e.clientX, e.clientY);
    if (zone && (zone.badge || !hit || zone.distance <= hit.distance + LEVEL / 2)) { pickZone(zone.id); return; }
    if (pickedZone) pickZone(null);
    // the Normal button's Floor boxes: a box's edge picks its building
    const edge = pickBoxEdge(e.clientX, e.clientY);
    if (edge?.id) { select(edge.id, e.ctrlKey || e.shiftKey || e.metaKey); return; }
    if (edge?.own) { pickOwn(edge.own, e.ctrlKey || e.shiftKey || e.metaKey); return; }
    // a landing piece (the frame, the Skyranger) is a piece here; its zone is picked by its number
    if (hit && isLanding(roots.get(hit.object.userData.objectId)?.userData.source ?? {}))
      flashHint(normalZones ? "A piece of the landing: a click on its zone's number picks the zone, to move it"
        : "A piece of the landing: its zone is moved in the Landing zones view (Shift+Z), or here with the Normal view's Landing zones switch");
    if (floorTileSelect(e, hit)) return;
    // Ctrl or Shift adds a piece to the selection (or takes it out again).
    if (hit) select(hit.object.userData.objectId, e.ctrlKey || e.shiftKey || e.metaKey);
  };
  renderer.domElement.addEventListener('pointerup', finishPick);
  const trackPointer = e => { setPointer([e.clientX, e.clientY]); setGhostDirty(true); setTipDirty(true); };
  renderer.domElement.addEventListener('pointermove', trackPointer);
  const leavePointer = () => { setPointer(null); setGhostDirty(true); setTipDirty(true); };
  renderer.domElement.addEventListener('pointerleave', leavePointer);
  const cameraChanged = () => { setGhostDirty(true); setTipDirty(true); };
  controls.addEventListener('change', cameraChanged);
  const framePicked = () => (assetOpen ? null : effectsOn ? frameEffect() : selected && !gizmo.busy() && frame(allRoots.get(selected)));
  renderer.domElement.addEventListener('dblclick', framePicked);

  // A grid press stops immediate propagation before startPick runs.
  return { clearPointerStart: () => { pointerStart = null; } };
}
