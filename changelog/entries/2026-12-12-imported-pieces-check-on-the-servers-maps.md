### The imported-pieces check looks only at imported maps its test server holds, and --all's cache lists none

The browser check `imported-pieces` (the `imports` run of `browser_smoke.py --all`;
[browser_lending.py](../../tools/viewer/tests/browser_lending.py)) stopped with `KeyError: 'placing'` on a scratch cache
that `--all` had made itself: the cache's library had been read with the settings' folder of imported maps, so All
maps listed pieces of four imported maps of that folder, while the test server's own imported maps are a scratch
folder beside its projects, empty, and it answered `/maps/<map>/uses.json` for them with a 404. Neither side of the
editor is wrong: the cache and the server were read with two different folders. The check (77e96476, the lending
plan's L3) met this on any computer whose imported maps lend pieces no game map places.

Now the check takes only the imported maps the server lists in `/maps.json` and, where the library lists only others,
skips its first part saying which maps and why; and `--all`'s own scratch cache scans the library with an empty folder
of imported maps (`viewer.py library scan --imported`, [browser_smoke.py](../../tools/viewer/tests/browser_smoke.py)
`scratch_cache`), as its servers' imported maps start empty. A cache given with `--cache` may still list imported maps:
the check then skips that part with the reason.

Checked: `--all --runs imports` on a scratch cache listing four imported maps failed as above before and passes after
(the first part skipped, naming the four maps); `--all --runs imports` on a fresh cache of its own, scanned with no
imported maps.
