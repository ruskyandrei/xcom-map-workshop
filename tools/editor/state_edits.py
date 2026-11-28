"""Props built already broken (the broken props plan, S21, D2): a piece's `state` in a project, for the compiler.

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

A car or van (an assembly) takes its state on every member, each by its own events (the plan's decision 6:
assembly_states): a member with the state's look is built so, one that is gone in that state is taken out (the body's
glass among them), one that has no such state stays as it is.

This family is a module of its own as compiler.Compiler's other families are (ARCHITECTURE.md, section 2): it works
for one Compiler, asks it for a piece's boxes and says what it finds through its error, warn and note. What it shares
with the compiler (short) it takes from compiler_tables, so it never imports the compiler.
"""
from compiler_tables import short, union, world_box

STATES = ('damaged', 'destroyed')
LOOKS = ('mesh', 'material')
# the export that first carries a piece's states (prop_looks.py)
STATES_EXPORT = 52


class StateEdits:
    def __init__(self, compiler):
        self.c = compiler
        self.edits = []             # the map's own pieces built broken where they stand: [dict(name, target, state)]
        self.floor_off = set()      # their actors whose state takes the collision away (as flags' floor_off)
        self.stale = []             # [box]: where the map's saved tiles are stale for a state built in place
        self.patched = None         # {archetype short name: [patch levels]} (export 52), read once
        self.assemblies = {}        # an assembly's pivot -> the state its members take (assembly_states)

    # ---------------------------------------------------------------- checks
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

    def said(self, name, parts, state, where, in_place):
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
            '; a hit later breaks it further' if state == 'damaged' and 'destroyed' in states else ''), **where)

    def builds(self, name, parts, state, where, in_place):
        """Whether `state` builds on the piece: said when it does, a note and False when it doesn't."""
        why = self.why_not(parts, state)
        if why:
            self.c.note('state-left-out', '%s: %s, so it is built whole' % (name, why), **where)
            return False
        self.said(name, parts, state, where, in_place)
        return True

    # ---------------------------------------------------------------- lanes
    def boxes_of(self, parts, state):
        """A piece's world box where it stands, whole and in its state (both: the tiles of either may change)."""
        s = self.look(parts, state)
        boxes = [world_box(p, self.c.meshes, p['location'], p['rotation']) for p in parts]
        if s and s.get('mesh') in self.c.meshes:
            boxes += [world_box(dict(parts[0], mesh=s['mesh']), self.c.meshes, parts[0]['location'], parts[0]['rotation'])]
        return union(boxes)

    def in_place(self, target, parts, state, where):
        """One of the map's own pieces built in `state` where it stands: into `edits` when its state builds."""
        name = short(target['actor'])
        if not self.builds(name, parts, state, where, in_place=True):
            return
        self.edits.append(dict(name=name, target=target['actor'], state=state))
        self.stale.append(self.boxes_of(parts, state))
        if self.look(parts, state).get('collisionOff'):
            self.floor_off.add(target['actor'])

    def on_copy(self, copy, parts, state, name, where):
        """A moved piece's or a copy's state, on its copy when it builds."""
        if self.builds(name, parts, state, where, in_place=False):
            copy['state'] = state
