// Stable per-part paint surfaces on scripted high ground. A triangle is only a picking
// aid. The document saves the chart name plus local XY, independent of tessellation.
import * as THREE from 'three';
import { queryPaint } from './paint_tops.js';
import { withStroke } from './ground_brush.js';

export function editChart(paint, chart, stroke) {
  const surfaces = [...(paint?.surfaces ?? [])], at = surfaces.findIndex(s => s.chart === chart.chart);
  const before = at < 0 ? null : { version: 1, surfaces: [surfaces[at]] };
  const next = stroke ? withStroke(before, stroke, chart.material) : null;
  if (before === next) return paint;
  if (next) {
    const s = { ...next.surfaces[0], chart: chart.chart };
    if (at < 0) surfaces.push(s);
    else surfaces[at] = s;
  } else surfaces.splice(at, 1);
  return surfaces.length ? { version: 1, surfaces } : null;
}

function triangles(chart) {
  const xyz = new Float32Array(chart.triangles.length * 9);
  for (const [i, tri] of chart.triangles.entries())
    for (let k = 0; k < 9; k += 3) {
      xyz[9 * i + k] = tri[k];
      xyz[9 * i + k + 1] = tri[k + 2];
      xyz[9 * i + k + 2] = tri[k + 1];
    }
  const geo = new THREE.BufferGeometry();
  geo.setAttribute('position', new THREE.BufferAttribute(xyz, 3));
  return geo;
}

export function shellCharts($, refresh) {
  let active, owner, key, list = [], message = '', token = 0, mesh = null;
  const input = $('paintChart'), row = $('paintChartRow');
  function choose(i) {
    active = list[i];
    mesh?.geometry.dispose();
    mesh?.material.dispose();
    mesh = null;
    if (active) {
      mesh = new THREE.Mesh(triangles(active), new THREE.MeshBasicMaterial({ side: THREE.DoubleSide }));
      input.value = active.chart;
    }
  }
  input.onchange = () => { choose(input.selectedIndex); refresh(); };
  function inspect(root, generated) {
    const next = JSON.stringify(generated.shell);
    if (root === owner && key === next) return message;
    owner = root;
    key = next;
    const job = ++token;
    list = [];
    row.hidden = true;
    choose(-1);
    message = 'Reading the painted tops…';
    queryPaint('shell-paint', { generated }).then(({ charts }) => {
      if (token !== job) return;
      list = charts;
      message = charts.length ? '' : 'This shape needs a ground skin with a paintable top.';
      input.replaceChildren(...list.map(c => new Option('Part ' + (c.part + 1) + ' · ' + c.kind, c.chart)));
      choose(0);
    }, e => { if (token === job) message = e.message; }).finally(() => { if (token === job) refresh(); });
    return message;
  }
  function top(root) {
    if (owner !== root || !active) return { x0: 0, x1: 1, y0: 0, y1: 1, z1: 0 };
    const [x0, y0, x1, y1] = active.bounds;
    return { x0, y0, x1, y1, z1: active.z[1], geometry: mesh.geometry };
  }
  function point(root, ray) {
    if (owner !== root || !mesh) return null;
    mesh.matrixWorld.copy(root.matrixWorld);
    const hit = ray.intersectObject(mesh, false)[0];
    if (!hit) return null;
    const visible = ray.intersectObjects(root.userData.parts, false)[0];
    if (visible && visible.distance < hit.distance - 0.1) return null;
    const p = root.worldToLocal(hit.point);
    return [p.x, p.z, p.y];
  }
  return { inspect, top, point, current: root => owner === root ? active : null, multiple: () => list.length > 1 };
}
