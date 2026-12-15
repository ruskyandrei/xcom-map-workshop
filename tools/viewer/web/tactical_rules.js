// Grid addresses are queries. They never change the editor's Snap or the document.
export const statuses = { stop: 'Can stop here', occupied: 'Occupied', 'no-floor': 'No floor',
  blocked: 'Cannot stop', 'pass-through': 'Can pass through', 'outside-grid': 'Outside grid' };
export const sameTile = (a, b) => !!a && !!b && a.every((v, i) => v === b[i]);
export const address = (t, offset = [0, 0]) => t.map((v, i) => v - (offset[i] ?? 0)).join(', ');

export function viewGrid(grid, placement) {
  const shift = placement?.translation ?? [0, 0, 0];
  return { ...grid, shift, offset: placement?.tile ?? [0, 0], corner: grid.corner.map((v, i) => v - shift[i]) };
}

export function localRow(row, grid) {
  return { ...row, location: row.location?.map((v, i) => v - grid.shift[i]) };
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
  const shot = covered ? (r.effectiveCover === 'high' ? 'High' : 'Low') + ' cover'
    : r.flank === 'yes' ? 'Flanking' : r.effectiveCover === 'none' ? 'Open'
    : r.effectiveCover === 'no-shot' ? 'No shot' : 'Unknown';
  const los = r.los === 'clear' ? r.standingVisible ? 'Clear' : 'Via ' + lean
    : r.coverReason === 'occupied-level' ? 'Solid tile'
    : ({ 'outside-range': 'Out of range', blocked: 'Blocked', 'not-applicable': 'Unavailable' })[r.los] ?? 'Unknown';
  return { shot, active, los, why: r.possiblePointBlank ? 'At this distance LWR may show Point Blank.'
    : why[r.coverReason] ?? (r.coverReason === 'occupied-level' ? 'Choose a height outside solid geometry.' : '') };
}
