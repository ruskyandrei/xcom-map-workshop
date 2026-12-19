// References to the user's assets and to the game's materials, and the two scales a model has (the asset library
// plan, sections 3 and 7.1): the twin of tools/viewer/asset_refs.py, which says what each form and scale is. Each
// check gives null, or {code, words}. The cases both pass are tests/asset_ref_cases.json (shared_cases_test.mjs).
// Pure: it imports nothing.

export const ASSET_ID = /^[a-z0-9](?:[a-z0-9-]{0,62}[a-z0-9])?$/;
const DEVICES = new Set(['con', 'prn', 'aux', 'nul', ...[...Array(10).keys()].flatMap(k => [`com${k}`, `lpt${k}`])]);
const GAME_PATH = /^[A-Za-z0-9_][A-Za-z0-9_-]{0,79}(?:\.[A-Za-z0-9_][A-Za-z0-9_-]{0,119}){1,3}$/;
export const REVISION_MAX = 1e9;
export const SCALE_LOW = 0.01, SCALE_HIGH = 100;

const number = v => typeof v === 'number' && Number.isFinite(v);
const plainRecord = v => v !== null && typeof v === 'object' && !Array.isArray(v);
const sameKeys = (value, keys) => {
  const own = Object.keys(value).sort();
  return own.length === keys.length && own.every((k, i) => k === [...keys].sort()[i]);
};

export function idProblem(value) {
  if (typeof value !== 'string' || !ASSET_ID.test(value)) {
    return { code: 'asset-id', words: 'an asset\'s id is 1 to 64 lower-case letters, digits and hyphens, starting and ending with a letter or a digit' };
  }
  if (DEVICES.has(value)) return { code: 'asset-id', words: `an asset's id can't be ${value}, a name Windows keeps for a device` };
  return null;
}

export function referenceProblem(value, field = 'material') {
  if (field !== 'model' && field !== 'material') throw new Error(`no reference field ${field}`);
  const either = field === 'model' ? '' : ' or {"game": "Package.Group.Name"}';
  if (!plainRecord(value)) return { code: 'reference', words: `a reference is {"asset": id, "revision": n}${either}` };
  if (sameKeys(value, ['asset', 'revision'])) {
    const problem = idProblem(value.asset);
    if (problem) return problem;
    const r = value.revision;
    if (!Number.isInteger(r) || r < 1 || r > REVISION_MAX) {
      return { code: 'asset-revision', words: `an asset's revision is a whole number from 1 to ${REVISION_MAX}` };
    }
    return null;
  }
  if (sameKeys(value, ['game'])) {
    if (field === 'model') return { code: 'reference', words: 'a model is one of your assets: {"asset": id, "revision": n}' };
    const path = value.game;
    if (typeof path !== 'string' || path.length > 256 || !GAME_PATH.test(path)) {
      return { code: 'game-path', words: 'a game material is named by its path, Package.Group.Name: two to four names of letters, digits, _ and -, joined by dots' };
    }
    return null;
  }
  return { code: 'reference', words: `a reference is {"asset": id, "revision": n}${either}, and nothing else` };
}

export function sizeProblem(value) {
  if (!number(value) || value < SCALE_LOW || value > SCALE_HIGH) {
    return { code: 'size', words: `an asset's size is one number from ${SCALE_LOW} to ${SCALE_HIGH}` };
  }
  return null;
}

// A placed model's request (a made piece's `generated` of kind 'model'): asset_refs.py model_problem's twin, on
// tests/model_record_cases.json. Nothing but its kind, version, model and scale: where its files are and how the
// compiler cuts it are the Build's own.
export const MODEL_VERSIONS = [1];
const MODEL_KEYS = ['kind', 'version', 'model', 'scale'];
export function modelProblem(g) {
  if (!plainRecord(g) || g.kind !== 'model') {
    return { code: 'model-record', words: 'a model\'s request is {"kind": "model", "version": 1, "model": {"asset": id, "revision": n}, "scale"?: [x, y, z]}' };
  }
  if (!Number.isInteger(g.version) || !MODEL_VERSIONS.includes(g.version)) {
    return { code: 'model-version', words: `a model's request is version ${MODEL_VERSIONS.join(' or ')} (it has ${JSON.stringify(g.version)}): a newer editor made it` };
  }
  const extra = Object.keys(g).filter(k => !MODEL_KEYS.includes(k)).sort();
  if (extra.length) {
    return { code: 'model-field', words: `a model's request holds its kind, version, model and scale only, not ${extra.join(', ')}: where its files are and how it is cut are the Build's own` };
  }
  if (!Object.hasOwn(g, 'model')) return { code: 'reference', words: 'a model\'s request names its asset: {"asset": id, "revision": n}' };
  const problem = referenceProblem(g.model, 'model');
  if (problem) return problem;
  return Object.hasOwn(g, 'scale') ? scaleProblem(g.scale) : null;
}

export function scaleProblem(value) {
  if (!Array.isArray(value) || value.length !== 3 || !value.every(number)) {
    return { code: 'scale', words: 'a placement\'s scale is three numbers' };
  }
  if (!value.every(v => Math.abs(v) >= SCALE_LOW && Math.abs(v) <= SCALE_HIGH)) {
    return { code: 'scale', words: `each of a placement's scale factors is ${SCALE_LOW} to ${SCALE_HIGH} in size (a negative one mirrors)` };
  }
  return null;
}
