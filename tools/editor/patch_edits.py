"""Long War's patch levels switched off, their scripts and their scripts' changes switched off, and their parts moved,
deleted and sized in a project (the patch levels plan, private/plans/todo/patch-levels-plan.md, Parts D and E), for the
compiler.

A patch level (a `patch_*` package a record of the map streams, the export's streams[<level>] of kind `lwr`) has parts:
its pieces (a hidden cover block, a visible piece), its ladders, its rework areas (its XComRebuildWorldDataVolumes,
drawn as the cube the battle reworks) and its working lights, which light nothing in the game (F-372) and are no part
to edit (decision D10); and at most one script, taken apart into changes by the export (streams[<level>].script:
tools/viewer/patch_script.py, research/editor-contracts.md section 21). The project says what it does to them:
- `patches` (schema 19): {level: {off?, script?, skip?}}, the levels it switches (patches_mark). A level off is
  streamed by none of the variant's records (the spec's `dropStreams`; rule 5: everything of it goes, and the
  project's edits of it are kept and left out, a note `patch-off`). Clear map's pieces or patch levels' part
  (mission_edits.drop_patches, `dropPatches`) switches every level off and wins (rule 6). `script: false` switches the
  level's script off (every event it runs from, the export's `events`), `skip` the changes it names (script_mark); a
  change the export lacks, or one of a script read as one (rule 4: switched with the script only), is left out with a
  note. Both are the spec's `streamScripts` ({level: {off: true, events} | {skip: [edit]}}), each skipped change's
  edit worked out here from the export (fold: two that follow each other on a branch are one edit), so the copy tool
  (tools/bake/kismet_skip.py) applies plain edits;
- overrides whose target is {package: <level>, level: "stream", actor} (override): a piece or ladder moved
  (`location`, `rotation`: set in place in the variant's copy of the level, as a mission object is: the spec's
  `streamMoves` with kind `patch`) or deleted (`deleted`: its slot emptied, `streamHides`); a rework area given its
  centre and reach (`area`: {centre, radius}, the spec's `streamAreas`: tools/bake/stream_copy.py --areas) or deleted.
  An actor that is none of the level's parts (a light among them) is an error, `stream-actor`, in the patch's words;
  a size (`sizeBy`) is refused (a patch's piece keeps its size: decision D7).

The model's rules (the plan's section 4):
- rule 1 and 2 (needs): a change whose ops name a part the project deletes (its `names`), or whose chooser names an
  area it deletes (its `areas`), goes with it: a note `patch-needs`, and the change cut out of the level's copy with
  the project's own skips (script_mark). Where every part it would act for and no longer finds is one the project
  deletes and its `names` hold others it keeps, it keeps running for those instead and does nothing for the deleted
  ones (as played, EXP-141: a note `patch-needs-kept`); where a deleted area cuts it with kept parts, it no longer runs
  for them either, a warning `patch-needs-kept` (kept_words);
- rule 3 (area_needed): a kept piece of a level that some area of a streamed level covered as the export reads them,
  and that the project's areas as it has them cover no more, is warned of (`patch-area-needed`), with its tiles: the
  battle no longer reworks them, so what the piece gives counts there no more. (A change's targets, which only the
  page's chooser matching finds, are said on the page.)
- rule 7: the helpers the compiler takes out by itself (a ladder's, a cover block's: Compiler.hide_helpers,
  hide_cover_helpers) are left where the project has a record of its own for them (owned): a note says the part
  stays where it was put.
A part moved off the map's tile grid is warned of (`patch-part-off-map`): the game gives it no tile.

A PatchEdits works for one Compiler: it reads the export and the document from it, and says what it finds through its
error, warn, note and leave_out, so the report is the compiler's. What it shares with the compiler (short, finite,
tidy, tile_corner) it takes from compiler_tables, so it never imports the compiler.
"""
import json
import math

# (compiler_tables puts tools/viewer on the path, for cover_helpers and projects)
from compiler_tables import EPS_LOCATION, STOREY, TILE, finite, game_round, short, tidy, tile_corner
import cover_helpers
import projects

AREA_CLASS = 'XComRebuildWorldDataVolume'
LADDER_CLASS = 'XComLadder'
TILES_SAID = 6          # the tiles a warning names, the first of them


def joined(names):
    names = list(names)
    return ', '.join(names[:-1]) + ' and ' + names[-1] if len(names) > 1 else (names[0] if names else '')


def kept_words(change, kept, running=False):
    """What the game does with the kept parts a change names (patch-needs-kept), by its words key: cut (`running`
    False), ': in the game XComLevelActor_1 stays when the piece the change ties it to is destroyed'; still running,
    ': in the game XComLevelActor_1 goes when ...'; or '' where the key says nothing more (the page's twin:
    patch_rules.js keptWords)."""
    one, trigger = len(kept) == 1, 'destroyed' if (change.get('values') or {}).get('EventTrigger') == 'Destroyed' else 'damaged'
    them = 'it' if one else 'them'
    if running:
        what = {'destroy-with': '%s %s when the piece the change ties %s to is %s' % (joined(kept), 'goes' if one else 'go', them, trigger),
                'hide-with': '%s %s out of sight when the piece the change ties %s to is %s' % (joined(kept), 'goes' if one else 'go', them, trigger),
                'attach-child': '%s still %s with the piece the change fixes %s to' % (joined(kept), 'breaks' if one else 'break', them)
                }.get(change.get('words'))
    else:
        what = {'destroy-with': '%s %s when the piece the change ties %s to is %s' % (joined(kept), 'stays' if one else 'stay', them, trigger),
                'hide-with': '%s %s in sight when the piece the change ties %s to is %s' % (joined(kept), 'stays' if one else 'stay', them, trigger),
                'attach-child': '%s no longer %s with the piece the change fixes %s to' % (joined(kept), 'breaks' if one else 'break', them)
                }.get(change.get('words'))
    return ': in the game %s' % what if what else ''


def fold(changes, skipped):
    """The copy tool's edits that cut the changes `skipped` (ids) of a script whose changes the export reads as
    `changes` (its records: id, entry [{from, output, link, to}], next [{op, input}], ops): [{id, folds, entry, next,
    ops}], by id. Each skipped change is cut by pointing the links into it at what comes after it; where what comes
    after it is the way into another skipped change (that one's entry leads from one of this one's ops to one of its
    next), that one's next is taken in its place, and so on along the branch (two in a row, or a fork whose branches
    are skipped too), and that one goes with this one's edit (`folds`, its ops among `ops`): its own links lie in ops
    the cut leaves unreached, and a cut of them alone would leave it running (the entry `from` of the second is an op
    of the first). A skipped change entered only from another skipped change is folded into that one; any other is an
    edit of its own. `next` keeps the export's order, each op and input once. ValueError for a loop of changes that
    lead into each other, which the export's rule never reads apart."""
    by_id = {c['id']: c for c in changes}
    cut = [by_id[i] for i in sorted(set(skipped)) if i in by_id]
    owner = {o: c['id'] for c in cut for o in c.get('ops') or []}
    entered = {(e['from'], e.get('to')): c['id'] for c in cut for e in c.get('entry') or []}

    def ahead(c, seen):
        """(c's next as folded, the ids folded in)"""
        out, folded = [], []
        for n in c.get('next') or []:
            d = next((entered[(o, n['op'])] for o in c.get('ops') or [] if (o, n['op']) in entered), None)
            if d is None or d == c['id']:
                out.append((n['op'], n['input']))
                continue
            if d in seen:
                raise ValueError('the changes %s lead into each other' % ', '.join(sorted(seen | {d})))
            if d in folded:
                continue
            more, inner = ahead(by_id[d], seen | {d})
            out += more
            folded += [d] + inner
        return list(dict.fromkeys(out)), folded

    def inside(c):
        froms = {owner.get(e['from']) for e in c.get('entry') or []}
        return len(froms) == 1 and None not in froms and c['id'] not in froms
    heads = [c for c in cut if not inside(c)]
    edits, taken = [], set()
    for c in heads + [c for c in cut if inside(c)]:
        if c['id'] in taken:
            continue
        nexts, folded = ahead(c, {c['id']})
        taken |= {c['id'], *folded}
        ops = list(c.get('ops') or []) + [o for d in folded for o in by_id[d].get('ops') or []]
        edits.append(dict(id=c['id'], folds=folded,
                          entry=[{k: e.get(k) for k in ('from', 'output', 'link', 'to')} for e in c.get('entry') or []],
                          next=[dict(op=op, input=way) for op, way in nexts], ops=list(dict.fromkeys(ops))))
    return sorted(edits, key=lambda e: e['id'])


class PatchEdits:
    def __init__(self, c):
        self.c = c
        self.off = set()            # the levels the project switches off (patches[level].off)
        self.carried = {}           # {level: its record of `patches`} as the project has it (off, script, skip)
        self.owned = {}             # {(level, short name): 'moved', 'deleted' or 'area'}: the project's own records
        self.areas = {}             # {level: {short name: {centre, radius}}}: areas the project places and sizes
        self.areas_gone = {}        # {level: set(short names)}: areas the project deletes
        self.parts_gone = {}        # {level: set(short names)}: pieces and ladders the project deletes
        self.parts_moved = {}       # {level: {short name: (location, rotation)}}
        self.needed = {}            # {level: [change id]}: changes that go with a part (rules 1 and 2)
        self.scripts = {}           # {level: {off, events} | {skip: [edit]}}: the spec's streamScripts (script_mark)
        self.cut = {}               # {level: [change id]}: every change cut, the project's own and rules 1 and 2's
        self.left_off = {}          # {level: [where]}: edits of a level that is off, left out (rule 5)

    # ---------------------------------------------------------------- the export's levels
    def levels(self):
        """{level: its export entry} for Long War's patch levels the export streams (kind `lwr`)."""
        return {k: v for k, v in sorted((self.c.scene.get('streams') or {}).items())
                if isinstance(v, dict) and v.get('kind') == 'lwr'}

    def owns(self, target):
        """Whether an override's target names one of the export's Long War patch levels (`level: "stream"`): this
        family's, before any other's (a patch light is no light of the map: D10)."""
        return (isinstance(target, dict) and target.get('level') == 'stream' and isinstance(target.get('package'), str)
                and target['package'] in self.levels())

    def level_off(self, level):
        """Whether the variant's records stream `level` no more: every patch level with the map's pieces or its patch
        levels' part cleared (rule 6), else a level the project switches off (rule 5)."""
        return bool(self.c.mission_edits.drop_patches) or level in self.off

    def dropped(self):
        """The levels the records leave out by name (the spec's dropStreams): those the project switches off, unless
        every patch level is dropped (dropPatches wins)."""
        return [] if self.c.mission_edits.drop_patches else sorted(self.off & set(self.levels()))

    # ---------------------------------------------------------------- the project's switches
    def patches_mark(self):
        """The project's `patches` (schema 19) read against the export's levels: a level the export streams none of is
        left out with a note (patch-unknown); a record of another shape is left out (patch-shape, projects.patch_problem).
        Sets self.off and self.carried, and indexes the project's own records of the levels' parts (owned), which the
        helpers that go by themselves leave alone (rule 7)."""
        value = self.c.doc.get('patches')
        levels = self.levels()
        if value is not None and not isinstance(value, dict):
            self.c.leave_out('patch-shape', '"patches" must be Long War\'s patch levels the project switches, each {off, '
                             'script, skip}: it is left out, and every level is streamed as the map has it', record='patches')
            value = None
        for level, rec in sorted((value or {}).items()):
            problem = projects.patch_problem(level, rec)
            if problem:
                self.c.leave_out('patch-shape', '%s: it is left out, and the level is streamed as the map has it' % problem,
                                 record='patches', level=str(level))
                continue
            if level not in levels:
                self.c.note('patch-unknown', 'The project switches %s, which no record of %s streams in the export: it is '
                            'left out' % (level, self.c.map), record='patches', level=level)
                continue
            self.carried[level] = dict(rec)
            if rec.get('off') is True:
                self.off.add(level)
        for rec in self.c.doc.get('overrides') or []:
            target = rec.get('target') if isinstance(rec, dict) else None
            if not self.owns(target) or not isinstance(target.get('actor'), str):
                continue
            key = (target['package'], short(target['actor']))
            self.owned[key] = 'deleted' if rec.get('deleted') is True else 'area' if 'area' in rec else 'moved'
        if self.off and not self.c.mission_edits.drop_patches:
            names = sorted(self.off & set(levels))
            self.c.note('patch-level-off', 'The variant streams %s no more: %s parts, script and rework areas go, and the '
                        'map\'s pieces stand as the original made them there' % (
                            joined(names), 'its' if len(names) == 1 else 'their'), streams=names)

    def owned_by_project(self, level, name):
        """The project's own record of a part ('moved', 'deleted', 'area') or None: a helper the compiler would take out
        by itself is left to it (rule 7)."""
        return self.owned.get((level, short(name)))

    # ---------------------------------------------------------------- a part's record
    def part_of(self, info, actor):
        """(kind, its export rows) of an actor of a level: 'piece', 'ladder', 'area' or 'light'; (None, []) for none."""
        rows = [o for o in info.get('objects') or [] if o.get('actor') == actor]
        if rows:
            return ('ladder' if rows[0].get('actorClass') == LADDER_CLASS else 'piece'), rows
        sphere = next((s for s in info.get('rebuildSpheres') or [] if s.get('actor') == actor), None)
        if sphere is not None:
            return 'area', [sphere]
        if any(l.get('actor') == actor for l in info.get('lights') or []):
            return 'light', []
        return None, []

    def override(self, target, rec, where):
        """One override of a patch level's actor (owns): a piece or ladder moved or deleted, a rework area placed and
        sized or deleted. An edit of a level that is off is kept and left out (rule 5: a note per level, finish)."""
        level, actor = target['package'], target.get('actor')
        info = self.levels()[level]
        name = short(str(actor))
        if 'sizeBy' in rec:
            self.c.error('size-kind', '%s is a part of Long War\'s %s, which keeps its own size: it is never sized (its '
                         'script sets its ladders\' size as the map loads, and a block\'s size is its mesh\'s)'
                         % (name, level), stream=level, **where)
            return
        kind, rows = self.part_of(info, actor)
        if kind is None:
            self.c.error('stream-actor', '%s is none of the parts of Long War\'s %s (its pieces, ladders and rework areas): '
                         'only those are edited in a patch level' % (name, level), stream=level, **where)
            return
        if kind == 'light':
            self.c.error('stream-actor', '%s is a working light of Long War\'s %s: it lights nothing in the game, so it is '
                         'not edited (F-372)' % (name, level), stream=level, **where)
            return
        if self.level_off(level):
            self.left_off.setdefault(level, []).append(where)
            return
        if kind == 'area':
            self.area_override(level, rows[0], name, rec, where)
            return
        if 'area' in rec:
            self.c.error('malformed', '%s is a %s of %s, not a rework area: it has no area' % (name, kind, level),
                         stream=level, **where)
            return
        for f in sorted(set(rec) - {'target', 'location', 'rotation', 'deleted'}):
            self.c.note('unknown-field', 'field %r is not part of an edit of a patch level\'s part and is ignored' % f, **where)
        src = rows[0]
        if rec.get('deleted') is True:
            self.parts_gone.setdefault(level, set()).add(name)
            self.c.stream_hides.setdefault(level, set()).add(name)
            self.c.entities.append(dict(kind='delete', target=actor, op='patch', stream=level, actorClass=src.get('actorClass')))
            return
        location, rotation = rec.get('location', src.get('location')), rec.get('rotation', src.get('rotation'))
        if 'location' not in rec and 'rotation' not in rec:
            self.c.error('malformed', 'an edit of a patch level\'s part is either deleted or gives a location and rotation',
                         stream=level, **where)
            return
        if not (finite(location, 3) and isinstance(rotation, list) and len(rotation) == 3
                and all(isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v) for v in rotation)):
            self.c.error('malformed', 'a patch level\'s part moved needs a location of three numbers and a rotation of three '
                         'numbers', stream=level, **where)
            return
        location, rotation = [tidy(float(v)) for v in location], [game_round(v) for v in rotation]
        old_loc, old_rot = list(src.get('location') or [0, 0, 0]), [int(v) for v in src.get('rotation') or [0, 0, 0]]
        if all(abs(a - b) < EPS_LOCATION for a, b in zip(location, old_loc)) and rotation == old_rot:
            self.c.note('unchanged', '%s of %s is at its own place; nothing to build for it' % (name, level), **where)
            return
        self.parts_moved.setdefault(level, {})[name] = (location, rotation)
        self.c.stream_moves.setdefault(level, []).append(dict(
            actor=name, location=location, rotation=rotation, old=dict(location=old_loc, rotation=old_rot),
            kind='patch', group=None))
        self.c.entities.append(dict(kind='move', target=actor, op='patch', stream=level, actorClass=src.get('actorClass')))
        self.off_map(level, name, rows, location, rotation, where)

    def area_override(self, level, sphere, name, rec, where):
        """A rework area deleted (its slot emptied) or given its centre and reach as the project has it (the spec's
        streamAreas)."""
        if rec.get('deleted') is True:
            if 'area' in rec:
                self.c.error('malformed', '%s of %s is deleted and given an area: it is either' % (name, level),
                             stream=level, **where)
                return
            self.areas_gone.setdefault(level, set()).add(name)
            self.c.stream_hides.setdefault(level, set()).add(name)
            self.c.entities.append(dict(kind='delete', target=sphere['actor'], op='patch', stream=level, actorClass=AREA_CLASS))
            return
        if 'area' not in rec or set(rec) - {'target', 'area'}:
            self.c.error('malformed', '%s is a rework area of %s: it is placed and sized by its area {centre, radius} alone, '
                         'never by a pose' % (name, level), stream=level, **where)
            return
        if not projects.valid_area(rec['area']):
            self.c.error('malformed', '%s of %s: its area must be {centre: three numbers, radius: a number over 0 and at '
                         'most %d} (%s)' % (name, level, projects.AREA_RADIUS_MAX, json.dumps(rec['area'])[:80]),
                         stream=level, **where)
            return
        centre, radius = [tidy(float(v)) for v in rec['area']['centre']], tidy(float(rec['area']['radius']))
        if all(abs(a - b) < EPS_LOCATION for a, b in zip(centre, sphere['centre'])) and abs(radius - sphere['radius']) < 1e-3:
            self.c.note('unchanged', '%s of %s keeps its own place and reach; nothing to build for it' % (name, level), **where)
            return
        self.areas.setdefault(level, {})[name] = dict(centre=centre, radius=radius)
        self.c.entities.append(dict(kind='move', target=sphere['actor'], op='patch', stream=level, actorClass=AREA_CLASS,
                                    area=dict(centre=centre, radius=radius)))

    def off_map(self, level, name, rows, location, rotation, where):
        """A warning for a part moved off the map's tile grid: the game gives it no tile."""
        grid = self.c.scene.get('tileGrid') or {}
        corner, dims = tile_corner(grid), grid.get('dimensions')
        if not corner or not dims:
            return
        boxes = [b for b in (cover_helpers.box_of(dict(o, location=location, rotation=rotation), self.c.meshes) for o in rows) if b]
        x, y = ((boxes[0][0] + boxes[0][1]) / 2, (boxes[0][2] + boxes[0][3]) / 2) if boxes else location[:2]
        if not (corner[0] <= x <= corner[0] + TILE * dims[0] and corner[1] <= y <= corner[1] + TILE * dims[1]):
            self.c.warn('patch-part-off-map', '%s of %s is moved off the map\'s tile grid: the game gives it no tile there, '
                        'so it blocks nothing and gives no cover' % (name, level), stream=level, actor=name, **where)

    # ---------------------------------------------------------------- the rules, once every record is read
    def finish(self):
        """After the overrides and the helpers that go by themselves: the edits of levels that are off noted (rule 5),
        the changes that go with a part (rules 1 and 2), the scripts and changes switched off, and the kept pieces no
        area reworks now (rule 3)."""
        for level, wheres in sorted(self.left_off.items()):
            self.c.note('patch-off', '%s %s of Long War\'s %s %s kept and left out: the variant streams the level no more%s'
                        % (len(wheres), 'edit' if len(wheres) == 1 else 'edits', level, 'is' if len(wheres) == 1 else 'are',
                           ' (the map\'s pieces or patch levels are cleared)' if self.c.mission_edits.drop_patches else ''),
                        stream=level, records=[w.get('record') for w in wheres])
        self.needs()
        self.script_mark()
        self.area_needed()

    def script_mark(self):
        """The scripts and changes of the levels that are on, switched off as the project's `patches` and rules 1 and 2
        say (the spec's streamScripts): a script off is every event it runs from off (the export's `events`); a change
        off, with those that go with a part, is cut by the edits fold works out. What the project switches that the
        export lacks, a level with no script among it, is left out with a note (patch-unknown), and so is a change of a
        script read as one (patch-whole: rule 4, switched with its script only)."""
        for level, info in self.levels().items():
            if self.level_off(level):
                continue
            own, script = self.carried.get(level) or {}, info.get('script') or None
            if own.get('script') is False:
                if not script or not script.get('events'):
                    self.c.note('patch-unknown', 'The project switches off %s\'s script, which %s: nothing to switch off'
                                % (level, 'the export reads none of' if not script else 'runs from no event'),
                                record='patches', level=level)
                    continue
                self.scripts[level] = dict(off=True, events=list(script['events']))
                self.c.note('patch-script-off', 'The variant runs none of %s\'s script: %s switched off in the level\'s '
                            'copy, its parts kept' % (level, 'its event is' if len(script['events']) == 1 else
                                                      'its %d events are' % len(script['events'])), stream=level)
                continue
            known = {c['id'] for c in (script or {}).get('changes') or []}
            wanted = list(own.get('skip') or [])
            if wanted and script and script.get('whole'):
                self.c.note('patch-whole', '%s\'s script is read as one change (%s): it is switched on or off whole, so the '
                            'project\'s %s of %s %s left out' % (level, script.get('why') or 'flow', 'switch' if len(wanted) == 1
                                                                  else 'switches', joined(wanted), 'is' if len(wanted) == 1 else 'are'),
                            record='patches', level=level, changes=wanted)
                wanted = []
            ids = []
            for cid in wanted:
                if cid not in known:
                    self.c.note('patch-unknown', 'The project switches off %s of %s\'s script, a change the export lacks: it '
                                'is left out' % (cid, level), record='patches', level=level, change=cid)
                    continue
                ids.append(cid)
            if ids:
                self.c.note('patch-change-off', 'The variant runs %s\'s script without %s (%s): %s cut out of the level\'s '
                            'copy, the rest of the script left to run' % (level, 'a change' if len(ids) == 1 else '%d changes' % len(ids),
                                                                         joined(ids), 'its steps are' if len(ids) == 1 else 'their steps are'),
                            stream=level, changes=ids)
            ids += [cid for cid in self.needed.get(level) or [] if cid not in ids]
            if not ids:
                continue
            try:
                self.scripts[level] = dict(skip=fold(script['changes'], ids))
            except ValueError as error:
                self.c.error('patch-script', '%s\'s changes %s can\'t be cut: %s' % (level, joined(ids), error), stream=level)
                continue
            self.cut[level] = sorted(ids)

    def needs(self):
        """Rules 1 and 2: each change of a level that is on whose ops name a part the project deletes, or whose chooser
        names an area it deletes, goes with it (a note, and a change cut: script_mark), but one whose losses are all
        parts the project deletes and that names others it keeps runs on for those (a note `patch-needs-kept`): as played
        (EXP-141), with one of patch_bar's dumpster blocks deleted, the other block went with its dumpster and the deleted
        one's dumpster destroyed brought no warning (cut whole, EXP-137, the other block outlived its dumpster). One cut
        by a deleted area no longer runs for the parts of the level its ops name that the project keeps: a warning
        (`patch-needs-kept`)."""
        for level, info in self.levels().items():
            if self.level_off(level):
                continue
            gone, areas = self.parts_gone.get(level) or set(), self.areas_gone.get(level) or set()
            script = info.get('script') or {}
            own = self.carried.get(level) or {}
            if not (gone or areas) or not script or script.get('whole') or own.get('script') is False:
                continue
            # (the level's parts the project keeps: none it or the compiler takes out of the level's copy)
            kept_parts = {short(str(o.get('actor'))) for o in info.get('objects') or []} - (self.c.stream_hides.get(level) or set())
            for change in script.get('changes') or []:
                if change.get('id') in (own.get('skip') or []):
                    continue
                named = sorted(gone & set(change.get('names') or []))
                filters = sorted(areas & set(change.get('areas') or []))
                if not (named or filters):
                    continue
                kept = sorted(n for n in {short(str(n)) for n in change.get('names') or []} if n in kept_parts)
                if kept and not filters:
                    # (rule 1 as played, EXP-141, F-376) every part it would act for and no longer finds is one the
                    # project deletes, and it has others: the change stays and runs for them; for a deleted one it does
                    # nothing (the game destroyed the copy's unplaced block with no warning)
                    self.c.note('patch-needs-kept', '%s\'s change %s (%s) keeps running for %s, which the project keeps%s. '
                                'For %s, which the project deletes, it does nothing' % (
                                    level, change['id'], change.get('action') or 'a change', joined(kept),
                                    kept_words(change, kept, running=True), joined(named)),
                                stream=level, change=change['id'], parts=kept, gone=named, areas=[])
                    continue
                self.needed.setdefault(level, []).append(change['id'])
                what = '; '.join(x for x in (
                    ('it acts on %s, which the project deletes' % joined(named)) if named else '',
                    ('it chooses what it acts on by %s, which the project deletes' % joined(filters)) if filters else '') if x)
                self.c.note('patch-needs', '%s\'s change %s (%s) goes with what it needs: %s. Its steps are cut out of the '
                            'level\'s copy' % (level, change['id'], change.get('action') or 'a change', what),
                            stream=level, change=change['id'], parts=named, areas=filters)
                if kept:
                    self.c.warn('patch-needs-kept', '%s\'s change %s (%s), cut whole with %s, which the project deletes, no '
                                'longer runs for %s either, which the project keeps%s. Delete %s too, or reset %s to bring '
                                'the change back' % (level, change['id'], change.get('action') or 'a change', joined(named + filters),
                                                     joined(kept), kept_words(change, kept), joined(kept), joined(named + filters)),
                                stream=level, change=change['id'], parts=kept, gone=named, areas=filters)

    def spheres(self, exported):
        """[(level, short name, centre, radius)] of the patch levels' areas that are on: as the export reads them
        (`exported`), else as the project has them (moved, sized, deleted)."""
        out = []
        for level, info in self.levels().items():
            if self.level_off(level):
                continue
            for s in info.get('rebuildSpheres') or []:
                name = short(str(s.get('actor')))
                if not exported and name in (self.areas_gone.get(level) or set()):
                    continue
                now = None if exported else (self.areas.get(level) or {}).get(name)
                out.append((level, name, list(now['centre'] if now else s['centre']), float(now['radius'] if now else s['radius'])))
        return out

    def area_needed(self):
        """Rule 3: a kept piece of a level that is on (not moved, deleted or taken out by the compiler), which an area of a
        level streamed covered as exported and no area covers as the project has them: warned of with its tiles."""
        if not any(self.areas.values()) and not any(self.areas_gone.values()):
            return
        before, after = self.spheres(True), self.spheres(False)
        missions = [(s['centre'], s['radius']) for k, v in (self.c.scene.get('streams') or {}).items()
                    if isinstance(v, dict) and v.get('kind') == 'mission' for s in v.get('rebuildSpheres') or []]
        corner = tile_corner(self.c.scene.get('tileGrid') or {})

        def covers(box, spheres):
            return any(all(c[k] - r <= box[2 * k] + 1 and box[2 * k + 1] - 1 <= c[k] + r for k in range(2)) for c, r in spheres)
        for level, info in self.levels().items():
            if self.level_off(level):
                continue
            hidden = self.c.stream_hides.get(level) or set()
            moved = self.parts_moved.get(level) or {}
            seen, lost = set(), []
            for o in info.get('objects') or []:
                name = short(str(o.get('actor')))
                if name in seen or name in hidden or name in moved or o.get('actorClass') == LADDER_CLASS:
                    continue
                seen.add(name)
                box = cover_helpers.box_of(o, self.c.meshes)
                if box is None or not covers(box, [(c, r) for _, _, c, r in before] + missions) \
                        or covers(box, [(c, r) for _, _, c, r in after] + missions):
                    continue
                lost.append((name, box))
            if not lost:
                continue
            tiles = []
            for _, box in lost:
                tiles += self.tiles_under(box, corner)
            tiles = sorted(set(tiles))
            names = [n for n, _ in lost]
            self.c.warn('patch-area-needed', '%s of Long War\'s %s %s on %s no rework area covers now (%s%s): the battle no '
                        'longer works %s out as it starts, so what %s gives counts there no more' % (
                            joined(names), level, 'stands' if len(names) == 1 else 'stand',
                            'a tile' if len(tiles) == 1 else '%d tiles' % len(tiles),
                            ', '.join('(%d, %d, %d)' % t for t in tiles[:TILES_SAID]), ', ...' if len(tiles) > TILES_SAID else '',
                            'it' if len(tiles) == 1 else 'them', 'it' if len(names) == 1 else 'each'),
                        stream=level, parts=names, tiles=[list(t) for t in tiles])

    @staticmethod
    def tiles_under(box, corner):
        """The tiles a box [x0, x1, y0, y1, z0, z1] stands on, counted from the game's tile corner (its foot's level)."""
        if not corner:
            return []
        lo = [int(math.floor((box[2 * k] + 1 - corner[k]) / TILE)) for k in range(2)]
        hi = [int(math.floor((box[2 * k + 1] - 1 - corner[k]) / TILE)) for k in range(2)]
        z = int(math.floor((box[4] + 1 - corner[2]) / STOREY))
        return [(x, y, z) for x in range(lo[0], hi[0] + 1) for y in range(lo[1], hi[1] + 1)]

    # ---------------------------------------------------------------- the areas as the project has them
    def area_now(self, level, name):
        """(centre, radius) of a patch level's area as the project has it, None where it deletes the area or its level
        is off; the export's where the project leaves it (diagonal_edits.rework_areas, the page's reworkAreas)."""
        if self.level_off(level) or name in (self.areas_gone.get(level) or set()):
            return None
        now = (self.areas.get(level) or {}).get(name)
        if now:
            return list(now['centre']), now['radius']
        s = next((s for s in (self.levels().get(level) or {}).get('rebuildSpheres') or [] if short(str(s.get('actor'))) == name), None)
        return (list(s['centre']), s['radius']) if s else None

    # ---------------------------------------------------------------- the spec and the report
    def spec(self):
        """The spec's lanes: streamAreas ({level: [{actor, centre, radius}]}), streamScripts ({level: {off: true,
        events: [path]} | {skip: [{id, folds, entry: [{from, output, link, to}], next: [{op, input}], ops}]}}: a script
        off, the changes cut; script_mark) and dropStreams ([level]), each only where it holds something. The moves and
        hides of a level that is off are kept out by Compiler.spec."""
        out = {}
        areas = {k: [dict(actor=n, **v) for n, v in sorted(a.items())] for k, a in sorted(self.areas.items())
                 if a and not self.level_off(k)}
        if areas:
            out['streamAreas'] = areas
        scripts = {k: v for k, v in sorted(self.scripts.items()) if not self.level_off(k)}
        if scripts:
            out['streamScripts'] = scripts
        if self.dropped():
            out['dropStreams'] = self.dropped()
        return out

    def report(self):
        """The report's `patches`: the levels off, the parts moved and deleted and the areas placed or deleted, the
        scripts switched off and the changes cut (skips: the project's own and those that go with a part; needs: the
        latter), the project's switches of the levels that are on as it has them (switched); None for a project that
        edits no patch level."""
        if not (self.off or self.carried or self.owned):
            return None
        return dict(off=sorted(self.off), dropped=self.dropped(),
                    moved={k: sorted(v) for k, v in sorted(self.parts_moved.items()) if v},
                    deleted={k: sorted(v) for k, v in sorted(self.parts_gone.items()) if v},
                    areas={k: sorted(v) for k, v in sorted(self.areas.items()) if v},
                    areasDeleted={k: sorted(v) for k, v in sorted(self.areas_gone.items()) if v},
                    scriptsOff=sorted(k for k, v in self.scripts.items() if v.get('off')),
                    skips={k: v for k, v in sorted(self.cut.items()) if v},
                    needs={k: v for k, v in sorted(self.needed.items()) if v},
                    switched={k: v for k, v in sorted(self.carried.items()) if set(v) - {'off'}})
