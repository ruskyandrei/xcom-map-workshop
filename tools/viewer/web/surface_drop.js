// Align to Floor or Ceiling: first contact between vertically moving and stationary triangles.
// Points are {x,y,z} in view space (y up). All distances are in game units. The boxes only
// reject pairs. A raised corner, a narrow ledge or a crossing of two edges can make first contact.
const EPS = 1e-7;
const minus = (a, b) => ({ x: a.x - b.x, y: a.y - b.y, z: a.z - b.z });
const cross = (a, b) => ({ x: a.y * b.z - a.z * b.y, y: a.z * b.x - a.x * b.z, z: a.x * b.y - a.y * b.x });
const dot = (a, b) => a.x * b.x + a.y * b.y + a.z * b.z;

function face(a, b, c) {
  const edges = [minus(b, a), minus(c, b), minus(a, c)], normal = cross(edges[0], edges[1]);
  if (!dot(normal, normal)) return null;   // no drawn area
  const bound = f => ({ x: f(a.x, b.x, c.x), y: f(a.y, b.y, c.y), z: f(a.z, b.z, c.z) });
  return { a, b, c, edges, normal, min: bound(Math.min), max: bound(Math.max) };
}

// Continuous separating-axis test. On each axis, the moving interval shifts by -distance * axis.y.
// Intersect the ranges of distances that overlap on ALL axes, starting at the current position.
// No stepping or winding assumption. Axes in each face also separate coplanar triangles (including
// two vertical faces that slide along the same plane).
function firstContact(moving, fixed, limit) {
  let enter = 0, leave = limit;
  function overlaps(axis) {
    const a = dot(axis, moving.a), b = dot(axis, moving.b), c = dot(axis, moving.c);
    const d = dot(axis, fixed.a), e = dot(axis, fixed.b), f = dot(axis, fixed.c);
    const low = Math.min(a, b, c) - Math.max(d, e, f), high = Math.max(a, b, c) - Math.min(d, e, f);
    const scale = Math.sqrt(dot(axis, axis));
    // A vertical panel rotated far from the origin can acquire a tiny vertical
    // projection from subtracting its world coordinates. Dividing by that noise
    // can miss the panel completely. Test those axes as stationary instead.
    if (Math.abs(axis.y) <= scale * 1e-12) return low <= EPS * scale && high >= -EPS * scale;
    const start = low / axis.y, end = high / axis.y;
    enter = Math.max(enter, Math.min(start, end));
    leave = Math.min(leave, Math.max(start, end));
    return enter <= leave + EPS;
  }
  if (!overlaps(moving.normal) || !overlaps(fixed.normal)) return limit;
  for (const edge of moving.edges) {
    for (const other of fixed.edges) if (!overlaps(cross(edge, other))) return limit;
  }
  for (const t of [moving, fixed]) {
    for (const edge of t.edges) if (!overlaps(cross(edge, t.normal))) return limit;
  }
  return Math.min(limit, enter);
}

// Split the selection once. Visit its leading half first on a vertical split.
function tree(faces) {
  const min = { x: Infinity, y: Infinity, z: Infinity }, max = { x: -Infinity, y: -Infinity, z: -Infinity };
  let axis = 'x';
  for (const k of ['x', 'y', 'z']) {
    for (const t of faces) {
      if (t.min[k] < min[k]) min[k] = t.min[k];
      if (t.max[k] > max[k]) max[k] = t.max[k];
    }
    if (max[k] - min[k] > max[axis] - min[axis]) axis = k;
  }
  if (faces.length <= 8) return { min, max, faces };
  faces.sort((a, b) => (a.min[axis] + a.max[axis]) - (b.min[axis] + b.max[axis]));
  const mid = faces.length >> 1;
  return { min, max, left: tree(faces.slice(0, mid)), right: tree(faces.slice(mid)) };
}

// Can the upper box meet the lower one within the closest distance found so far?
function inReach(m, s, limit) {
  return s.max.x >= m.min.x - EPS && s.min.x <= m.max.x + EPS
      && s.max.z >= m.min.z - EPS && s.min.z <= m.max.z + EPS
      && s.min.y <= m.max.y + EPS && m.min.y - s.max.y < limit + EPS;
}

/** Build once from the moving [a,b,c] triangles. Feed in stationary triangles as needed.
 *  Null for an empty selection. Distance stays Infinity for a clear path. */
export function dropSweep(triangles, up = false) {
  const faces = [];
  for (const [a, b, c] of triangles) {
    const t = face(a, b, c);
    if (t) faces.push(t);
  }
  if (!faces.length) return null;
  const root = tree(faces);
  let distance = Infinity;
  // A fixture standing on a flat floor can move up, and leave a flat ceiling on the
  // way down. Ignore only faces wholly behind the entire selection. A flat sheet
  // has no distinct trailing side, so contact still stops it in either direction.
  const hasHeight = root.max.y - root.min.y > EPS;
  function ahead(box) {
    return !hasHeight || (up ? box.max.y > root.min.y + EPS : box.min.y < root.max.y - EPS);
  }
  // Raising the selection is equivalent to lowering the other face by the same distance.
  const reaches = (m, s) => up ? inReach(s, m, distance) : inReach(m, s, distance);
  function visit(node, fixed) {
    if (distance === 0 || !reaches(node, fixed)) return;
    if (node.faces) {
      for (const t of node.faces) {
        if (!reaches(t, fixed)) continue;
        distance = up ? firstContact(fixed, t, distance) : firstContact(t, fixed, distance);
        if (distance <= EPS) { distance = 0; break; }
      }
    } else {
      visit(up ? node.right : node.left, fixed);
      visit(up ? node.left : node.right, fixed);
    }
  }
  return {
    inReach: box => ahead(box) && reaches(root, box),
    consider(a, b, c) {
      const t = face(a, b, c);
      if (t && ahead(t)) visit(root, t);
    },
    get distance() { return distance; },
  };
}
