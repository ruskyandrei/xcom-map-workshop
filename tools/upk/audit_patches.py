"""Long War's patch levels taken apart into changes: a read-only research tool, not shipped.

  python -B tools/upk/audit_patches.py <CookedPCConsole folder> [--json out.json] [--level patch_bar] [--proposed]

For every patch_*.upk of the folder: the level's actors by class, its script's events, and its script taken apart
into changes by the script reader's rule (tools/viewer/patch_script.py: its walk, its rule and its record are this
tool's), each op classed by tools/viewer/patch_actions.json. The rule is the one Part A's census proposed and Part B
took: a change whose last op leads to several ops has each of them as its next, changes entered by links of one
output of one op (siblings of one fork) that each end their branch are one, and an action on the way from a For
Loop's body back to the loop is in the loop's change. --proposed is still taken and does nothing: the rule as first
written is gone with this tool's own walk (Part A's counts of it are in the plan's "Part A's results").

It prints a line a level and the totals; --level prints one level's changes in full; --json writes every record, the
reader's record with the census's own fields beside it (whys, unknown, events, each change's flow and its names'
classes).

--cut <scratch folder> is the cut's census (the patch levels plan, Part E4): every change of every script that comes
apart is cut alone, and every script is switched off, each in a copy of its level written to the scratch folder by the
Build's copy tool (tools/bake/kismet_skip.py skip, as the compiler's edit for that change alone would make it) and read
back (kismet_skip.verify: no op of the change reached from any event, every other op the level reached still
reached, nothing else of the sequence changed), then read again by the export's reader (patch_script.read: the copy's
script must read, with that change gone). It prints a line per failure and the counts. --skip names a level to leave
out (a Build's copy of a level that sits in the folder: a variant's `patch_bar_<variant>.upk`).

  python -B tools/upk/audit_patches.py <CookedPCConsole> --cut <scratch> [--skip patch_bar_Patch136a ...] [--json out.json]
"""
import argparse
import collections
import json
import struct
import sys
from pathlib import Path

TOOLS = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(TOOLS))
import paths  # noqa: E402
paths.use('viewer')
from package import FormatError, Package  # noqa: E402
import patch_script  # noqa: E402


def read_level(path, table):
    """One patch level's record: {level, actors {class: count}, listed, unread, nested, script (None for a level with
    no op, else the reader's record with the census's fields: whys, unknown, events; each change's flow, siblings,
    and _names {name: class})}."""
    p = Package(path)
    s = patch_script.walk(p)
    record = dict(level=path.stem, actors=dict(sorted(collections.Counter(s.actors.values()).items())),
                  listed=s.listed is not None, unread=s.unread, nested=s.nested, stray=s.stray)
    if not s.ops:
        record['script'] = None
        return record
    script = patch_script.Reader(p, s, table).take_apart()
    for c in script['changes']:
        c['_names'] = {n: s.actors.get(p.by_name.get(patch_script.LEVEL + '.' + n), '') for n in c['_names']}
        c['flow'] = c['_flow']
        c['siblings'] = c.get('_siblings', 1)
    script.update(whys=script['_whys'], unknown=script['_unknown'], events_read=script['_events'])
    record['script'] = script
    return record


def totals(records):
    """The counts over every level (the module's list)."""
    t = collections.Counter()
    by_reason, all_reasons = collections.Counter(), collections.Counter()
    whole_levels = collections.defaultdict(list)
    kinds, self_kinds, unknown, left, named, areas, tags = (collections.Counter(), collections.Counter(),
                                                            collections.defaultdict(set), collections.Counter(),
                                                            [], [], [])
    multi_entry, not_known, actions, flows = [], [], collections.Counter(), collections.defaultdict(list)
    siblings, no_volume = [], []
    for r in records:
        t['levels'] += 1
        s = r['script']
        if s is None:
            t['no script'] += 1
            continue
        t['scripts'] += 1
        if s['whole']:
            t['whole'] += 1
            by_reason[s['why']] += 1
            whole_levels[s['why']].append(r['level'])
            for w in s['whys']:
                all_reasons[w] += 1
        else:
            t['apart'] += 1
        if not s['changes'] and not s['whole']:
            t['apart with no change'] += 1
        for cls in s['unknown']:
            unknown[cls].add(r['level'])
        for item in s['left']:
            left[('reached ' if item['reached'] else 'unreached ') + item['class']] += 1
        for c in s['changes']:
            t['changes'] += 1
            t['changes in whole scripts' if s['whole'] else 'changes in scripts that come apart'] += 1
            t['changes ending a branch' if not c['next'] else 'changes with a next'] += 1
            t['changes merged from more'] += c['merged'] > 1
            actions[c['action']] += 1
            if c['names']:
                named.append('%s %s: %s' % (r['level'], c['id'], ', '.join(
                    '%s (%s)' % (n, c['_names'].get(n, '')) for n in c['names'])))
            if c['areas'] or any(sel.get('area') for sel in c['selects'] + c['uses']):
                areas.append('%s %s: %s' % (r['level'], c['id'], ', '.join(sorted(
                    set(c['areas']) | {sel['area'] for sel in c['selects'] + c['uses'] if sel.get('area')}))))
            if c['siblings'] > 1:
                siblings.append('%s %s (%d)' % (r['level'], c['id'], len(c['entry'])))
            elif len(c['entry']) > 1:
                multi_entry.append('%s %s' % (r['level'], c['id']))
            if not c['knownEnd']:
                not_known.append('%s %s' % (r['level'], c['id']))
            for why in c['flow']:
                flows[why].append('%s %s' % (r['level'], c['id']))
            for sel in c['selects'] + c['uses']:
                counter = self_kinds if sel.get('self') else kinds
                counter[str(sel['by']) + ('+volume' if 'area' in sel else '')] += 1
                if 'area' in sel and not sel['area']:
                    no_volume.append('%s %s %s' % (r['level'], c['id'], sel['op']))
                if sel['by'] == 'tag' or 'tag' in sel.get('fields', {}):
                    tags.append('%s %s: %s' % (r['level'], sel['op'], sel.get('value', sel.get('fields'))))
    return dict(counts=dict(t), whole_by_first_reason=dict(by_reason), whole_by_any_reason=dict(all_reasons),
                whole_levels={k: sorted(v) for k, v in whole_levels.items()},
                choosers=dict(kinds.most_common()), self_choosing_actions=dict(self_kinds.most_common()),
                actions=dict(actions.most_common()),
                unknown_classes={k: sorted(v) for k, v in unknown.items()}, left_by_class=dict(sorted(left.items())),
                changes_naming_level_actors=named, changes_using_level_volumes=areas, tag_choosers=tags,
                entries_of_several_outputs=multi_entry, sibling_changes_merged=siblings,
                volume_choosers_naming_no_volume=no_volume, changes_not_known_end=not_known,
                changes_by_flow_problem={k: len(v) for k, v in flows.items()},
                levels_by_flow_problem={k: sorted({x.split()[0] for x in v}) for k, v in flows.items()})


def line(r):
    """One level's line."""
    actors = ', '.join('%s %d' % (k, v) for k, v in sorted(r['actors'].items(), key=lambda kv: -kv[1]))
    s = r['script']
    if s is None:
        state = 'no script'
    else:
        ends = sum(not c['next'] for c in s['changes'])
        state = '%s; %d change%s (%d end a branch), %d left' % (
            'whole: ' + ', '.join(s['whys']) if s['whole'] else 'apart', len(s['changes']),
            '' if len(s['changes']) == 1 else 's', ends, len(s['left']))
    return '%-36s %s | %s' % (r['level'], state, actors)


def show(r):
    """One level in full."""
    print(line(r))
    s = r['script']
    if s is None:
        return
    print('event:', s['event'], 'enabled' if s['enabled'] else 'off', '| events:', json.dumps(s['events_read']))
    for c in patch_script.public(s['changes']):
        print('\n== %s (%s, %s)' % (c['id'], c['action'], c['words']))
        for key in ('values', 'selects', 'uses', 'names', 'areas', 'entry', 'next', 'ops', 'outside', 'comment',
                    'knownEnd', 'merged'):
            print('   %-9s %s' % (key, json.dumps(c[key])))
    print('\nleft:', json.dumps(s['left']))


def cut_census(files, table, scratch):
    """The cut's census (the module's --cut): {counts, failures: [{level, change, why}], levels: [{level, changes,
    cut, off}]}, every change of a script that comes apart cut alone and every script switched off in a copy written
    to `scratch` and read back."""
    paths.use('bake')
    import kismet_skip
    import lighting_records
    import package_grow
    scratch.mkdir(parents=True, exist_ok=True)
    dst = scratch / 'cut.upk'
    t, failures, levels = collections.Counter(), [], []

    def attempt(src, p, edits, level, change):
        try:
            g = package_grow.Grower(str(src))
            record = kismet_skip.skip(g, p, edits)
            g.write(str(dst))
            q = lighting_records.Package(dst)
            record = kismet_skip.verify(q, p, record)
            again = patch_script.read(q, table)
            gone = {c['id'] for c in (again or {}).get('changes') or []}
            if change and change in gone:
                raise ValueError('the copy read again still has the change')
            if again and again.get('why') == 'unread':
                raise ValueError('the copy read again does not read')
            return record
        except (ValueError, FormatError, OSError, struct.error, KeyError, IndexError) as error:
            failures.append(dict(level=level, change=change or 'script off', why=str(error)[:300]))
            return None
    for f in files:
        p = lighting_records.Package(f)
        s = patch_script.read(p, table)
        if s is None:
            continue
        row = dict(level=f.stem, changes=len(s['changes']), cut=0, off=False, whole=s['whole'])
        t['scripts'] += 1
        if s['events']:
            t['scripts off tried'] += 1
            row['off'] = attempt(f, p, dict(off=True, events=s['events']), f.stem, None) is not None
            t['scripts off passed'] += row['off']
        for c in s['changes']:
            kind = 'fork after' if len(c['next']) > 1 else 'next' if c['next'] else 'ends its branch'
            edits = dict(skip=[dict(id=c['id'], folds=[], entry=c['entry'], next=c['next'], ops=c['ops'])])
            if s['whole']:
                # (a change of a script read as one is switched with its script only, rule 4: cut alone here for the
                # count, its failures said apart; one with no one way in is not tried)
                t['whole-script changes'] += 1
                if not c['entry']:
                    t['whole-script changes with no way in'] += 1
                    continue
                t['whole-script changes tried'] += 1
                before = len(failures)
                done = attempt(f, p, edits, f.stem, c['id'])
                t['whole-script changes passed'] += done is not None
                for x in failures[before:]:
                    x['whole'] = s['why']
                continue
            t['changes tried'] += 1
            t['tried: ' + kind] += 1
            done = attempt(f, p, edits, f.stem, c['id'])
            if done is not None:
                row['cut'] += 1
                t['changes passed'] += 1
                t['passed: ' + kind] += 1
        levels.append(row)
        print('%-36s %s' % (f.stem, 'no change to cut' if s['whole'] else '%d of %d changes cut' % (row['cut'], row['changes']))
              + ('; script off' if row['off'] else '; script off FAILED' if s['events'] else ''))
    dst.unlink(missing_ok=True)
    return dict(counts=dict(t), failures=failures, levels=levels)


def main(argv=None):
    parser = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    parser.add_argument('folder', type=Path, help='the CookedPCConsole folder of a Long War install')
    parser.add_argument('--json', type=Path, help='write every record and the totals here')
    parser.add_argument('--level', help='print this level\'s changes in full')
    parser.add_argument('--proposed', action='store_true',
                        help='taken for the command lines of Part A, and does nothing: the reader\'s rule is the '
                             'proposed one')
    parser.add_argument('--cut', type=Path, help='the cut\'s census: copies written to this scratch folder')
    parser.add_argument('--skip', action='append', default=[], help='a level left out (a Build\'s copy in the folder)')
    args = parser.parse_args(argv)
    table = patch_script.load_actions()
    files = sorted(f for f in args.folder.glob('patch_*.upk') if f.stem.lower() not in {s.lower() for s in args.skip})
    if args.cut:
        if args.level:
            files = [f for f in files if f.stem.lower() == args.level.lower()]
        result = cut_census(files, table, args.cut)
        print()
        for x in result['failures']:
            print('%s %s %s: %s' % ('NOT ALONE (its script is read as one: %s)' % x['whole'] if x.get('whole') else 'FAILED',
                                    x['level'], x['change'], x['why']))
        print('levels: %d (%s left out)' % (len(files), ', '.join(args.skip) or 'none'))
        print('counts: %s' % json.dumps(result['counts']))
        if args.json:
            args.json.write_text(json.dumps(result, indent=1) + '\n', encoding='utf-8', newline='\n')
        return 1 if any(not x.get('whole') for x in result['failures']) else 0
    if args.level:
        files = [f for f in files if f.stem.lower() == args.level.lower()]
        if not files:
            parser.error('no %s.upk in %s' % (args.level, args.folder))
    records = []
    for f in files:
        try:
            records.append(read_level(f, table))
        except (FormatError, OSError, struct.error) as error:
            records.append(dict(level=f.stem, actors={}, script=None, unread=[('package', str(error))], nested=[]))
    if args.level:
        show(records[0])
    else:
        for r in records:
            print(line(r))
    summary = totals(records)
    if not args.level:
        print()
        for key, value in summary.items():
            if isinstance(value, list):
                print('%s (%d):' % (key, len(value)))
                for item in value:
                    print('   ' + item)
            else:
                print('%s: %s' % (key, json.dumps(value)))
    if args.json:
        args.json.write_text(json.dumps(dict(levels=patch_script.public(records), totals=summary), indent=1,
                                        default=str) + '\n', encoding='utf-8', newline='\n')


if __name__ == '__main__':
    main()
