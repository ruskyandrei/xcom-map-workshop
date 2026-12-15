// ESLint's settings for web_names.py (run it through that script, which names the scratch folder holding ESLint and
// the `globals` package): the page's modules (tools/viewer/web/*.js, not vendor/) as ES modules in the browser, checked
// for missing, unused, duplicate and read-only bindings.
import { readFileSync } from 'node:fs';
import { join } from 'node:path';

const scratch = process.env.WEB_NAMES_SCRATCH;
if (!scratch) throw new Error('run this through tools/viewer/tests/web_names.py: it names the scratch folder holding ESLint and globals');
const browser = JSON.parse(readFileSync(join(scratch, 'node_modules', 'globals', 'globals.json'), 'utf8')).browser;

// Window properties whose names read as a variable of the page's own (the list of the confusing-browser-globals
// package, and `viewport`): app.js declares `open` and `viewport`, clipboard.js `moveTo`, and many functions take a
// `name`, `status`, `parent` or `top`. A function moved out of its module without its import would read the window's
// instead and not throw, so these are not known globals here: a bare use of one is reported.
const CONFUSING = ['addEventListener', 'blur', 'close', 'closed', 'confirm', 'defaultStatus', 'defaultstatus', 'event',
  'external', 'find', 'focus', 'frameElement', 'frames', 'history', 'innerHeight', 'innerWidth', 'length', 'location',
  'locationbar', 'menubar', 'moveBy', 'moveTo', 'name', 'onblur', 'onerror', 'onfocus', 'onload', 'onresize', 'onunload',
  'open', 'opener', 'opera', 'outerHeight', 'outerWidth', 'pageXOffset', 'pageYOffset', 'parent', 'print',
  'removeEventListener', 'resizeBy', 'resizeTo', 'screen', 'screenLeft', 'screenTop', 'screenX', 'screenY', 'scroll',
  'scrollbars', 'scrollBy', 'scrollTo', 'scrollX', 'scrollY', 'self', 'status', 'statusbar', 'stop', 'toolbar', 'top',
  'viewport'];
const known = Object.fromEntries(Object.entries(browser).filter(([n]) => !CONFUSING.includes(n)));
// The page's own uses of those, by the window's name on purpose (no module declares them):
// (app.js, the document and builder sessions, the Map menu, Prepare and the shared state's prefab parameter)
known.location = 'readonly';    // the address's map, project or prefab read, set, and the page reloaded
known.history = 'readonly';     // the address changed without a reload (replaceState: app.js and the two sessions)

export default [
  { ignores: ['**/vendor/**'] },      // (three.js, the page's own copy: not the page's code)
  {
    files: ['**/*.js'],
    // (the exceptions live here, each with its reason, never in the page's own comments)
    linterOptions: { noInlineConfig: true, reportUnusedDisableDirectives: 'off' },
    // ES modules of the latest syntax (its built-in globals come with it); `three` and `three/addons/` are the import
    // map's (index.html), which no rule here resolves
    languageOptions: { ecmaVersion: 'latest', sourceType: 'module', globals: known },
    rules: {
      'no-undef': 'error',
      'no-import-assign': 'error',
      'no-unused-vars': ['error', { args: 'none', caughtErrors: 'none', ignoreRestSiblings: true }],
      'no-duplicate-imports': 'error',
    },
  },
];
