// One effective mobility input. The server converts it to normal and dash costs for both range and route.
import { sameTile, statuses } from './tactical_rules.js';

// LWR displays one decimal place, truncated. Only offer values the game can show.
const values = Array.from({ length: 100 }, (_, i) => Math.floor((i + 1) * 20 / 3) / 10);

export function createMovement({ $, ask, overlay, rowAt, flashHint, onError }) {
  const strip = $('tacRoute'), input = $('tacMobility');
  const readMobility = () => Number(input.value.trim().replace(',', '.'));
  let basis, start, end, trip, bands = [], mobilityTiles = readMobility(), rangeId = 0, routeId = 0;
  function draw() {
    if (strip.hidden) return;
    overlay.route(start, end, trip);
    overlay.paint(bands);
  }
  async function route() {
    const token = ++routeId;
    trip = null;
    overlay.route(start, end, trip);
    if (!end) return;
    try {
      const answer = await ask('route', { from: start, to: end, mobilityTiles, basis });
      if (!answer || token !== routeId) return;
      trip = answer;
      overlay.route(start, end, trip);
      if (!answer.legs) flashHint('No path to this tile');
      else if (!answer.withinBudget) flashHint('Beyond dash reach');
    } catch (err) { if (token === routeId) onError(err); }
  }
  async function range() {
    const token = ++rangeId;
    bands = []; overlay.paint([]);
    route();
    if (!start || strip.hidden) return;
    try {
      const answer = await ask('range', { from: start, mobilityTiles, basis });
      if (!answer || token !== rangeId) return;
      bands = answer.tiles ?? [];
      draw();
    } catch (err) { if (token === rangeId) onError(err); }
  }
  function pick(t) {
    if (rowAt(t).status !== 'stop') return flashHint(statuses[rowAt(t).status] + ' · Pick a nearby destination');
    if (!start) { start = t; range(); }
    else { end = sameTile(t, start) ? null : t; route(); }
  }
  function show(candidate, source) {
    // Edits can free floors whose stored links still describe the old obstacle.
    // The battle rebuilds those links. Keep the baked links on untouched originals.
    basis = source.original ? 'stored' : 'predicted';
    if (start && rowAt(start).status !== 'stop') start = end = null;
    if (end && rowAt(end).status !== 'stop') end = null;
    if (!start && candidate && rowAt(candidate).status === 'stop') start = candidate;
    range();
  }
  function hide() { rangeId++; routeId++; overlay.paint([]); }
  function reset() { hide(); start = end = trip = null; bands = []; }
  function back() {
    if (end) { end = null; route(); }
    else if (start) { start = null; range(); }
    else return false;
    return true;
  }
  function update(value) {
    if (!values.includes(value) || value === mobilityTiles) return;
    mobilityTiles = value;
    range();
  }
  input.oninput = () => update(readMobility());
  input.onchange = () => {
    if (!values.includes(readMobility())) flashHint('Use the Mobility shown in LWR, or step with ↑ and ↓');
    input.value = mobilityTiles.toFixed(1);
  };
  input.onkeydown = e => {
    if (e.key === 'Enter' || e.key === 'Escape') input.blur();
    if (e.key !== 'ArrowUp' && e.key !== 'ArrowDown') return;
    e.preventDefault();
    update(values[values.indexOf(mobilityTiles) + (e.key === 'ArrowUp' ? 1 : -1)]);
    input.value = mobilityTiles.toFixed(1);
  };
  return { show, draw, pick, back, reset, hide };
}
