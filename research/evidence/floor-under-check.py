"""Read-only: the cover step's floor under its location (research/native/cover-build.md section 4, step 6) with a
line that passes through a box element it starts inside (the floor search's reading, F-152) and with one that meets
it at once (F-382), each tile's straight cover set beside the map's bake (findings register F-382, KNOWN-BUGS.md
KB-71 before its fix).

For every base map the install lists (tools/viewer/library.py donors), or the maps named: every candidate tile (a
floor, no ramp, not fully occupied, no diagonal seed), with the bake's own static flags and floors as the inputs, so
only the cover step is tried; tools/bake/tile_rule.py's FLOOR_UNDER_BOX switched between the two. Counted per map:
the tiles, those whose cover flags are the bake's bit for bit with each rule (and with their location to 0.15 unit
too), those the rules give differently, and those only one rule has right. Each map is read in a process of its own,
which stops itself past LIMIT of memory (a map whose every tile is tried meets every mesh's triangles; some grew past
48 GB): such a map, or one the reader can't take, is listed as not read.

  python -B research/evidence/floor-under-check.py [<map.upk> ... | @<list file>] [--json <out>] [--jobs N]
"""
import json
import sys
import time
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[2] / 'tools'
for d in ('viewer', 'upk', 'bake'):
    sys.path.insert(0, str(TOOLS / d))

def one(path):
    import diagonal_keep
    import lighting_records as lighting
    import numpy as np
    import tile_rule
    start = time.time()
    p = lighting.Package(Path(path))
    ld = diagonal_keep.Loaded(p)
    view = ld.view()
    out = dict(map=Path(path).stem, tiles=0, oldExact=0, newExact=0, changed=0, oldOnly=0, newOnly=0,
               oldPlaceExact=0, newPlaceExact=0, examples=[])
    for t in sorted(ld.flags, key=diagonal_keep._order):
        if not tile_rule.candidate(view, t) or ld.cover.get(t, 0) & 0x10000:
            continue
        res = {}
        for rule in (False, True):
            tile_rule.FLOOR_UNDER_BOX = rule
            res[rule] = tile_rule.cover(ld.world, view, t, False)
        baked = ld.cover.get(t, 0)
        loc = ld.location.get(t) if baked else None
        out['tiles'] += 1
        for rule, key in ((False, 'old'), (True, 'new')):
            r = res[rule]
            exact = r['flags'] == baked
            out[key + 'Exact'] += exact
            place = exact and (r['location'] is None) == (loc is None) and (
                loc is None or all(abs(r['location'][k] - loc[k]) < 0.15 for k in range(3)))
            out[key + 'PlaceExact'] += bool(place)
        if res[False]['flags'] != res[True]['flags'] or res[False]['location'] != res[True]['location']:
            out['changed'] += 1
            o, n = res[False]['flags'] == baked, res[True]['flags'] == baked
            out['oldOnly'] += o and not n
            out['newOnly'] += n and not o
            if len(out['examples']) < 8:
                out['examples'].append([list(t), '%x' % baked, '%x' % res[False]['flags'], '%x' % res[True]['flags'],
                                        loc and [round(v, 1) for v in loc],
                                        res[True]['location'] and [round(v, 1) for v in res[True]['location']]])
    out['seconds'] = round(time.time() - start, 1)
    return out


LIMIT = 6 * 2 ** 30         # a map's worker stops itself past this working set


def watchdog():
    """Stop this process when its working set passes LIMIT (one map grew past 48 GB)."""
    import ctypes
    import os
    import threading
    from ctypes import wintypes

    class Counters(ctypes.Structure):
        _fields_ = [('cb', wintypes.DWORD), ('PageFaultCount', wintypes.DWORD), ('PeakWorkingSetSize', ctypes.c_size_t),
                    ('WorkingSetSize', ctypes.c_size_t), ('QuotaPeakPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaPagedPoolUsage', ctypes.c_size_t), ('QuotaPeakNonPagedPoolUsage', ctypes.c_size_t),
                    ('QuotaNonPagedPoolUsage', ctypes.c_size_t), ('PagefileUsage', ctypes.c_size_t),
                    ('PeakPagefileUsage', ctypes.c_size_t)]
    k32 = ctypes.WinDLL('kernel32')
    psapi = ctypes.WinDLL('psapi')
    k32.GetCurrentProcess.restype = wintypes.HANDLE
    psapi.GetProcessMemoryInfo.argtypes = [wintypes.HANDLE, ctypes.POINTER(Counters), wintypes.DWORD]

    def watch():
        import time as t
        c = Counters()
        c.cb = ctypes.sizeof(c)
        while True:
            psapi.GetProcessMemoryInfo(k32.GetCurrentProcess(), ctypes.byref(c), c.cb)
            if max(c.WorkingSetSize, c.PagefileUsage) > LIMIT:
                print('MEMORY', c.WorkingSetSize, flush=True)
                os._exit(3)
            t.sleep(0.5)
    threading.Thread(target=watch, daemon=True).start()


def main():
    import subprocess
    from concurrent.futures import ThreadPoolExecutor
    args = sys.argv[1:]
    if args and args[0] == '--one':            # one map, in this process: its result as JSON on the last line
        watchdog()
        print(json.dumps(one(args[1])), flush=True)
        return
    jobs = 1
    if '--jobs' in args:
        k = args.index('--jobs')
        jobs = int(args[k + 1])
        del args[k:k + 2]
    out_path = None
    if '--json' in args:
        k = args.index('--json')
        out_path = Path(args[k + 1])
        del args[k:k + 2]
    maps = [m.strip() for a in args for m in (Path(a[1:]).read_text().split('\n') if a.startswith('@') else [a]) if m.strip()]
    if not maps:
        import library
        import settings
        game, _ = settings.game_install(settings.load_settings())
        maps = [str(path) for _, role, path in library.donors(game) if role == 'base']

    def run(path):
        try:
            done = subprocess.run([sys.executable, '-B', __file__, '--one', path], capture_output=True, text=True,
                                  timeout=900)
            last = (done.stdout.strip().splitlines() or [''])[-1]
            if done.returncode == 0:
                return json.loads(last)
            # (the reason alone: its last line, with no folder in it)
            why = 'past %d GB of memory' % (LIMIT >> 30) if last.startswith('MEMORY') else \
                (done.stderr.strip().splitlines() or ['exit %s' % done.returncode])[-1][:200]
            return dict(map=Path(path).stem, error=why)
        except subprocess.TimeoutExpired:
            return dict(map=Path(path).stem, error='over 900 s')

    results = []
    with ThreadPoolExecutor(jobs) as pool:
        for r in pool.map(run, maps):
            results.append(r)
            if 'error' in r:
                print(r['map'], 'NOT READ:', r['error'], flush=True)
                continue
            print(r['map'], 'tiles', r['tiles'], 'old', r['oldExact'], 'new', r['newExact'], 'changed', r['changed'],
                  'oldOnly', r['oldOnly'], 'newOnly', r['newOnly'], 'place old/new', r['oldPlaceExact'], r['newPlaceExact'],
                  '%.0fs' % r['seconds'], flush=True)
    read = [r for r in results if 'error' not in r]
    total = {k: sum(r[k] for r in read) for k in ('tiles', 'oldExact', 'newExact', 'changed', 'oldOnly', 'newOnly',
                                                  'oldPlaceExact', 'newPlaceExact')}
    total['maps'], total['notRead'] = len(read), [r['map'] for r in results if 'error' in r]
    print('total', total)
    if out_path:
        out_path.write_text(json.dumps(dict(total=total, maps=results), indent=1) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
