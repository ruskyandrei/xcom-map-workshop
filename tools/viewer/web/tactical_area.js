// At most one explicit sweep. Never start one from hover or keep it beyond its snapshot.
const palette = { cut:0xff8564, open:0xffb864, away:0xe57891, flanked:0xff766d, protected:0x71dfcd,
                  unseen:0x677380, unknown:0xaa95f0 };
const types = { none:'None', visible:'Visible tiles', flanks:'Flanking tiles', bottlenecks:'Bottlenecks', exposure:'Exposure' };

export function createArea({ $, overlay, release, get, post, current, noReach, flashHint }) {
  const show = $('tacArea'), direction = $('tacDirection'), legend = $('tacLegend');
  let id = 0, job, last, found = new Map();
  function cancel() {
    id++;
    release(job); job = last = null; found.clear();
    show.value = 'none'; legend.textContent = ''; direction.hidden = true;
    overlay.paint([], {});
  }
  function mode(moving) {
    cancel();
    const list = moving ? ['none','bottlenecks','exposure'] : ['none','visible','flanks'];
    show.replaceChildren(...list.map(key => new Option(types[key], key)));
  }
  async function scan() {
    const only = show.value, state = current(), key = direction.value;
    cancel();
    if (!only || only === 'none') return;
    if (!state.fixed || !state.snapshot) return flashHint('Pick a starting tile first');
    if (state.moving) noReach();
    show.value = only; direction.hidden = state.moving;
    legend.textContent = 'Scanning this level… Choose None to cancel.';
    const token = id;
    try {
      const request = { op:'scan', requestId:token, snapshot:state.snapshot, only, level:state.level,
        [state.moving ? 'from' : key]:state.fixed, metres:state.metres, occupied:state.occupied, basis:state.basis };
      let answer = await post('query', request);
      if (token !== id) return release(answer.job);
      job = answer.job;
      while (answer.state !== 'ready') {
        if (answer.state === 'failed') throw new Error(answer.error);
        await new Promise(resolve => setTimeout(resolve, 120));
        if (token !== id) return;
        answer = await get('jobs/' + job);
        if (token !== id) return;
      }
      release(job); job = null;
      if (current().snapshot !== answer.snapshot || current().level !== state.level) return cancel();
      last = answer.result;
      found = new Map(last.tiles.map(row => [String(row.tile), row]));
      const matches = last.tiles.filter(row => row.matches ?? true).length;
      const note = only === 'bottlenecks' ? 'Red · verified cuts. Candidate search only.'
        : only === 'exposure' ? 'Amber · open. Pink · facing away. Teal · protected.'
        : 'Red · flanked. Amber · open. Teal · protected. Grey · unseen. Violet · unknown. Inset · lean only.';
      legend.textContent = matches + ' of ' + last.denominator + ' · ' + note;
      flashHint(legend.textContent);
      draw();
    } catch (error) {
      if (token === id) { cancel(); flashHint(error.message); }
    }
  }
  function draw() {
    if (!last) return;
    overlay.paint(show.value === 'flanks' ? last.tiles.filter(t => t.matches || t.band === 'unknown') : last.tiles, palette);
  }
  function picked(t) {
    const row = found.get(String(t));
    if (row?.lost) flashHint(row.lost + ' other stops lost if occupied');
    if (row && 'seen' in row) flashHint(row.band + ' · ' + (row.seen === null ? 'Unknown sight' : row.seen ? 'Seen from start' : 'Unseen from start'));
    return row && !current().moving && direction.value === 'from';
  }
  show.onchange = direction.onchange = scan;
  return { mode, draw, cancel, picked, outgoing: () => last && !current().moving && direction.value === 'from' };
}
