"""Game materials named by their paths over a made piece's slots (stage M2's trial hook: a native edit copy's
`materialSlots`; material_source.named_sources and stage_named, transplant.stage_edit, frac_walls.named_slots): staged
and built into URB_Bar (a quick build) on two made walls in the outside wall's look, one with no rows (its component's
lists its donor's) and one whose faces take a brick of URB_CommercialAlley with its twin as their destroyed material
and whose inside faces take a material of the map's own with no destroyed material (its row names none: never the
donor's entry, F-592); a material named with no source,
and a destroyed material on a plain piece, refused."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parent.parent / 'lab'))
import labpaths  # noqa: E402
import looks  # noqa: E402
import material_source  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
CROWN = 'ComKit_Meshes.Walls_ExtCROWN.Wall_ExtCROWN_384A_FRACTURED'
BRICK = 'TexLibrary_Surfaces.Materials.Brick_LightGrey-Dirty_BLEND'
TWIN = BRICK + '_Destroyed'
HOLDER = 'URB_CommercialAlley'
OWN = 'TexLibrary_Interiors.Materials.RestInteriorBaseCWhite'


def wall(seed):
    return dict(kind='fracWall', version=4, wall=dict(free=1, x0=0.0, x1=384.0, seed=seed, look=dict(mesh=CROWN, measure=1)))


class Rows(unittest.TestCase):
    def test_the_sources_named_once(self):
        source = dict(how='holder', package=HOLDER, sha256='ab')
        copies = [dict(materialSlots=[dict(slot=0, material=dict(path=BRICK, source=source),
                                           destroyed=dict(path=TWIN, source=source)),
                                      dict(slot=1, material=dict(path=BRICK, source=source), destroyed=None)]),
                  dict(materialSlots=[dict(slot=5, material=dict(path=OWN, source=dict(how='here')))]), dict()]
        self.assertEqual(material_source.named_sources(copies), {
            BRICK: dict(source, path=BRICK), TWIN: dict(source, path=TWIN), OWN: dict(how='here', path=OWN)})
        with self.assertRaises(ValueError):
            material_source.named_sources([dict(materialSlots=[dict(slot=0, material=dict(path=BRICK))])])
        with self.assertRaises(ValueError):
            material_source.named_sources([dict(materialSlots=[dict(slot=0, material=dict(path=BRICK, source=source)),
                                                               dict(slot=1, material=dict(path=BRICK, source=dict(
                                                                   source, package='URB_Other')))])])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class Build(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import native_copy
        import transplant
        from library_donors import digest_of
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        out = Path(cls.tmp.name)
        holder = Path(BAR).parent / (HOLDER + '.upk')
        source = dict(how='holder', package=HOLDER, sha256=digest_of(holder))
        cls.rows = [dict(slot=k, material=dict(path=BRICK, source=source), destroyed=dict(path=TWIN, source=source))
                    for k in (0, 1, 2, 3)] + [dict(slot=5, material=dict(path=OWN, source=dict(how='here')))]
        actor = looks.entry('wall', CROWN)['actor']
        copies = [dict(actor=actor, label='Plain', location=[-1500.0, -2300.0, 16.0], rotation=[0, 0, 0], generated=wall(6)),
                  dict(actor=actor, label='Named', location=[-1500.0, -2700.0, 16.0], rotation=[0, 0, 0], generated=wall(7),
                       materialSlots=cls.rows)]
        cls.staged, cls.edit, cls.report = transplant.stage_edit(BAR, out / 'transplant', dict(copies=copies))
        cls.m = native_copy.build(native_copy.BuildState(cls.staged, out / 'lit', 'Named', cls.edit['copies']))
        cls.q = Package(out / 'lit' / 'Named.upk')
        cls.bar = Package(BAR)
        cls.sec = {c['label']: c['export'] for c in cls.m['nativeCopies']['copies']}
        cls.donor = cls.bar.own(cls.bar.by_name['TheWorld.PersistentLevel.' + actor], 'FracturedStaticMeshComponent')

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def lists(self, label):
        q = self.q
        comp = q.own(self.sec[label], 'FracturedStaticMeshComponent')
        return [[q.name(r) if r else None for r in q.refs(q.effective(comp, key))] for key in ('Materials', 'DestroyedMaterials')]

    def donors(self):
        b = self.bar
        return [[b.name(r) if r else None for r in b.refs(b.effective(self.donor, key))]
                for key in ('Materials', 'DestroyedMaterials')]

    def test_the_named_materials_are_brought_once_from_their_holder(self):
        row = self.report['namedMaterials']
        self.assertEqual([(r['package'], sorted(r['paths'])) for r in row['rows']], [(HOLDER, sorted([BRICK, TWIN]))])
        self.assertEqual(row['here'], [OWN])
        self.assertGreater(row['rows'][0]['objectsBrought'], 0)
        self.assertEqual(self.edit['copies'][1]['materialSlots'], self.rows)

    def test_a_copy_without_rows_keeps_its_donors_lists(self):
        self.assertEqual(self.lists('Plain'), self.donors())

    def test_a_copy_with_rows_takes_them_slot_by_slot(self):
        materials, destroyed = self.lists('Named')
        own_materials, own_destroyed = self.donors()
        self.assertEqual(materials, [BRICK] * 4 + [own_materials[4], OWN] + own_materials[6:])
        self.assertEqual(destroyed, [TWIN] * 4 + [own_destroyed[4], None] + own_destroyed[6:])

    def test_a_destroyed_material_on_a_plain_piece_is_refused(self):
        import frac_walls
        with self.assertRaises(ValueError):
            frac_walls.named_slots(None, None, self.bar, self.donor, self.donor,
                                   [dict(slot=0, material=dict(path=OWN), destroyed=None)], True)


if __name__ == '__main__':
    unittest.main()
