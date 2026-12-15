// One effective mobility input. The server converts it to normal and dash costs for both range and route.
import { sameTile, statuses } from './tactical_rules.js';

export function createMovement({ $, ask, overlay, rowAt, flashHint, onError }) {
  const strip = $('tacRoute'), input = $('tacMobility');
  let start, end, trip, bands = [], mobility = input.valueAsNumber, rangeId = 0, routeId = 0;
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
      const answer = await ask('route', { from: start, to: end, mobility });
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
      const answer = await ask('range', { from: start, mobility });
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
  function show(candidate) {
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
  input.oninput = () => {
    if (!input.validity.valid || input.valueAsNumber === mobility) return;
    mobility = input.valueAsNumber;
    range();
  };
  input.onchange = () => { input.value = mobility; };
  input.onkeydown = e => { if (e.key === 'Enter' || e.key === 'Escape') input.blur(); };
  return { show, draw, pick, back, reset, hide };
}
