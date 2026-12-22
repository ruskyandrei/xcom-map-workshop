// Small inspector diagrams use the same values as their fields. No editor or game values are changed here.
export function coneSector(degrees) {
  const radians = degrees * Math.PI / 180, x = 6 + 43 * Math.cos(radians), dy = 43 * Math.sin(radians);
  return `M6 48 L${x} ${48 - dy} A43 43 0 0 1 ${x} ${48 + dy} Z`;
}

export function brushProfile(brush) {
  const fixed = brush.shape === 'round' || brush.shape === 'square';
  const width = brush.size, depth = fixed ? width : brush.depth;
  const scale = 30 / Math.max(width, depth);
  return {
    width: Math.max(1, width * scale), height: Math.max(1, depth * scale),
    round: brush.shape === 'round' || brush.shape === 'ellipse', angle: fixed ? 0 : brush.turn,
    hardness: brush.hardness
  };
}

export function showBrush(sample, brush) {
  const profile = brushProfile(brush), shape = sample.firstElementChild;
  shape.style.width = profile.width + 'px';
  shape.style.height = profile.height + 'px';
  shape.style.borderRadius = profile.round ? '50%' : '0';
  shape.style.transform = `rotate(${profile.angle}deg)`;
  shape.style.setProperty('--hardness', profile.hardness + '%');
  sample.title = `Brush shape · ${profile.hardness}% full strength radius`;
}

// A distance cross-section: at the first marker the sound begins to fade. The line illustrates the endpoints.
export function soundProfile(near, far) {
  if (![near, far].every(Number.isFinite) || near < 0 || far <= 0 || near > far) return null;
  const x = 4 + 264 * near / far;
  return { x, path: `M4 4 H${x} L268 42 H4 Z` };
}
