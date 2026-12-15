// Movement is the only area shown in the editor. Combine the visible stops into one mesh per band.
const colors = { 1: 0x57c9ff, 2: 0xffcf54 };

export function reachBatches(tiles, visibleQuad) {
  const batches = new Map();
  for (const { tile, band } of tiles) {
    const q = visibleQuad(tile), color = colors[band];
    if (!q || !color) continue;
    if (!batches.has(color)) batches.set(color, []);
    const points = batches.get(color), centre = q[0].clone().lerp(q[2], .5);
    // A wider gap also distinguishes dash tiles when the two colours are hard to see.
    for (const p of q) p.lerp(centre, band === 1 ? .03 : .11);
    for (const i of [0,1,2,0,2,3]) points.push(q[i].x, q[i].y, q[i].z);
  }
  return batches;
}
