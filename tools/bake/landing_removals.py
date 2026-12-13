"""The variant's own landings removed by the levels of the EXALT kinds it adds, and by no other level (KNOWN-BUGS.md
KB-72, findings register F-383).

With a data recovery or covert extraction added, the donor level's landing is the one that plays (F-328), so the
map's own landings and their grounded Skyrangers have to go as that level loads. The Build tags them with tags of the
editor's own, one a landing (stream_edits.landing_tag: the landing's group and `_MapWorkshopLanding`, so the game still
tells the landings apart and numbers them in the same order, F-96), which no level of the game removes. The variant's
copy of each donor level then gets a Remove Actor for each tag: a clone of the level's own removal of `deleteme`
("Delete fogged bodies", which its load event starts), with the landing's tag, chained straight behind it, so it runs
as the level loads and the level's own chain goes on as before. Every other mission level keeps the landings: a
council bomb, an assault and the terror levels remove `deleteme` as they load too, so the tag `deleteme` the Build
gave the landings before took the squad's landing from those missions as well.

  add(g, p, tags)        the package `p` (grown as `g`) with a Remove Actor for each of `tags`; the record
  verify(q, record)      the written copy `q` read back: each tag removed by an op of Main_Sequence that the
                         level's load event reaches, the level's own removal and what followed it still reached
"""
from pathlib import Path
import struct
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'viewer'))
sys.path.insert(0, str(HERE.parent / 'upk'))
import intro_chain  # noqa: E402
import native_lights  # noqa: E402
import patch_script  # noqa: E402
import props as legacy_props  # noqa: E402

# the removals a level's own may be: every EXALT level's (Portent's covert extraction removes EXT_deleteme instead)
TEMPLATE_TAGS = ('deleteme', 'ext_deleteme')
LOAD_EVENT = 'SeqEvent_LevelLoaded'
REMOVE = 'SeqAct_RemoveActor'
COMMENT = "Remove the variant's own landing (XCOM Map Workshop)"


def _tag(op):
    value = (op.props.get('tag') or {}).get('value')
    return str(value) if value not in (None, 'None') else None


def _reached(script, starts):
    """The ops of `script` (patch_script.walk's) the ops `starts` lead to through their output links, `starts` too."""
    seen, todo = set(starts), list(starts)
    while todo:
        op = script.ops.get(todo.pop())
        for targets in op.outputs if op else ():
            for _, target, _ in targets:
                if target in script.ops and target not in seen:
                    seen.add(target)
                    todo.append(target)
    return seen


def _loaded(script):
    """The ops the level's load events reach."""
    return _reached(script, [i for i, op in script.ops.items() if op.cls == LOAD_EVENT])


def template_of(p):
    """The level's own Remove Actor of `deleteme` (else of `EXT_deleteme`) in Main_Sequence that its load event
    reaches: (export, its output links [(link, target, input)] of output 0). ValueError naming the level where it has
    none: a level that removes nothing as it loads would keep the map's landings beside its own."""
    script = patch_script.walk(p)
    reached = _loaded(script)
    for want in TEMPLATE_TAGS:
        found = sorted(i for i in reached
                       if script.ops[i].cls == REMOVE and (_tag(script.ops[i]) or '').lower() == want)
        if found:
            return found[0], list(script.ops[found[0]].outputs[0]) if script.ops[found[0]].outputs else []
    raise ValueError('%s: no Remove Actor of deleteme runs as the level loads, so the variant\'s own landings '
                     'can\'t be removed with it' % Path(p.path).stem)


def add(g, p, tags):
    """A Remove Actor for each of `tags` (distinct, in order) in the copy grown as `g` from the level `p`: clones of
    its own removal of deleteme (template_of), each removing one tag, chained behind it (its Out to the first, each
    to the next, the last's Out the template's as it was). Returns the record: {template, follows: [export], removals:
    [{tag, export}]}."""
    tags = list(dict.fromkeys(tags))
    if not tags:
        return None
    template, follows = template_of(p)
    seq = p.exports[template - 1]['outer']
    graph = intro_chain.Graph(g, p, seq)
    made = []
    for tag in tags:
        def change(data, start, tag=tag):
            # (the name as native_spawns.retag writes the landings' tag: its whole text, number 0)
            data = native_lights.set_property(graph.walker, g, data, start, 'Tag', 'NameProperty', None,
                                              struct.pack('<ii', g.name(tag), 0))
            return native_lights.set_property(graph.walker, g, data, start, 'ObjComment', 'StrProperty', None,
                                              intro_chain.fstring(COMMENT))
        made.append(graph.clone(template, change))
    # each clone's Out to the next; the last keeps the template's links, which its data was cloned with
    for i, nxt in zip(made, made[1:]):
        data = bytearray(g.export_data(i))
        start = _start(p, template)
        g.relocate(i, bytes(graph.links_of(data, start, 0, [(nxt, 0)])))
    data = bytearray(g.export_data(template))
    g.relocate(template, bytes(graph.links_of(data, _start(p, template), 0, [(made[0], 0)])))
    graph.list_new()
    return dict(template=template, follows=sorted({t for _, t, _ in follows}),
                removals=[dict(tag=t, export=i) for t, i in zip(tags, made)])


def _start(p, i):
    """Where export `i`'s tagged properties start in its data (a clone's are its template's: same flags)."""
    e = p.exports[i - 1]
    return legacy_props.props_start(p.data, e, p.names) - e['off']


def verify(q, record):
    """The written copy `q` read back against add's record: each tag removed by an op the level's load events reach,
    the template still reached and what followed it too. ValueError otherwise; returns the record with each removal's
    op name."""
    if not record:
        return record
    script = patch_script.walk(q)
    reached = _loaded(script)
    by_export = {r['export']: r for r in record['removals']}
    for export, row in by_export.items():
        op = script.ops.get(export)
        if op is None or op.cls != REMOVE or _tag(op) != row['tag']:
            raise ValueError("the copy's export %d is no Remove Actor of %s" % (export, row['tag']))
        if export not in reached:
            raise ValueError("the copy's removal of %s (%s) doesn't run as the level loads" % (row['tag'], op.short))
        row['op'] = op.short
    lost = [t for t in [record['template']] + record['follows'] if t not in reached]
    if lost:
        raise ValueError("the copy's load no longer reaches %s" % ', '.join(q.name(t) for t in lost))
    return record


def chain_tags(q):
    """The tags the level's load events remove by Remove Actor, in no order: what a written copy removes (for a
    test and the Build's report)."""
    script = patch_script.walk(q)
    return sorted({_tag(script.ops[i]) for i in _loaded(script) if script.ops[i].cls == REMOVE and _tag(script.ops[i])})
