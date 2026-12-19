// The editor log's rules on the page (editor log plan; the log's form is research/editor-contracts.md section 18): how
// often the page sends its events and how many it keeps, what counts as slow or a freeze, the minute's frame times
// worked out, the files an open fetched summed up, a selection's kinds counted and what changed in the view. Pure:
// editor_log.js does the sending and the listening (log_rules_test.mjs).

// The kinds the page may send (editor_log.py PAGE_KINDS).
export const PAGE_KINDS = new Set(['page', 'open', 'save', 'edit', 'select', 'view', 'window', 'slow', 'freeze', 'frames',
                                   'notice', 'error']);
export const SEND_EVERY = 5000;       // ms between posts
export const SEND_AT = 200;           // events that send at once
export const POST_MAX = 500;          // events in one post (the server takes no more)
export const KEEP = 2000;             // events kept while the server can't be reached
export const SLOW_STEP = 100;         // a busy step this long or longer is written
export const SLOW_HUB = 50;           // an edit hub run this long or longer is written, with its refreshes of SLOW_PART
export const SLOW_PART = 10;
export const FREEZE = 200;            // the page's thread held this long (a long task)
export const GAP_FREEZE = 250;        // or this long between frames, where the browser has no long tasks
export const FRAMES_EVERY = 60000;    // a frames line a minute
export const FRAMES_DETAILED = 5000;  // and every five seconds with Record in detail
export const FRAMES_KEPT = 4000;      // frame times kept for one line
export const SELECT_JOIN = 500;       // selections joined over this long
export const TEXT_MAX = 8000;         // a text cut to this

/** A text kept to TEXT_MAX characters. */
export const cut = (text, max = TEXT_MAX) => {
  const s = String(text ?? '');
  return s.length > max ? `${s.slice(0, max)}…` : s;
};

/** The words and stack of whatever was thrown or logged: an Error, an event's reason, anything else. */
export function errorWords(value) {
  if (value instanceof Error || (value && typeof value === 'object' && 'message' in value))
    return { words: cut(value.message || value.name || 'Error'), ...(value.stack ? { stack: cut(value.stack) } : {}) };
  if (value && typeof value === 'object') {
    try { return { words: cut(JSON.stringify(value)) }; } catch { return { words: cut(String(value)) }; }
  }
  return { words: cut(value) };
}

/** A console call's arguments as one line, with the stack of the first Error among them. */
export function consoleWords(args) {
  const error = args.find(a => a instanceof Error);
  const words = args.map(a => (a instanceof Error ? a.message : typeof a === 'object' && a !== null ? errorWords(a).words : String(a))).join(' ');
  return { words: cut(words), ...(error?.stack ? { stack: cut(error.stack) } : {}) };
}

/** Mean, 95th percentile and worst of a list of times in ms, to a tenth; null for none. */
export function stats(values) {
  const n = values.length;
  if (!n) return null;
  const sorted = Float64Array.from(values).sort();
  const tenth = v => Math.round(v * 10) / 10;
  let sum = 0;
  for (const v of sorted) sum += v;
  return { mean: tenth(sum / n), p95: tenth(sorted[Math.min(n - 1, Math.floor(n * 0.95))]), worst: tenth(sorted[n - 1]) };
}

/** The queue kept to `max` events: the oldest that are not errors go first. Returns how many went. */
export function keepQueue(queue, max = KEEP) {
  let over = queue.length - max, gone = 0;
  for (let k = 0; over > 0 && k < queue.length;) {
    if (queue[k].kind !== 'error') { queue.splice(k, 1); over--; gone++; } else k++;
  }
  if (over > 0) { queue.splice(0, over); gone += over; }
  return gone;
}

/** A URL as the log writes it: its path, without the origin and the query. */
export function routeOf(url) {
  try { return new URL(url, 'http://page/').pathname; } catch { return String(url).split('?')[0]; }
}

/** The files an open fetched, from the browser's resource timings ({name, duration, transferSize, encodedBodySize}):
 *  {n, bytes, took (the sum of their times), slowest: the five slowest [{route, took}]}. */
export function filesSummary(entries) {
  const list = entries.filter(e => e && typeof e.duration === 'number');
  const bytes = list.reduce((s, e) => s + (e.transferSize || e.encodedBodySize || 0), 0);
  const slowest = [...list].sort((a, b) => b.duration - a.duration).slice(0, 5)
    .map(e => ({ route: routeOf(e.name), took: Math.round(e.duration) }));
  return { n: list.length, bytes, took: Math.round(list.reduce((s, e) => s + e.duration, 0)), slowest };
}

/** {kind: count} of the things picked, by `kindOf(thing)`. */
export function kindCounts(things, kindOf) {
  const out = {};
  for (const thing of things) { const k = kindOf(thing) ?? 'other'; out[k] = (out[k] ?? 0) + 1; }
  return out;
}

/** The fields of `now` that differ from `before` (the view, the look, the tool, the floors), or null. */
export function changed(before, now) {
  const out = {};
  for (const [k, v] of Object.entries(now)) if (JSON.stringify(before?.[k]) !== JSON.stringify(v)) out[k] = v;
  return Object.keys(out).length ? out : null;
}

/** An edit hub run's line, when it was slow: { step, took, parts: the refreshes of SLOW_PART or longer }, else null.
 *  `parts`: [[name, ms]]. */
export function hubSlow(run, took, parts, slow = SLOW_HUB) {
  if (took < slow) return null;
  return { step: `edit hub: ${run}`, took: Math.round(took),
           parts: parts.filter(([, ms]) => ms >= SLOW_PART).map(([name, ms]) => ({ name, took: Math.round(ms) })) };
}

/** What was under way when the page froze: the newest busy step's words, else the last event's kind and its words. */
export function during(steps, last) {
  if (steps.length) return steps.at(-1).words;
  if (!last) return 'idle';
  const what = last.step ?? last.words ?? last.what ?? last.name ?? '';
  return what ? `${last.kind}: ${cut(what, 120)}` : last.kind;
}

// ---- Save a bug report's window (bug_report.js): its rows' words, from the parts the server offers
// (bug_report.py parts: {key, available, bytes, name})
export const REPORT_WORDS = {
  log: ["This session's log", 'What was done in the editor since it started, what went wrong and how long things took'],
  previous: ['The session before', "The log of the editor's run before this one: the one that matters after a crash"],
  setup: ['Game install and checks', "The editor's settings and the Game install and checks results"],
  project: ['The open project', 'The project as saved, and its unsaved changes'],
  build: ['Its last build', "The last build's manifest, its logs and what it printed"],
  originals: ["Its models' original files", 'The files of the models the project places, as your library keeps them: '
              + 'each taken whole, or left out where the zip has no room. Off unless you tick it'],
};

/** A size in words: 820 KB, 3.4 MB. */
export function sizeWords(bytes) {
  if (bytes < 1024 * 1024) return `${Math.max(1, Math.round(bytes / 1024))} KB`;
  return `${(bytes / 1048576).toFixed(1)} MB`;
}

/** The window's rows: each part's words (a project's and a build's with its name), tip, size (before the zip packs
 *  it), whether it is ticked and whether it can be. */
export function reportRows(parts) {
  return parts.map(p => {
    const [words, title] = REPORT_WORDS[p.key] ?? [p.key, ''];
    const named = p.name && (p.key === 'project' || p.key === 'build') ? `${words}: ${p.name}`
      : p.files?.length ? `${words}: ${p.files.map(f => `${f.name} (${sizeWords(f.bytes)})`).join(', ')}` : words;
    // (a part offered off, the models' original files: ticked only by the user)
    return { key: p.key, words: named, title, size: !p.available ? 'none' : p.bytes == null ? '' : sizeWords(p.bytes),
             checked: Boolean(p.available) && p.checked !== false, disabled: !p.available };
  });
}
