// The library's verdicts on a piece of another map that only hold it back (compiler.py FOREIGN_SOFT; library.js tags
// them; pinned in tests/twin_constants.json, review finding 55)
export const SOFT = ['hidden', 'assembly', 'family', 'check'];

// The Add panel uses these kinds in both map scopes, including the prefab builder.
const CLASS_KIND = {
  XComDestructibleActor: 'Destructible', XComLevelActor: 'Scenery', XComOpacityFadeLevelActor: 'Scenery',
  StaticMeshActor: 'Scenery', XComFracLevelActor: 'Fracturing', XComDecoFracLevelActor: 'Fracturing',
  XComInteractiveLevelActor: 'Door', KAsset: 'Physics', XComLadder: 'Ladder', XComCollectible: 'Collectible',
};

// An effect's or a sound's kind in the Add panel (the effects and sounds plan, Part E: tools/viewer/effects_library.py
// names them): 'fx:Fire', 'snd:Engines'. The menu has Effects and Sounds for all of them, then each kind; lens
// flares (stage FX6b) are one kind, 'flare:Lens flare', under Lens flares. An effect whose particles play a sound in
// the game (a fire's crackle) is listed under Sounds and its sound kind as well (its `soundKind`: 'snd:Fire').
export const effectKind = (family, kind) => `${family === 'sound' ? 'snd' : family === 'flare' ? 'flare' : 'fx'}:${kind ?? 'Other'}`;
const EFFECT_KINDS = ['Nature', 'Fire', 'Light beams and glows', 'Smoke and steam', 'Water', 'Alien', 'Wreckage and trash', 'Other'];
// (effects_library.py's SOUND_KINDS' labels, in its order, then Other)
export const SOUND_KINDS = ['Fire', 'Music and voices', 'Engines', 'Alien', 'Nature and weather', 'Machines', 'Other'];

export function pieceKind(actorClass, family) {
  if (family === 'car') return 'Car';
  if (family === 'van') return 'Van';
  if (family === 'door' || family === 'frameless-door') return 'Door';
  return CLASS_KIND[actorClass] ?? 'Other';
}

// Use the actor the entry will copy. A damage-stage swap or a particle effect says nothing
// about a wreck. Same rule as prop_looks.destroyed_look, including older exports and indices.
export function destroyedLook(source) {
  if (source.actorClass !== 'XComDestructibleActor') return null;
  const look = source.destroyedLook ?? source.destruction?.states?.destroyed?.look;
  return look === 'mesh' || look === 'gone' ? look : 'unknown';
}

const OUTCOMES = { mesh: 'Leaves wreckage', gone: 'Disappears', unknown: 'Unknown' };
export const outcomeLabel = look => look === 'unknown' ? 'Unknown when destroyed' : OUTCOMES[look] ?? '';

export function setActorOptions({ actor, destroyed }, entries) {
  const types = [...new Set(entries.map(e => e.actorClass).filter(Boolean))].sort((a, b) => a.localeCompare(b));
  const update = (select, label, options, show) => {
    const value = select.value;
    select.replaceChildren(new Option(label, 'all'), ...options);
    select.value = show && options.some(o => o.value === value) ? value : 'all';
    select.hidden = !show;
  };
  update(actor, 'All actor types', types.map(type => new Option(type, type)), types.length > 0);
  update(destroyed, 'When destroyed', Object.entries(OUTCOMES).map(([k, label]) => new Option(label, k)),
    types.includes('XComDestructibleActor'));
}

export function matchesActor(entry, actor, destroyed) {
  return (actor === 'all' || entry.actorClass === actor) && (destroyed === 'all' || entry.destroyedLook === destroyed);
}

export function inKind(entry, kind) {
  if (kind === 'all') return true;
  if (kind === 'floors') return Boolean(entry.floor);
  if (kind === 'lights') return Boolean(entry.light);
  if (kind === 'landing') return Boolean(entry.zone);
  if (kind === 'spawns') return Boolean(entry.spawnAdd);
  if (kind === 'diagonal') return Boolean(entry.diagonal);
  if (kind === 'effects') return entry.effect === 'effect';
  if (kind === 'sounds') return entry.effect === 'sound' || Boolean(entry.soundKind);
  if (kind === 'flares') return entry.effect === 'flare';
  return entry.kind === kind || (Boolean(entry.soundKind) && entry.soundKind === kind);
}

export function setKindOptions(select, entries) {
  const value = select.value;
  const kinds = ['Car', 'Collectible', 'Destructible', 'Door', 'Fracturing', 'Invisible', 'Ladder',
                 'Other', 'Physics', 'Scenery', 'Van'];
  // the made pieces (custom geometry plan) first, where the list has them
  const made = ['Walls'].filter(k => entries.some(e => e.kind === k));
  const counts = new Map();
  for (const entry of entries) {
    const kind = entry.light ? 'lights' : entry.zone ? 'landing' : entry.spawnAdd ? 'spawns' : entry.diagonal ? 'diagonal' : entry.kind;
    counts.set(kind, (counts.get(kind) ?? 0) + 1);
    if (entry.floor) counts.set('floors', (counts.get('floors') ?? 0) + 1);
    if (entry.effect) counts.set(`${entry.effect}s`, (counts.get(`${entry.effect}s`) ?? 0) + 1);
    // an effect that plays a sound counts under Sounds and its sound kind too
    if (entry.soundKind) for (const key of ['sounds', entry.soundKind]) counts.set(key, (counts.get(key) ?? 0) + 1);
  }
  // the effects' and sounds' kinds only where the list has some (the map's own scope has none)
  const effects = counts.get('effects') ? [['effects', 'Effects'], ...EFFECT_KINDS.map(k => [effectKind('effect', k), `Effects: ${k}`])] : [];
  const sounds = counts.get('sounds') ? [['sounds', 'Sounds'], ...SOUND_KINDS.map(k => [effectKind('sound', k), `Sounds: ${k}`])] : [];
  const flares = counts.get('flares') ? [['flares', 'Lens flares']] : [];
  select.replaceChildren(new Option('All kinds', 'all'),
    ...[...made.map(k => [k, k]), ['floors', 'Floors'], ['lights', 'Lights'], ['landing', 'Landing zones'], ...(counts.get('spawns') ? [['spawns', 'Spawn points']] : []),
        ...(counts.get('diagonal') ? [['diagonal', 'Diagonal cover']] : []),
        ...kinds.map(k => [k, k]), ...effects, ...sounds, ...flares]
      .map(([key, label]) => new Option(`${label} (${(counts.get(key) ?? 0).toLocaleString()})`, key)));
  if ([...select.options].some(o => o.value === value)) select.value = value;
}
