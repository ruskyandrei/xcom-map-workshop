"""Whether a game material can be offered on a kind of made piece (material_fit.py; the asset library plan, stage M2):
on index entries written here in material_rows.entry's form, one field changed a test from a brick drawn by the game
on plain and fracturing pieces; and an entry the index makes from a made-up map (viewer_fixtures.material_map)."""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import material_index  # noqa: E402,F401  (it puts tools/upk on the path, for material_rows)
import material_fit as fit  # noqa: E402
import material_rows  # noqa: E402

BRICK = dict(
    path='TexLibrary_Surfaces.Materials.Brick_Grey', name='Brick_Grey', cls='MaterialInstanceConstant',
    holders=[dict(package='URB_A', bytes=900, objects=6)], differing=[], importers=0,
    root='GEN_MaterialParents.Master_Materials.BLDG_Enterable', chain=['TexLibrary_Surfaces.Materials.Brick_Grey',
                                                                       'GEN_MaterialParents.Master_Materials.BLDG_Enterable'],
    rootHeld=True, blend='BLEND_Opaque', lighting='MLM_Phong', twoSided=False,
    usage=['bUsedWithFracturedMeshes', 'bUsedWithStaticLighting'], permutation='own', switches={'Damaged': False},
    parameters=dict(textures={}, scalars={}, vectors={}), phys=None, dependencies=None,
    shader=dict(match='exact', map=3, factories={'FLocalVertexFactory': 35}),
    uses=dict(plain=8, debris=0, fracturing=145, instanced=0, meshes=[], distinctMeshes=6),
    repeat=dict(u=192.0, v=192.0, spread=[1.0, 1.0], uses=150, source='uses'),
    tiling=dict(kind='tiles', why='its uses run past one repeat and agree on it'),
    paint=dict(colour='fffffbff', share=0.077, painted=0.7), twin='TexLibrary_Surfaces.Materials.Brick_Grey_Destroyed',
    catalogue={}, textures=[], tags=[], restrictions=[])


def brick(**changes):
    e = copy.deepcopy(BRICK)
    e.update(changes)
    e['support'] = {k: material_rows.support(e, k, 'lwr') for k in material_rows.KINDS}
    return e


def codes(rows):
    return [r['code'] for r in rows]


class Offered(unittest.TestCase):
    def test_a_brick_the_game_draws_on_both_is_offered_everywhere_measured(self):
        for use in fit.USES:
            got = fit.fitness(brick(), use)
            self.assertEqual((got['status'], got['evidence'], got['reasons']), ('offered', 'measured', []), use)
            self.assertEqual(got['repeat'], dict(u=192.0, v=192.0, source='uses'))
            self.assertEqual(got['tiling'], 'tiles')
        frac = fit.fitness(brick(), 'fracturing')
        self.assertEqual(frac['destroyed'], BRICK['twin'])
        self.assertEqual(codes(frac['notes']), ['break'])
        self.assertIsNone(fit.fitness(brick(), 'plain')['destroyed'])
        self.assertEqual(frac['facts'], dict(factories=['FLocalVertexFactory'], permutation='own', blend='BLEND_Opaque',
                                             twoSided=False, lighting='MLM_Phong', staticLighting=True,
                                             fracturedFlag=True, drawn=dict(plain=8, fracturing=145)))

    def test_drawn_on_plain_pieces_only_is_inferred_on_a_fracturing_one(self):
        # (the fracturing flag is not what decides: a prop's master without it, its shaders the one vertex factory)
        e = brick(uses=dict(BRICK['uses'], fracturing=0), usage=['bUsedWithStaticLighting'], twin=None)
        got = fit.fitness(e, 'fracturing')
        self.assertEqual((got['status'], got['evidence']), ('offered', 'inferred'))
        self.assertEqual(codes(got['notes']), ['not-drawn-so', 'break'])
        self.assertEqual((got['facts']['fracturedFlag'], got['facts']['drawn']['fracturing']), (False, 0))
        self.assertIsNone(got['destroyed'])
        self.assertIn('keeps its look', got['notes'][-1]['words'])
        self.assertEqual(fit.fitness(e, 'plain')['evidence'], 'measured')

    def test_a_game_run_makes_it_played(self):
        e = brick(root='GEN_MaterialParents.Master_Materials.PROP_Objects', permutation='none')
        self.assertEqual(fit.fitness(e, 'plain')['evidence'], 'played')
        self.assertEqual(fit.fitness(e, 'ground')['evidence'], 'played')
        self.assertEqual(fit.fitness(e, 'fracturing')['evidence'], 'measured')

    def test_what_a_piece_in_it_shows_is_noted(self):
        got = fit.fitness(brick(blend='BLEND_Masked', twoSided=True), 'plain')
        self.assertEqual(codes(got['notes']), ['masked', 'two-sided'])
        got = fit.fitness(brick(blend='BLEND_Translucent', lighting='MLM_Unlit'), 'ground')
        self.assertEqual((got['status'], codes(got['notes'])), ('offered', ['see-through', 'unlit']))
        got = fit.fitness(brick(paint=dict(colour='7f7f7fff', share=0.8, painted=0.8)), 'plain')
        self.assertEqual(codes(got['notes']), ['paint'])
        got = fit.fitness(brick(restrictions=[dict(code='variants', words='2 maps hold another version of it')]), 'plain')
        self.assertEqual(codes(got['notes']), ['variants'])

    def test_its_repeat_is_the_uses_and_its_tiling_noted(self):
        for kind, code in (('once', 'no-repeat'), ('bands', 'bands'), ('ambiguous', 'repeat-ambiguous'),
                           ('unknown', 'repeat-unknown')):
            got = fit.fitness(brick(tiling=dict(kind=kind, why='w')), 'ground')
            self.assertEqual((got['tiling'], codes(got['notes'])), (kind, [code]))
        got = fit.fitness(brick(repeat=None, tiling=dict(kind='unknown', why='w')), 'plain')
        self.assertIsNone(got['repeat'])


class Refused(unittest.TestCase):
    def test_what_no_map_holds(self):
        got = fit.fitness(None, 'plain')
        self.assertEqual((got['status'], codes(got['reasons']), got['facts']), ('refused', ['not-indexed'], None))

    def test_a_maps_own_instance_and_one_no_copy_can_be_brought_of(self):
        got = fit.fitness(brick(restrictions=[dict(code='level', words='a map\'s own')]), 'fracturing')
        self.assertEqual((got['status'], codes(got['reasons'])), ('refused', ['level']))
        got = fit.fitness(brick(restrictions=[dict(code='refused', words='no')]), 'plain')
        self.assertEqual(codes(got['reasons']), ['refused'])

    def test_shaders_the_install_lacks_or_without_the_meshes_factory(self):
        got = fit.fitness(brick(shader=dict(match='none', map=None, factories={})), 'plain')
        self.assertEqual((got['status'], codes(got['reasons'])), ('refused', ['shaders']))
        got = fit.fitness(brick(shader=dict(match='exact', map=2, factories={'FGPUSkinVertexFactory': 17})), 'fracturing')
        self.assertEqual(codes(got['reasons']), ['shaders'])

    def test_a_root_not_marked_for_lit_meshes(self):
        got = fit.fitness(brick(usage=['bUsedWithParticleSprites']), 'ground')
        self.assertEqual((got['status'], codes(got['reasons'])), ('refused', ['no-static-lighting']))
        self.assertIn('default material', got['reasons'][0]['words'])

    def test_a_failed_run(self):
        e = brick()
        e['support']['fracturing'] = dict(status='failed', reason='a game run drew it wrong', evidence='EXP-0')
        self.assertEqual(codes(fit.fitness(e, 'fracturing')['reasons']), ['failed'])
        self.assertEqual(fit.fitness(e, 'plain')['status'], 'offered')

    def test_a_use_it_does_not_know(self):
        with self.assertRaises(ValueError):
            fit.fitness(brick(), 'roof')


class Unknown(unittest.TestCase):
    def test_a_root_no_map_holds(self):
        e = brick(rootHeld=False, blend=None, lighting=None, twoSided=None, usage=None)
        got = fit.fitness(e, 'plain')
        self.assertEqual((got['status'], codes(got['reasons'])), ('unknown', ['shaders-unknown']))

    def test_a_shader_cache_not_read(self):
        got = fit.fitness(brick(shader=dict(match='unknown', map=None, factories={})), 'fracturing')
        self.assertEqual((got['status'], codes(got['reasons'])), ('unknown', ['shaders-unknown']))

    def test_an_index_without_usage(self):
        got = fit.fitness(brick(usage=None), 'plain')
        self.assertEqual((got['status'], codes(got['reasons'])), ('unknown', ['usage-unknown']))
        self.assertEqual((got['facts']['staticLighting'], got['facts']['fracturedFlag']), (None, None))


class Table(unittest.TestCase):
    def test_the_counts_over_an_index(self):
        entries = [brick(), brick(path='B', usage=['bUsedWithDecals']), brick(path='C', usage=None),
                   brick(path='D', uses=dict(BRICK['uses'], fracturing=0)), dict(brick(path='E'), imported=True)]
        got = fit.table(entries)
        self.assertEqual(got['materials'], 4)
        self.assertEqual(got['uses']['fracturing'], dict(offered=dict(inferred=1, measured=1), offeredTotal=2, refused=1,
                                                         unknown=1, reasons={'no-static-lighting': 1, 'usage-unknown': 1},
                                                         notes={'break': 2, 'not-drawn-so': 1}))
        self.assertEqual(got['uses']['plain']['offered'], dict(measured=2))


class FromTheIndex(unittest.TestCase):
    def test_an_entry_the_index_makes_carries_its_roots_usage(self):
        # (material_map's master saves no usage flag: an entry with an empty usage, refused for a lit piece)
        import json
        import tempfile
        from viewer_fixtures import material_map, material_schema
        from unittest import mock
        import material_scan
        with tempfile.TemporaryDirectory() as tmp:
            path = Path(tmp) / 'URB_A.upk'
            path.write_bytes(material_map(cache=None)[0])
            with mock.patch.object(material_scan, '_schema', lambda f: material_schema()):
                record = material_scan.read_records(path, Path(tmp))
            head = dict(package='URB_A', role='base', sha256='0' * 64, size=1, mtime=1)

            class Shaders:
                def __call__(self, materials, path):
                    return dict(match='exact', map=1, factories={'FLocalVertexFactory': 3})
            index = material_rows.build([dict(head, **record)], Shaders(), {}, {}, dict(kind='lwr', label='x'))
        e = next(x for x in index['materials'] if x['path'] == 'Kit.Wall')
        self.assertEqual(e['usage'], [])
        got = fit.fitness(json.loads(json.dumps(e)), 'plain')
        self.assertEqual((got['status'], codes(got['reasons'])), ('refused', ['no-static-lighting']))


if __name__ == '__main__':
    unittest.main()
