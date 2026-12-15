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

export function shotWords(r) {
  const lean = r.shooterLean && r.shooterLean !== 'none' ? r.shooterLean + ' lean' : '';
  const covered = ['low','high'].includes(r.effectiveCover);
  const active = covered ? r.selectedFace : null;
  const why = {
    flanked: 'The firing position bypasses every covered side.',
    open: 'The target has no usable cover.',
    blocked: 'No available origin has sight.',
    'outside-viewer-map': 'Outside the ordinary visibility map.',
    'outside-sight-range': 'Outside sight range. Squadsight is excluded.',
    'incompatible-origins': 'The flanking position has no confirmed sight.',
    'diagonal-peek-unverified': 'Diagonal step-outs are unverified.',
  };
  const cover = covered ? (r.effectiveCover === 'high' ? 'High' : 'Low') + ' cover · ' + directions[active]
    : r.effectiveCover === 'none' ? 'None · ' + r.coverReason : r.effectiveCover === 'no-shot' ? 'No shot' : 'Unknown';
  const los = r.los === 'clear' ? r.standingVisible ? 'Clear' : 'Via ' + lean
    : ({ 'outside-range': 'Outside sight range', blocked: 'Blocked', 'not-applicable': 'No shot' })[r.los] ?? 'Unknown';
  const flank = r.flank === 'yes' ? 'Yes' + (lean && r.standingVisible ? ' via ' + lean : '')
    : ({no:'No', unknown:'Unknown'})[r.flank] ?? (r.los === 'clear' ? 'Not applicable' : 'No valid shot');
  return { cover, active, lean, los, flank, why: covered ? 'The ' + directions[active].toLowerCase() +
    ' side faces the shooter most directly.' : why[r.coverReason] ?? r.coverReason.replaceAll('-', ' ') };
}
