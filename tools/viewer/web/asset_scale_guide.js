// The model and material previews' shared scale guide. Page axes, Y up, facing slightly right.
import * as THREE from 'three';
import { labelTexture } from './rework_draw.js';

const HEIGHT = 115; // 1.8 m at 64 game units per metre, to the crown of the helmet

// One mesh with fixed shading so the silhouette and armour stay legible as the stage light turns.
function soldierGeometry() {
  const positions = [], colours = [], light = new THREE.Vector3(-0.4, 0.8, 0.45).normalize();
  const armour = 0xe0ebf0, suit = 0x839aa9, trim = 0x415566;
  function part(shape, colour, x, y, z, tilt = 0) {
    const g = shape.rotateZ(tilt).translate(x, y, z).toNonIndexed();
    g.computeVertexNormals();
    const tint = new THREE.Color(colour), n = new THREE.Vector3();
    for (let i = 0; i < g.attributes.position.count; i++) {
      const shade = 0.7 + 0.3 * n.fromBufferAttribute(g.attributes.normal, i).dot(light);
      colours.push(tint.r * shade, tint.g * shade, tint.b * shade);
    }
    positions.push(...g.attributes.position.array);
  }
  const taper = (top, bottom, h, depth = 1) => new THREE.CylinderGeometry(top, bottom, h, 10).scale(1, 1, depth);
  const round = (x, y, z) => new THREE.SphereGeometry(1, 12, 8).scale(x, y, z);
  const box = (x, y, z) => new THREE.BoxGeometry(x, y, z);
  // Belt, flak vest, pack, collar and helmet with a dark visor.
  part(taper(11, 12, 17, 0.72), suit, 0, 58, 0);
  part(taper(12, 12, 5, 0.75), trim, 0, 61, 0);
  part(box(6, 4, 2), armour, 0, 61, 9);
  part(taper(16, 11, 24, 0.68), armour, 0, 76, 0);
  part(taper(9, 16, 5, 0.68), armour, 0, 90, 0);
  part(box(19, 24, 8), suit, 0, 79, -10);
  part(taper(5, 7, 9), trim, 0, 95, 0);
  part(round(7, 9, 8), suit, 0, 103, 1);
  part(round(7.6, 4, 7.4), 0x263845, 0, 104, 3);
  part(new THREE.SphereGeometry(9, 12, 5, 0, Math.PI * 2, 0, Math.PI / 2), armour, 0, HEIGHT - 9, 0);
  part(taper(9, 9.5, 2, 1.12), armour, 0, 106, 0);
  for (const s of [-1, 1]) {
    part(taper(6, 4.6, 26), suit, s * 17, 75, 0, s * 0.18);
    part(round(6.5, 7, 8), armour, s * 16, 86, 0);
    part(taper(5, 3.8, 14), armour, s * 19, 57, 1, -s * 0.08);
    part(round(4, 5, 5), trim, s * 18, 48, 2);
    part(taper(7, 5.6, 26), suit, s * 8, 41, 0, s * 0.15);
    part(taper(5.5, 4.3, 23), suit, s * 11, 19, 0, s * 0.08);
    part(round(5.5, 6, 4), armour, s * 10, 29, 4);
    part(taper(5.5, 5, 11), trim, s * 12, 10, 0);
    part(box(10, 7, 16), trim, s * 12, 3.5, 3);
  }
  const geometry = new THREE.BufferGeometry();
  geometry.setAttribute('position', new THREE.Float32BufferAttribute(positions, 3));
  geometry.setAttribute('color', new THREE.Float32BufferAttribute(colours, 3));
  return geometry;
}

export function createScaleGuide() {
  const group = new THREE.Group();
  group.name = 'soldier scale guide';
  const soldier = new THREE.Mesh(soldierGeometry(), new THREE.MeshBasicMaterial({ vertexColors: true }));
  soldier.rotation.y = 0.32;
  const ring = new THREE.Mesh(new THREE.RingGeometry(25, 26, 48).rotateX(-Math.PI / 2),
                              new THREE.MeshBasicMaterial({ color: 0xdfe8ec, transparent: true, opacity: 0.7 }));
  const caption = 'Soldier · 1.8 m';
  const map = labelTexture(caption, { background: 'rgba(22, 31, 39, 0.9)', border: '#506675', ink: '#e0ebf0' });
  map.colorSpace = THREE.SRGBColorSpace;
  const label = new THREE.Sprite(new THREE.SpriteMaterial({ map, sizeAttenuation: false, depthWrite: false }));
  label.name = caption;
  label.position.y = HEIGHT;
  label.renderOrder = 1; // over the translucent grid, still hidden by solid surfaces
  group.add(soldier, ring, label);
  for (const child of group.children) child.raycast = () => {};
  const crown = new THREE.Vector3();
  function tick(camera, viewHeight) {
    const h = 40 / (Math.max(1, viewHeight) * camera.projectionMatrix.elements[5]); // 20 CSS pixels
    label.scale.set(h * map.image.width / map.image.height, h, 1);
    // A small model can put the helmet right against the top edge. Set the label beside it then.
    label.getWorldPosition(crown).applyMatrix4(camera.matrixWorldInverse);
    const depth = -crown.z;
    const above = (1 - crown.applyMatrix4(camera.projectionMatrix).y) * viewHeight / 2;
    if (depth > 0 && above < 28) label.center.set(1.08 + 10 / (depth * label.scale.x), 1);
    else label.center.set(0.5, -0.3);
  }
  return { group, tick };
}
