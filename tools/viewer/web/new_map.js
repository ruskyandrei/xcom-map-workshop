// New map is a step of the map browser. Keep its existing search, scroll and selection behind
// the form. Leave the current document only once creation and the unsaved-work guard succeed.
import { api, uuid } from './project.js';

export function connectNewMap({ $, goTo }) {
  const dialog = $('mapDialog'), browser = $('mapForm'), form = $('newMapForm');
  const name = $('newMapName'), title = $('newMapTitle'), width = $('newMapWidth'), depth = $('newMapDepth');
  const back = $('newMapBack'), submit = $('newMapCreate'), result = $('newMapPreview');
  let sequence = 0, timer = null, approved = null, busy = false, id;
  const fields = [name, title, width, depth];
  const request = () => ({ name: name.value.trim(), title: title.value, grid: [Number(width.value), Number(depth.value), 12],
                           mission: 'Abduction', ground: 'flat' });
  function state(message, warn = false) {
    result.textContent = message;
    result.classList.toggle('warn', warn);
    submit.disabled = busy || !approved;
    back.disabled = $('newMapClose').disabled = busy;
    for (const field of fields) field.disabled = busy;
  }
  function preview() {
    clearTimeout(timer);
    const serial = ++sequence, args = request();
    approved = null;
    if (!args.name) { state('Name the project to preview its mission record.'); return; }
    state('Checking the map name and game files…');
    timer = setTimeout(async () => {
      try {
        const plan = await api.newMap({ ...args, preview: true });
        if (serial !== sequence) return;
        approved = { ...args, preview: false, id, expectedOutput: plan.output.shipAs };
        const row = plan.identityPreview.rows[0];
        state([`Family · ${row.family}`, row.display, plan.reason].filter(Boolean).join('\n'));
      } catch (error) { if (serial === sequence) state(error.message, true); }
    }, 200);
  }
  function cancel() {
    if (busy) return;
    clearTimeout(timer); sequence++;
    form.hidden = true; browser.hidden = false;
    $('mapNew').focus();
  }
  $('mapNew').onclick = () => {
    browser.hidden = true; form.hidden = false;
    id = uuid(); form.reset();
    preview(); name.focus();
  };
  for (const field of fields) field.oninput = preview;
  back.onclick = $('newMapClose').onclick = cancel;
  form.onkeydown = e => {
    if (e.key === 'Escape') { e.preventDefault(); cancel(); }
    if ((e.ctrlKey || e.metaKey) && ['s', 'o', 'f', 'b'].includes(e.key.toLowerCase())) e.preventDefault();
    if (e.key !== 'Tab') e.stopPropagation();
  };
  form.onsubmit = async e => {
    e.preventDefault();
    if (busy || !approved) return;
    const payload = approved;
    busy = true;
    dialog.hidden = true;
    let failure = null;
    const left = await goTo(async () => {
      dialog.hidden = false;
      state('Preparing the local base and saving your new map…');
      try {
        const made = await api.newMap(payload);
        return { map: made.map, project: made.id, scene: null, mission: null };
      } catch (error) { failure = error.message; return null; }
    });
    if (!left) {
      busy = false;
      dialog.hidden = false;
      if (failure) { approved = null; state(`${failure} Edit a field to check again.`, true); }
      else preview();
      name.focus();
    }
  };
}
