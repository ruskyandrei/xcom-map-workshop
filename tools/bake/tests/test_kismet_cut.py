"""The map's Kismet let go of the pieces an edit deletes (kismet_cut.py): on URB_Bar of the configured install, its
landing's grounded Skyranger and drop zone (which its Kismet hides at the landing, F-63) and a trigger volume an event
fires from, their references emptied, the event switched off, written and read back. Skips without the install."""
from pathlib import Path
import struct
import sys
import tempfile
from types import SimpleNamespace
import unittest

HERE = Path(__file__).resolve().parent
TOOLS = HERE.parents[1]
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(TOOLS / 'upk'))
sys.path.insert(0, str(TOOLS / 'viewer'))
sys.path.insert(0, str(TOOLS / 'lab'))
import labpaths  # noqa: E402
import kismet_cut  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
import lighting_records as lighting  # noqa: E402
import scene_metadata  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')
PL = 'TheWorld.PersistentLevel.'


class SmallLevel(lighting.Package):
    """A level with three placed actors, an unplaced template and two Kismet variables."""
    names = ['None', 'ObjValue', 'ObjectProperty', 'ObjList', 'ArrayProperty']
    classes = ['Level', 'Emitter', 'Emitter', 'Emitter', 'StaticMeshActor', 'SeqVar_Object', 'SeqVar_ObjectList']

    def __init__(self, edits):
        # 2 is cleared, 3 moves and stays, 4 was never in the level, 5 is deleted separately.
        level = bytes(12) + struct.pack('<6i', 1, 4, 2, 3, 0, 5)
        var = bytes(4) + struct.pack('<7i', 1, 0, 2, 0, 4, 1, 2) + bytes(8)
        refs = struct.pack('<6i', 5, 2, 0, 3, 4, 5)
        items = bytes(4) + struct.pack('<6i', 3, 0, 4, 0, len(refs), 0) + refs + bytes(8)
        self.data, self.exports = b'', []
        self.by_name = {self.name(i): i for i in range(1, 8)}
        for i, data in enumerate([level, *[bytes(12)] * 4, var, items], 1):
            data = edits.get(i, data)
            self.exports.append(dict(off=len(self.data), size=len(data), outer=1, flags=0, arch=0))
            self.data += data

    def cls(self, i):
        return self.classes[i - 1]

    def name(self, i):
        if not i:
            return 'None'
        return PL[:-1] if i == 1 else PL + self.cls(i) + '_' + str(i)

    def grow(self, edits):
        def data(i):
            e = self.exports[i - 1]
            return edits.get(i, self.data[e['off']:e['off'] + e['size']])
        return SimpleNamespace(names=self.names, export_data=data, relocate=edits.__setitem__)


class Clearing(unittest.TestCase):
    def test_clear_and_earlier_deletion_share_one_cut_without_compiler_hints(self):
        p, edits = SmallLevel({}), {}
        st = native_copy.BuildState(None, None, 'Test', [], cleared={'parts': {'effects': {}}})
        st.p, st.g = p, p.grow(edits)
        st.effect_moved.add(3)
        native_copy.empty_slots(st.g, p, {5})
        native_copy.edits_in_place(st)
        q = SmallLevel(edits)
        self.assertEqual(native_copy.level_actors(q), [0, 3, 0, 0])
        self.assertEqual(q.properties(6)[0]['ObjValue', 1]['value'], 0)
        self.assertEqual(q.refs(q.own(7, 'ObjList')), [0, 3, 4])
        self.assertEqual(len(st.kismet_record['cut']), 3)
        kismet_cut.verify_removed(p, q, st.kismet_record)

    def test_read_back_rejects_a_missing_cut_even_without_a_record(self):
        p, edits = SmallLevel({}), {}
        native_copy.empty_slots(p.grow(edits), p, {2})
        with self.assertRaisesRegex(ValueError, 'Emitter_2.*ObjValue'):
            kismet_cut.verify_removed(p, SmallLevel(edits), None)


@unittest.skipUnless(BAR, NO_BAR)
class Cut(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.tmp = tempfile.TemporaryDirectory()
        p = lighting.Package(BAR)
        cls.p = p
        named, _, _, _ = scene_metadata.kismet_walk(p)
        held = {a for refs in named.values() for a, _ in refs}
        # the landing's two pieces, and one trigger volume an event's Originator names
        cls.pieces = [p.by_name[PL + n] for n in ('XComLevelActor_138', 'XComLevelActor_6')]
        cls.trigger = next(i for i in range(1, len(p.exports) + 1)
                           if p.cls(i).startswith('SeqEvent') and p.own(i, 'Originator') in held
                           and p.cls(p.own(i, 'Originator')) == 'TriggerVolume')
        cls.volume = p.own(cls.trigger, 'Originator')
        g = package_grow.Grower(str(BAR))
        cls.record = kismet_cut.cut(g, p, cls.pieces + [cls.volume])
        out = Path(cls.tmp.name) / Path(BAR).name
        g.write(str(out))
        lighting.link_caches(out.parent, Path(BAR).parent)
        cls.q = lighting.Package(out)

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def test_the_references_are_emptied_and_read_back(self):
        actors = {r['actor'] for r in self.record['cut']}
        self.assertTrue({'XComLevelActor_138', 'XComLevelActor_6', self.p.name(self.volume).rsplit('.', 1)[-1]} <= actors, actors)
        kismet_cut.verify(self.q, self.record)
        named, _, _, _ = scene_metadata.kismet_walk(self.q)
        held = {a for refs in named.values() for a, _ in refs}
        gone = {self.q.by_name[PL + a] for a in actors}
        self.assertFalse(held & gone)

    def test_the_event_left_without_its_originator_is_switched_off(self):
        name = self.p.name(self.trigger).replace(PL, '', 1)
        self.assertIn(name, self.record['off'])
        i = self.q.by_name[self.p.name(self.trigger)]
        self.assertFalse(self.q.effective(i, 'bEnabled', True))
        self.assertEqual(self.q.own(i, 'Originator') or 0, 0)

    def test_the_rest_of_the_kismet_is_as_it_was(self):
        # every other reference the map's Kismet holds is still held
        before, _, _, _ = scene_metadata.kismet_walk(self.p)
        after, _, _, _ = scene_metadata.kismet_walk(self.q)
        gone = set(self.pieces + [self.volume])
        keep = {(self.p.name(i), self.p.name(a), prop) for i, refs in before.items() for a, prop in refs if a not in gone}
        now = {(self.q.name(i), self.q.name(a), prop) for i, refs in after.items() for a, prop in refs}
        self.assertTrue(keep and keep <= now)

    def test_nothing_named_is_nothing_done(self):
        self.assertIsNone(kismet_cut.cut(None, self.p, []))
        self.assertIsNone(kismet_cut.cut(None, self.p, [self.p.by_name[PL + 'WorldInfo_0']] if PL + 'WorldInfo_0' in self.p.by_name else []))


if __name__ == '__main__':
    unittest.main()
