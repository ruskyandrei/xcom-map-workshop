// A route has its own pins. Selecting it never creates a shot.
import { text } from './dom_words.js';
import { probe, sameTile, statuses } from './tactical_rules.js';

export function createMovement({ area, $, ask, overlay, coords, rowAt, levelOf, loadLevel, changeLevel, handOff,
                                 flashHint, zoneSoldiers, zoneState, gridOf, onError }) {
  let start, end, stop, auto = false, picking = false, reach = false;
  let trip, bands = [], serial = 0;
  const strip = $('tacRoute'), landing = $('tacLanding');
  const stopAt = () => trip?.via ?? stop;
  const options = () => ({ budgets: [Number($('tacFirst').value), Number($('tacTotal').value)], basis: $('tacBasis').value });
  function draw() {
    if (strip.hidden) return;
    const stopWord = t => t && rowAt(t).status !== 'stop' ? ' (unavailable)' : '';
    const via = stopAt();
    $('tacTrip').textContent = !start ? 'Pick a start' : coords(start) + stopWord(start) + ' → ' +
      (via ? coords(via) + stopWord(via) + ' → ' : '') + (end ? coords(end) + stopWord(end) : 'Pick a destination');
    $('tacCost').textContent = trip?.legs ? 'Cost ' + trip.legs.map(l => Number(l.cost.toFixed(2))).join(' + ') +
      (trip.withinBudget ? '' : ' · Over budget') : reach ? 'Reach · ' + bands.length + ' stops' : '';
    $('tacVia').textContent = picking ? 'Cancel pick' : stop ? 'Remove stop' : 'Pick stop';
    $('tacVia').disabled = !start; $('tacReverse').disabled = !end;
    $('tacSuggest').setAttribute('aria-pressed', auto);
    $('tacReach').setAttribute('aria-pressed', reach);
    $('tacInspectStop').disabled = !start;
    const detail = $('tacSteps');
    detail.replaceChildren();
    if (picking) detail.textContent = 'Pick a legal stopping tile on the way.';
    else if (trip?.reason) detail.textContent = trip.reason;
    else if (trip?.note) detail.textContent = trip.note;
    else if (reach) detail.textContent = 'Teal · first limit. Blue · total limit. Costs are estimates.';
    for (const leg of trip?.legs ?? []) for (const step of leg.steps) {
      if (step.action !== 'plain') detail.append(' ' + step.action + ' → ' + coords(step.to) + ' ');
    }
    for (const n of new Set(trip?.tiles?.map(t => t[2]))) {
      if (levelOf() != null && n !== levelOf()) text(detail, 'button', 'Reveal level ' + n).onclick = () => changeLevel(n);
    }
    overlay.route(start, end, via, trip);
    overlay.paint(bands, {1:0x52ecc3, 2:0x599eff});
    area.draw();
  }
  async function solve() {
    const id = ++serial;
    trip = null; bands = []; draw();
    if (!start || strip.hidden) return;
    const params = { ...options(), from: start };
    if (params.budgets[1] < params.budgets[0] || params.budgets[0] < 0)
      return flashHint('Use increasing, non-negative limits');
    try {
      const [path, area] = await Promise.all([
        end ? ask('route', { ...params, to: end, via: stop, suggest: auto }) : null,
        reach ? ask('range', params) : null,
      ]);
      if (id !== serial || strip.hidden) return;
      await Promise.all([...new Set(path?.tiles?.map(t => t[2]))].map(loadLevel));
      if (id !== serial || strip.hidden) return;
      trip = path; bands = area?.tiles ?? []; draw();
    } catch (err) { if (id === serial) onError(err); }
  }
  function pick(t) {
    if (rowAt(t).status !== 'stop') return flashHint(statuses[rowAt(t).status] + ' · Pick a nearby destination');
    if (picking) { picking = auto = false; stop = t; }
    else if (!start) start = t;
    else if (!sameTile(t,start)) end = t;
    solve();
  }
  function show(candidate) {
    if (!start && candidate && rowAt(candidate).status === 'stop') start = candidate;
    landing.replaceChildren(new Option('Landing slot…', ''));
    const state = zoneState();
    for (const [i, z] of state.zones.entries()) {
      zoneSoldiers(z, state).forEach((s, n) => landing.add(new Option('Zone ' + (i+1) + ' · Slot ' + (n+1), JSON.stringify(s.location))));
    }
    landing.hidden = landing.length === 1;
    solve();
  }
  landing.onchange = async () => {
    if (!landing.value) return;
    const [x,y,z] = JSON.parse(landing.value), g = gridOf(), id = ++serial;
    area.cancel(); landing.value = '';
    try {
      for (let k = g.dims[2]-1; k >= 0; k--) {
        const t = probe(g, x,y,k);
        if (!t || !g.levels[k] || Math.abs(g.corner[2]+64*k-z) > 200) continue;
        await loadLevel(k);
        if (id !== serial) return;
        const r = rowAt(t);
        if (r.status === 'stop' && r.location[2] >= z-112 && r.location[2] <= z+16) {
          start = t; if (levelOf() != null) await changeLevel(k); solve(); return;
        }
      }
      flashHint('No valid destination under that landing slot');
    } catch (err) { if (id === serial) onError(err); }
  };
  function reset() { area.cancel(); serial++; start = end = stop = trip = null; picking = auto = reach = false; bands = []; }
  function back() {
    if (picking) picking = false;
    else if (stop) stop = null;
    else if (end) end = null;
    else if (start) { area.cancel(); start = null; }
    else return false;
    solve(); return true;
  }
  $('tacVia').onclick = () => { if (stop) stop = null; else picking = !picking; solve(); };
  $('tacReverse').onclick = () => { area.cancel(); [start, end] = [end, start]; picking = false; solve(); };
  $('tacSuggest').onclick = () => { auto = !auto; picking = false; stop = null; solve(); };
  $('tacReach').onclick = () => { area.cancel(); reach = !reach; solve(); };
  $('tacInspectStop').onclick = () => handOff(stopAt() ?? end ?? start);
  $('tacRestart').onclick = () => { reset(); draw(); };
  for (const id of ['tacFirst','tacTotal','tacBasis']) $(id).onchange = solve;
  $('tacBasis').onchange = () => { area.cancel(); solve(); };
  return { noReach: () => { reach = false; bands = []; solve(); }, show, draw, pick, back, reset, hide: () => { serial++; picking = false; }, start: () => start, pins: () => [start,end,stop].filter(Boolean), options };
}
