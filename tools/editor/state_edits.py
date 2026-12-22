"""Damage settings for a piece and props built already broken (the broken props plan, S21, D2).

An explicit `durability` changes how much damage an actor or each of its fragments can take. The compiler writes
it on the copy or in `pieceDurability` for an original left in place. Absence preserves the map's own settings
and the existing behaviour of made floors and roofs.

A record's `state` ("damaged" or "destroyed", on an override with no pose needed or on an added copy) is checked
(state_valid) against the piece's looks as the export has them (export 52, `destruction.states`: tools/viewer/
prop_looks.py): a state with a mesh or material look is built; one the piece has no look for, or whose look is gone
(the piece taken away: Delete does that), is noted and left out. One of the map's pieces where it stands goes into
`edits`, the spec's `pieceStates` object, which native_split hands to the Build's writer (tools/bake/prop_state.py);
a moved piece's or a copy's state goes with its copy (`state` on the copy). `floor_off` holds the map's pieces whose
state takes their collision away, and `boxes` where the map's tiles are stale (the compiler's floor checks count with
them, as with flags).

What the Build makes of a state (the plan, 2.2): the state's mesh (or materials) on the piece, its collision off
where the swap turns it off, its tiles worked out again, its own swap record's light; its damaged events emptied
when built damaged (a later hit doesn't replay the shatter), both lists when built destroyed (a wreck never blasts or
burns). The notes and warnings (2.6, 2.7): a warning where the emptied events fire a remote event the map's script
listens for, and where the map's Kismet names the piece (in place: it finds it broken from the start); a note where a
Long War patch level adds destruction events to the piece's archetype as the map loads (`destructionArchetypes`).

A car or van (an assembly) takes its state on every member, each by its own events (the plan's decision 6): its state
is its members' highest (assembly_state); a member with that state's look is built so, one whose look is gone is taken
out (a car's doors, a van's back door: deleted where it stands, left out of a move or a copy, as a part edited on its
own is with S22), and the glass is broken out (every fragment painted out: the Build's prop_state.glass_out), so the
assembly's core stays whole and a van's building follows its cab. A member with no such state stays as it is. Where
it stands: assembly_in_place, then finish_in_place once every record is read; moved: moved_assembly, before the
compiler's assembly_overrides; copied: copied_assembly, before assembly_added.

This family is a module of its own as compiler.Compiler's other families are (ARCHITECTURE.md, section 2): it works
for one Compiler, asks it for a piece's boxes and says what it finds through its error, warn and note. What it shares
with the compiler (short) it takes from compiler_tables, so it never imports the compiler.
"""
from compiler_tables import short, union, world_box
from piece_durability import MAX_DURABILITY, supports_durability, valid_durability

STATES = ('damaged', 'destroyed')
VEHICLES = ('car', 'van')
GLASS_CLASSES = ('XComFracLevelActor', 'XComDecoFracLevelActor')
LOOKS = ('mesh', 'material')
# the export that first carries a piece's states (prop_looks.py)
STATES_EXPORT = 52


class StateEdits:
    def __init__(self, compiler):
        self.c = compiler
        self.edits = []             # the map's own pieces built broken where they stand: [dict(name, target, state)]
        self.durability = {}        # actor path -> durability for the map's own pieces where they stand
        self.floor_off = set()      # their actors whose state takes the collision away (as flags' floor_off)
        self.stale = []             # [box]: where the map's saved tiles are stale for a state built in place
        self.patched = None         # {archetype short name: [patch levels]} (export 52), read once
        self.assemblies = {}        # a car's or van's pivot, built in place -> (assembly, its records' states, where)
        self.glass = set()          # the glass of a car or van built destroyed, by name (copies' too): broken out

    # ---------------------------------------------------------------- checks
    def durability_valid(self, rec, where, parts=None):
        """Validate the setting and the piece it applies to. Other edit families supply no parts."""
        if 'durability' not in rec:
            return True
        name = short(where.get('entity') or where.get('target') or 'the record')
        if not valid_durability(rec['durability']):
            self.c.error('durability', '%s needs durability from 1 to %d or "indestructible". '
                         'Omit durability for Default.' % (name, MAX_DURABILITY), **where)
            return False
        generated = rec.get('generated') if 'entity' in where else None
        if parts and any(supports_durability(p, generated) for p in parts):
            return True
        self.c.error('durability-kind', '%s cannot take a durability setting. Choose a destructible prop, door, '
                     'fracturing piece, made wall, floor or roof.' % name, **where)
        return False

    def state_valid(self, rec, where, name=None):
        """Whether a record's `state` (if any) is "damaged" or "destroyed"; else an error and the record left out, as
        any malformed field."""
        if 'state' not in rec or rec['state'] in STATES:
            return True
        self.c.error('malformed', '%s: state is "damaged" or "destroyed" (it has %r)' % (
            name or short(str((rec.get('target') or {}).get('actor') or rec.get('actor'))), rec['state']), **where)
        return False

    @staticmethod
    def states_of(parts):
        """The piece's states as the export has them (export 52): its component's that carries them, {} for none."""
        for p in parts:
            found = (p.get('destruction') or {}).get('states')
            if found:
                return found
        return {}

    def look(self, parts, state):
        """The state's record of the piece when it has a look the Build makes (a mesh or a material), else None."""
        s = self.states_of(parts).get(state)
        return s if s and s.get('look') in LOOKS else None

    def why_not(self, parts, state):
        """Why a piece takes no `state` (the note's words), or None when it does."""
        if self.look(parts, state):
            return None
        s = self.states_of(parts).get(state)
        if s and s.get('look') == 'gone':
            return 'it is gone when %s: delete it to have it gone' % state
        if not self.states_of(parts) and (self.c.scene.get('exporterVersion') or 0) < STATES_EXPORT:
            return 'the export of %s predates the looks of broken pieces: prepare the map again' % self.c.map
        return 'it has no %s look' % state

    def patch_archetypes(self):
        if self.patched is None:
            self.patched = {}
            for name, stream in sorted((self.c.scene.get('streams') or {}).items()):
                for arch in (stream or {}).get('destructionArchetypes') or []:
                    self.patched.setdefault(arch, []).append(name)
        return self.patched

    def said(self, name, parts, state, where, in_place, durability=None):
        """The notes and warnings of a piece built in `state` (the plan, 2.6 and 2.7)."""
        states = self.states_of(parts)
        emptied = [states[k] for k in (('damaged',) if state == 'damaged' else STATES) if k in states]
        remote = sorted({e for s in emptied for e in s.get('remoteEvents') or []})
        if remote:
            self.c.warn('state-remote-event', "%s is built %s: the events it would run then are taken away, among them "
                        "the remote event%s %s, so the map's script never hears %s" % (
                            name, state, '' if len(remote) == 1 else 's', ', '.join(remote),
                            'it' if len(remote) == 1 else 'them'), **where)
        named = sorted({r for o in parts for r in o.get('referencedBy') or []})
        if named and in_place:
            self.c.warn('mission-linked', "%s is built %s, and the map's Kismet acts on it (%s): the script finds it "
                        "broken from the battle's start" % (name, state, '; '.join(named)), **where)
        arch = short(str(parts[0].get('archetype') or ''))
        streams = self.patch_archetypes().get(arch) if arch else None
        if streams:
            self.c.note('state-patch-events', "%s is built %s, and Long War's %s adds destruction events to every %s as "
                        "the map loads: it may blast, burn or break again" % (name, state, ', '.join(streams), arch),
                        **where)
        s = states[state]
        gone = ', '.join(w for w, on in (('its blast', any(x.get('blast') for x in emptied)),
                                         ('its fire', any(x.get('burns') for x in emptied))) if on)
        self.c.note('prop-broken', "%s is built %s: its %s look%s from the battle's start, with no effect or sound%s%s" % (
            name, state, 'broken' if s['look'] == 'mesh' else 'changed',
            ' and its collision off' if s.get('collisionOff') else '',
            ' and without %s' % gone if gone else '',
            '; a hit later breaks it further' if state == 'damaged' and 'destroyed' in states
            and durability != 'indestructible' else ''), **where)

    def builds(self, name, parts, state, where, in_place, durability):
        """Whether `state` builds on the piece: said when it does, a note and False when it doesn't."""
        why = self.why_not(parts, state)
        if why:
            self.c.note('state-left-out', '%s: %s, so it is built whole' % (name, why), **where)
            return False
        self.said(name, parts, state, where, in_place, durability)
        return True

    # ---------------------------------------------------------------- lanes
    def boxes_of(self, parts, state):
        """A piece's world box where it stands, whole and in its state (both: the tiles of either may change)."""
        s = self.look(parts, state)
        boxes = [world_box(p, self.c.meshes, p['location'], p['rotation']) for p in parts]
        if s and s.get('mesh') in self.c.meshes:
            boxes += [world_box(dict(parts[0], mesh=s['mesh']), self.c.meshes, parts[0]['location'], parts[0]['rotation'])]
        return union(boxes)

    def in_place(self, target, parts, state, where, durability=None):
        """One of the map's own pieces built in `state` where it stands: into `edits` when its state builds."""
        name = short(target['actor'])
        if not self.builds(name, parts, state, where, in_place=True, durability=durability):
            return
        self.edits.append(dict(name=name, target=target['actor'], state=state))
        self.stale.append(self.boxes_of(parts, state))
        if self.look(parts, state).get('collisionOff'):
            self.floor_off.add(target['actor'])

    def on_copy(self, copy, parts, state, name, where):
        """A moved piece's or a copy's state, on its copy when it builds (a car's glass broken out: its own lane)."""
        if name in self.glass:
            copy['state'] = state
        elif self.builds(name, parts, state, where, in_place=False, durability=copy.get('durability')):
            copy['state'] = state
            if (self.look(parts, state) or {}).get('collisionOff'):
                copy['collidesAfter'] = False

    # ---------------------------------------------------------------- cars and vans
    @staticmethod
    def assembly_state(states):
        """A car's or van's state from its members' records' states: the highest, None for none."""
        return next((s for s in reversed(STATES) if s in states), None)

    def member_fate(self, parts, state):
        """What a member of a car or van becomes in the whole's `state`: 'look' (its own look), 'glass' (broken out),
        'gone' (taken out) or None (it stays as it is)."""
        if parts[0].get('actorClass') in GLASS_CLASSES:
            return 'glass' if state == 'destroyed' else None
        if self.look(parts, state):
            return 'look'
        s = self.states_of(parts).get(state)
        return 'gone' if s and s.get('look') == 'gone' else None

    def assembly_note(self, pivot, family, state, fates, where):
        if not any(fates.values()):
            self.c.note('state-left-out', '%s (a %s) has no %s look on any of its parts, so it is built whole' % (
                short(pivot), family, state), family=family, **where)
            return
        words = [w for w, on in (('its wreck' if state == 'destroyed' else 'its damaged look',
                                  any(f == 'look' for f in fates.values())),
                                 ('its glass broken out', any(f == 'glass' for f in fates.values()))) if on]
        gone = sorted(short(a) for a, f in fates.items() if f == 'gone')
        self.c.note('prop-broken', '%s (a %s) is built %s, every part by its own looks: %s%s' % (
            short(pivot), family, state, ', '.join(words) or 'its parts as they are',
            '; %s taken out' % ', '.join(gone) if gone else ''), family=family, **where)

    def assembly_in_place(self, assembly, target, parts, state, where):
        """A member of a car or van given a state where it stands: kept until every record is read
        (finish_in_place), the whole taking its members' highest."""
        _, states, _ = self.assemblies.setdefault(assembly['pivot'], (assembly, [], where))
        states.append(state)

    def finish_in_place(self):
        """Each car or van given a state where it stands, built so: every member the project neither deletes nor moves
        by its own looks (assembly_in_place's state), its gone parts deleted, its glass broken out."""
        c = self.c
        edited = {e['target'] for e in c.entities if e['kind'] in ('delete', 'move')}
        for pivot, (assembly, states, where) in sorted(self.assemblies.items()):
            state, fates = self.assembly_state(states), {}
            for member in assembly['members']:
                parts = c.actors.get((c.map, 'base', member)) if member not in edited else None
                if not parts:
                    continue
                fate = fates[member] = self.member_fate(parts, state)
                target = dict(package=c.map, level='base', actor=member)
                if fate == 'look' and not any(e['target'] == member for e in self.edits):
                    self.edits.append(dict(name=short(member), target=member, state=state))
                    self.stale.append(self.boxes_of(parts, state))
                    if self.look(parts, state).get('collisionOff'):
                        self.floor_off.add(member)
                elif fate == 'glass':
                    self.edits.append(dict(name=short(member), target=member, state=state))
                elif fate == 'gone':
                    c.override(target, dict(target=target, deleted=True), where, parts)
            self.assembly_note(pivot, assembly['family'], state, fates, where)
            for member, fate in sorted(fates.items()):
                if fate == 'look':
                    self.said(short(member), c.actors[(c.map, 'base', member)], state, where, in_place=True,
                              durability=self.durability.get(member))

    def moved_assembly(self, assembly, recs):
        """The records of a car or van moved with a state (recs: {actor: (target, record, where, parts)}), before the
        compiler builds them (assembly_overrides): the whole's state (its records' highest) on every member's record
        that has its look, its glass marked to be broken out, its gone parts taken out of the move and deleted where
        they stood. Returns the records left."""
        states = [r[1]['state'] for r in recs.values() if r[1].get('state') in STATES and r[1].get('deleted') is not True]
        if assembly['family'] not in VEHICLES or not states:
            return recs
        state, fates, out = self.assembly_state(states), {}, {}
        where = recs[sorted(recs)[0]][2]
        for actor, (target, rec, w, parts) in sorted(recs.items()):
            fate = fates[actor] = None if rec.get('deleted') is True else self.member_fate(parts, state)
            if fate == 'gone':
                self.c.override(target, dict(target=target, deleted=True), w, parts)
                continue
            rec = dict(rec)
            rec.pop('state', None)
            if fate == 'glass':
                self.glass.add(short(actor))
            if fate in ('look', 'glass'):
                rec['state'] = state
            out[actor] = (target, rec, w, parts)
        self.assembly_note(assembly['pivot'], assembly['family'], state, fates, where)
        return out

    def copied_assembly(self, assembly, items, move_of, same_moves):
        """The copies of a car's or van's pieces with a state (items: [(source actor, record, where, parts, pose)]),
        before the compiler builds them (assembly_added): each copy (its pieces copied by one move, `move_of(item)`:
        its full move, with its size) takes its records' highest state on every piece that has its look, its glass
        marked to be broken out, its gone parts left out. Returns the items left."""
        if assembly['family'] not in VEHICLES or not any(i[1].get('state') in STATES for i in items):
            return items
        copies = []     # [(move, [items])]
        for item in items:
            move = move_of(item)
            for m, group in copies:
                if same_moves([m, move]):
                    group.append(item)
                    break
            else:
                copies.append((move, [item]))
        out = []
        for _, group in copies:
            state = self.assembly_state([i[1]['state'] for i in group if i[1].get('state') in STATES])
            if not state:
                out += group
                continue
            fates = {}
            for source, rec, w, parts, pose in group:
                fate = fates[source] = self.member_fate(parts, state)
                if fate == 'gone':
                    continue
                rec = dict(rec)
                rec.pop('state', None)
                if fate == 'glass':
                    self.glass.add(short(rec['actor']))
                if fate in ('look', 'glass'):
                    rec['state'] = state
                out.append((source, rec, w, parts, pose))
            self.assembly_note(min(i[1]['actor'] for i in group), assembly['family'], state, fates, group[0][2])
        return out
