// The Missions panel (Map menu; private/plans/done/mission-types-plan.md, D2): the missions the project is for.
// Each row is one of the base map's missions (ticked: the Build writes its record) or a kind a record alone gives the
// map (an added kind: abduction, terror, a council bomb under LWR, a crashed or landed UFO with a UFO building), with
// what is known of it played and what it needs. A cleared map is asked "What is this map for?" when Clear map runs.
// OK needs one row ticked at least: the Build writes a record for each, and a package with none can't be played.

export const SHIPS = [['eShip_UFOSmallScout', 'Small scout'], ['eShip_UFOLargeScout', 'Large scout'], ['eShip_UFOAbductor', 'Abductor'],
                      ['eShip_UFOSupply', 'Supply ship'], ['eShip_UFOBattle', 'Battleship'], ['eShip_UFOEthereal', 'Overseer']];

/** els: root, form, title, note, list, warn, ok, close, cancel. */
export function createMissionsPanel({ els }) {
  let lastFocus = null, onOk = null, rows = [];
  function hide() { els.root.hidden = true; lastFocus?.focus?.(); }
  function ticked() {
    return rows.filter(r => r.box.checked && !r.box.disabled)
      .map(r => (r.ship ? { ...r.entry, ship: r.ship.value } : { ...r.entry }));
  }
  function changed() {
    const count = ticked().length, none = count === 0;
    els.form.querySelector('#missionsCount').textContent = count + ' included';
    const unknown = rows.find(r => r.ship && r.box.checked && !r.box.disabled && !SHIPS.some(([value]) => value === r.ship.value));
    els.ok.disabled = none || Boolean(unknown);
    els.warn.hidden = !none && !unknown;
    els.warn.textContent = none ? 'Tick at least one mission: the Build writes a record for each, and a package with none can\'t be played.'
      : unknown ? `The UFO mission's ship type, ${unknown.ship.value}, isn't one of the game's ships: choose its ship.` : '';
    for (const r of rows) if (r.ship) r.ship.hidden = !r.box.checked;
  }
  /**
   * title, note: what the panel asks; rows: [{entry ({record: i} or {kind, ship?}), label, checked, words (its state
   * played this way), detail (what it needs, its objects), disabled (why not, or null), ufo (a ship type to choose),
   * chip and chipTitle (a chip after the label, as an added EXALT kind's "2 of 8 placed")}];
   * onOk(entries): the ticked rows' entries, in the rows' order.
   */
  function show({ title, note, rows: given, onOk: ok }) {
    lastFocus = document.activeElement;
    onOk = ok;
    els.title.textContent = title;
    els.note.textContent = note;
    els.list.replaceChildren();
    const locked = given.filter(row => row.ufo && row.disabled);
    const groupUfo = locked.length > 1 && locked.every(row => row.disabled === locked[0].disabled);
    rows = given.map(row => {
      const label = document.createElement('label'), box = document.createElement('input'), body = document.createElement('span');
      label.className = 'bakeoption missionrow';
      box.type = 'checkbox'; box.checked = Boolean(row.checked) && !row.disabled;
      box.disabled = Boolean(row.disabled);
      const name = document.createElement('strong'); name.textContent = row.label;
      const small = document.createElement('small');
      const shared = groupUfo && locked.includes(row);
      small.textContent = shared ? '' : row.entry.kind === 'TerrorSite' && !row.disabled
        ? 'No extra placements needed under Long War.' : [row.words, row.detail, row.disabled].filter(Boolean).join(' ');
      small.hidden = !small.textContent;
      body.append(name, small);
      // (a chip after the name: how much of an added mission's parts is placed, E4)
      if (row.chip) { const chip = document.createElement('span'); chip.className = row.exalt && row.chip !== 'Placed' ? 'chip warn' : 'chip'; chip.textContent = row.chip; chip.title = row.chipTitle ?? ''; name.after(' ', chip); }
      label.title = row.disabled ? row.disabled : '';
      label.append(box, body);
      const wrap = document.createElement('div');
      wrap.className = 'missionrowwrap';
      wrap.append(label);
      let ship = null;
      if (row.ufo) {     // beside the row, not in its label: a click in it doesn't toggle the row
        ship = document.createElement('select');
        ship.className = 'missionship';
        ship.title = 'The UFO the mission is: its ship type goes in the record (Long War\'s pods read it)';
        ship.append(...SHIPS.map(([value, text]) => new Option(text, value)));
        // (a ship type the editor doesn't know, from a file: shown as it is, to be chosen again; review finding 34)
        const known = row.entry.ship === undefined || SHIPS.some(([value]) => value === row.entry.ship);
        if (!known) ship.prepend(new Option(`${row.entry.ship} (unknown: choose a ship)`, String(row.entry.ship)));
        ship.value = row.entry.ship ?? SHIPS[0][0];
        ship.onchange = changed;
        wrap.append(ship);
      }
      if (shared && row === locked[0]) {
        const reason = document.createElement('div');
        reason.className = 'lightnote';
        reason.textContent = row.disabled;
        els.list.append(reason);
      }
      els.list.append(wrap);
      box.onchange = changed;
      return { entry: row.entry, box, ship };
    });
    if (given.some(r => r.exalt)) {
      const note = document.createElement('div');
      note.className = 'lightnote';
      note.textContent = 'EXALT · Shift+T to place objectives. Assign a landing zone in Landing zones.';
      els.list.append(note);
    }
    changed();
    els.root.hidden = false;
    // (OK when a row is ticked; with none, OK is off and can't take the focus: the first row's tick then)
    setTimeout(() => (els.ok.disabled ? els.list.querySelector('input:not(:disabled)') ?? els.cancel : els.ok).focus(), 0);
  }
  els.form.onsubmit = e => {
    e.preventDefault();
    const entries = ticked();
    if (!entries.length || els.ok.disabled) return;
    const ok = onOk;
    hide();
    ok?.(entries);
  };
  els.close.onclick = els.cancel.onclick = hide;
  els.root.addEventListener('keydown', e => { if (e.key === 'Escape') { e.preventDefault(); e.stopPropagation(); hide(); } });
  return { show, get open() { return !els.root.hidden; } };
}
