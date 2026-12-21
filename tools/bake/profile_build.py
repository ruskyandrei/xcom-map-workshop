"""Where a build's time went (faster-bake plan, section 6.2): the stages' seconds from the package's manifest, and
the relight's own record of its phases, its slowest pieces, the pieces kept from the last build, its workers' peak
memory and the packages it decoded.

  python -B tools/bake/profile_build.py <package folder | manifest.json | work folder> [--pieces 10]

A package folder is <builds>/<Variant>; its manifest names the build's work folder (from the builds folder, which it
writes <builds>), where the relight's record is (<work>/lit/<Variant>.relight.json). The smaller
logs/build-timing.json survives pruning. It also covers a quick build, retries and child-process CPU.
"""
import argparse
import json
from pathlib import Path


def _record(path):
    try:
        data = json.loads(path.read_text(encoding='utf-8'))
        return data if isinstance(data, dict) else None
    except (OSError, ValueError):
        return None


def load(path):
    path = Path(path)
    manifest = None
    folder = path.parent if path.is_file() else path
    manifest = _record(path if path.is_file() else folder / 'manifest.json')
    work = Path(manifest['work']) if manifest and manifest.get('work') else folder
    if manifest and str(manifest.get('work')).startswith('<builds>'):
        # a package's manifest names the builds folder by a placeholder (tools/viewer/folder_scrub.py): the folder
        # the package lies in
        work = folder.parent / manifest['work'][len('<builds>'):].lstrip('\\/')
    records = sorted((work / 'lit').glob('*.relight.json')) if (work / 'lit').is_dir() else []
    relight = _record(records[0]) if records else None
    if relight and relight.get('reportVersion') == 2:
        # Reconstruct the legacy diagnostic view without copying the edit for each receiver.
        for row in relight.get('components') or []:
            delta = row.get('delta') if isinstance(row, dict) else None
            if isinstance(delta, dict):
                delta.setdefault('edit', relight.get('edit'))
    detail = _record(work / 'logs' / 'build-timing.json')
    if detail and detail.get('version') == 1:
        if not manifest:
            manifest = dict(buildId=detail.get('buildId', work.name), quick=detail.get('quick'),
                            seconds=detail.get('seconds', '?'),
                            stages=[dict(stage=k, seconds=v) for k, v in detail.get('stages', {}).items()])
        manifest['phaseTimes'] = detail
    return manifest, relight


def phase_lines(detail):
    for index, attempt in enumerate(detail.get('attempts', []), 1):
        yield f"attempt {index}, exit {attempt.get('exitCode', '?')} (wall seconds, process CPU seconds)"
        for tool in attempt.get('tools', []):
            if not tool.get('phases'):
                continue
            label = tool['tool'] + ('' if tool.get('complete') else ' interrupted')
            yield f"  {label:<26} {tool['wall']:8.2f} {tool['cpu']:8.2f}"
            for name, pair in tool['phases'].items():
                yield f"    {name:<24} {pair['wall']:8.2f} {pair['cpu']:8.2f}"
            if tool.get('counts'):
                yield '    ' + ', '.join(f'{k} {v}' for k, v in tool['counts'].items())
        if any('relightProcess' in t.get('phases', {}) for t in attempt.get('tools', [])):
            yield '  relightProcess includes the relight child above. Count its wall time once.'


def lines(manifest, relight, pieces=10):
    out = []
    if manifest:
        mode = 'unknown' if manifest.get('quick') is None else 'quick' if manifest['quick'] else 'full'
        out.append('%s, %s build, %s s' % (manifest.get('buildId'), mode,
                                           manifest.get('seconds')))
        out.append('stages:')
        for s in manifest.get('stages') or []:
            out.append('  %-12s %7s s' % (s['stage'], s.get('seconds', '?')))
        out.extend(phase_lines(manifest.get('phaseTimes', {})))
    timing = (relight or {}).get('timing')
    if not timing:
        out.append('no relight record with timings (a quick build, or one made before they were recorded)')
        return out
    out.append('relight (%d workers):' % relight.get('jobs', 0))
    names = dict(scenes='opening the map, the scenes', reach='the receivers, the reach test',
                 pieces='the pieces and shadow maps', shadowMaps='shadow maps put together',
                 writing='writing the lighting', total='in all')
    for key, label in names.items():
        if key in timing['seconds']:
            out.append('  %-30s %7.1f s' % (label, timing['seconds'][key]))
    out.append('  pieces: %d relit (%.0f s summed over the workers), %d kept from the last build, %d written, '
               '%d unchanged, %d left by the quick test' % (
                   timing.get('piecesRelit', 0), timing.get('pieceSecondsSummed', 0), timing.get('piecesKept', 0),
                   len(relight.get('components') or []), len(relight.get('unchanged') or []),
                   len(relight.get('unreached') or [])))
    if timing.get('shadowMapsTraced'):
        out.append('  shadow maps: %d traced with the pieces (%.0f s summed over the workers)' % (
            timing['shadowMapsTraced'], timing.get('shadowMapSecondsSummed', 0)))
    out.append('  a worker\'s peak memory: %s MB' % timing.get('peakWorkerMemoryMB'))
    memory = timing.get('memory')
    if memory:
        mode = 'automatic' if memory['automatic'] else 'explicit'
        out.append(f"  {mode} worker limit {memory['limit']}, parent peak {memory['parentPeakMemoryMB']} MiB")
        for field, label in [('physicalMB', 'physical'), ('commitMB', 'commit')]:
            if field in memory['start']:
                out.append(f"  available {label} at start {memory['start'][field]} MiB, "
                           f"sampled minimum {memory['minimum'][field]} MiB")
        if memory['peakWorkerCommitMB']:
            out.append(f"  peak commit, parent {memory['parentPeakCommitMB']} MiB, "
                       f"largest worker {memory['peakWorkerCommitMB']} MiB")
        for kind, rise in sorted(memory['largestWorkingSetPeakIncreases'].items()):
            if rise['increaseMB']:
                out.append(f"  {kind} largest working set peak increase {rise['increaseMB']} MiB "
                           f"during {rise['step']} on {rise['component']}")
    d = timing.get('packagesDecoded') or {}
    out.append('  packages: %s decoded (%.1f s), %s from this process, %s from the kept images' % (
        d.get('decoded'), d.get('seconds', 0), d.get('memo'), d.get('disk')))
    slow = sorted((timing.get('pieceSeconds') or {}).items(), key=lambda x: -x[1])[:pieces]
    if slow:
        out.append('  the slowest pieces (seconds summed over their bands):')
        reports = {r['component']: r for r in relight.get('components') or []}
        for path, seconds in slow:
            texels = (reports.get(path) or {}).get('texels') or {}
            out.append('    %7.1f  %s%s' % (seconds, path.split('.', 2)[-1], '  (%s texels, %s in reach)' % (
                texels.get('covered'), texels.get('inReach', 'all')) if texels else ''))
    return out


def main():
    a = argparse.ArgumentParser(description=__doc__.split('\n')[0])
    a.add_argument('build', type=Path)
    a.add_argument('--pieces', type=int, default=10, help='how many of the slowest pieces to list')
    args = a.parse_args()
    print('\n'.join(lines(*load(args.build), pieces=args.pieces)))


if __name__ == '__main__':
    main()
