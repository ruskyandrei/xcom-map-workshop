// Grid addresses are queries. They never change the editor's Snap or the document.
export const directions = { N: 'North', S: 'South', E: 'East', W: 'West' };
export const statuses = { stop: 'Can stop here', occupied: 'Occupied', 'no-floor': 'No floor',
  blocked: 'Cannot stop', 'pass-through': 'Can pass through', 'outside-grid': 'Outside grid' };
export const sameTile = (a, b) => !!a && !!b && a.every((v, i) => v === b[i]);
export const address = (t, offset = [0, 0]) => t.map((v, i) => v - (offset[i] ?? 0)).join(', ');

export function probe(grid, x, z, level) {
  const t = [Math.floor((x - grid.corner[0]) / 96), Math.floor((z - grid.corner[1]) / 96), level];
  return t.every((v, i) => v >= 0 && v < grid.dims[i]) ? t : null;
}

export function viewGrid(grid, placement) {
  const shift = placement?.translation ?? [0, 0, 0];
  return { ...grid, shift, offset: placement?.tile ?? [0, 0], corner: grid.corner.map((v, i) => v - shift[i]) };
}

export function localRow(row, grid) {
  return { ...row, location: row.location?.map((v, i) => v - grid.shift[i]) };
}

export function pickLevel(grid, height) {
  const occupied = grid.levels.flatMap((n, i) => n ? [i] : []);
  return occupied.sort((a, b) => Math.abs(grid.corner[2] + 64*a - height) - Math.abs(grid.corner[2] + 64*b - height))[0] ?? 0;
}
