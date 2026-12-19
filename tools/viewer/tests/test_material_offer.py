"""The game's materials as the material picker offers them for a kind of made piece (material_offer.py; the asset
library plan, stage M4): each one's kind of material and readable name, its row with the fitness rule's verdict (the
compiler's rule: an offered row is one the Build keeps), the list's order and counts, and a few paths judged for the
eyedropper. On index entries written here in material_rows.entry's form."""
import copy
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import material_offer as offer  # noqa: E402
import material_fit  # noqa: E402
import material_rows  # noqa: E402

ENTRY = dict(
    path='TexLibrary_Surfaces.Materials.Brick_Grey', name='Brick_Grey', cls='MaterialInstanceConstant',
    holders=[dict(package='URB_A', bytes=900, objects=6), dict(package='URB_B', bytes=1200, objects=7)], differing=[],
    importers=0, root='GEN_MaterialParents.Master_Materials.BLDG_Enterable',
    chain=['TexLibrary_Surfaces.Materials.Brick_Grey', 'GEN_MaterialParents.Master_Materials.BLDG_Enterable'],
    rootHeld=True, blend='BLEND_Opaque', lighting='MLM_Phong', twoSided=False,
    usage=['bUsedWithFracturedMeshes', 'bUsedWithStaticLighting'], permutation='own', switches={},
    parameters=dict(textures={}, scalars={}, vectors={}), phys=None, dependencies=None,
    shader=dict(match='exact', map=3, factories={'FLocalVertexFactory': 35}),
    uses=dict(plain=8, debris=0, fracturing=145, instanced=0, meshes=[], distinctMeshes=6),
    repeat=dict(u=192.0, v=191.96, spread=[1.0, 1.0], uses=150, source='uses'),
    tiling=dict(kind='tiles', why='its uses run past one repeat and agree on it'),
    paint=None, twin='TexLibrary_Surfaces.Materials.Brick_Grey_Destroyed', catalogue={},
    textures=[dict(parameter='Diffuse', path='TexLibrary_Surfaces.Textures.WallBrickC_DIFF', digest='d' * 16)],
    swatch='d' * 16, tags=['Urban'], restrictions=[])


def entry(**changes):
    e = copy.deepcopy(ENTRY)
    e.update(changes)
    e['name'] = e['path'].rsplit('.', 1)[-1]
    e['support'] = {k: material_rows.support(e, k, 'lwr') for k in material_rows.KINDS}
    return e


class Words(unittest.TestCase):
    def test_a_name_read_as_words(self):
        for name, words in (('Pkg.Materials.MInst_BrickDarkRedGrey', 'Brick Dark Red Grey'),
                            ('Pkg.Materials.MI_Log_Burning_D', 'Log Burning D'),
                            ('Pkg.Materials.Asian_Skyscraper_MIC', 'Asian Skyscraper'),
                            ('Pkg.Materials.Brick_Brown-Green_BLEND', 'Brick Brown Green BLEND'),
                            ('Pkg.Materials.TRIMSETCK_DBlockA_Warm', 'TRIMSETCK D Block A Warm'),
                            ('Pkg.M_', 'M')):
            self.assertEqual(offer.readable(name), words, name)

    def test_a_kind_from_its_name_its_texture_and_its_tags(self):
        self.assertEqual(offer.kind_of(entry()), 'brick')       # (its name)
        self.assertEqual(offer.kind_of(entry(path='Kit.Materials.Wall_A')), 'brick')     # (its colour texture's name)
        self.assertEqual(offer.kind_of(entry(path='Kit.Materials.Wall_A', textures=[], swatch=None, tags=['metal'])), 'metal')
        self.assertEqual(offer.kind_of(entry(path='AlienIndusFloor.Materials.MINST_AlienBrick')), 'alien')
        self.assertEqual(offer.kind_of(entry(path='FX_Fire.MI_Brick_Burning')), 'effects')
        self.assertEqual(offer.kind_of(entry(path='VEH_Van.Materials.Van', textures=[], swatch=None)), 'vehicles')
        self.assertEqual(offer.kind_of(entry(path='Annette_MOD.Materials.Body', textures=[], swatch=None)), 'characters')
        prop = dict(path='Wrench_A.Materials.Wrench_A', textures=[], swatch=None, tags=[])
        self.assertEqual(offer.kind_of(entry(**prop, tiling=dict(kind='once', why=''))), 'props')
        self.assertEqual(offer.kind_of(entry(**prop)), 'other')
        self.assertEqual({k for k, _ in offer.KINDS} >= {t[0] for t in offer.TESTS} | {'props', 'other'}, True)


class Rows(unittest.TestCase):
    def test_an_offered_row_says_what_a_card_and_the_status_line_show(self):
        row = offer.row(entry(), 'fracturing', 'lwr')
        self.assertEqual(row, dict(
            path=ENTRY['path'], name='Brick Grey', kind='brick', tags=['Urban'], tiling='tiles', repeat=[192.0, 192.0],
            source='URB_A', maps=2, bytes=900, twin=ENTRY['twin'], swatch='d' * 16, walls=145, status='offered',
            evidence='measured', notes=['break']))

    def test_a_refused_or_unknown_row_says_why_in_the_rules_words(self):
        e = entry(usage=['bUsedWithFracturedMeshes'])
        row = offer.row(e, 'fracturing', 'lwr')
        fit = material_fit.fitness(e, 'fracturing', 'lwr')
        self.assertEqual((row['status'], row['code'], row['why']), ('refused', 'no-static-lighting', fit['reasons'][0]['words']))
        row = offer.row(entry(usage=None), 'ground', 'lwr')
        self.assertEqual((row['status'], row['code']), ('unknown', 'usage-unknown'))

    def test_the_list_offered_first_by_kind_then_name_a_maps_own_instance_left_out(self):
        index = dict(materials=[
            entry(path='Kit.Materials.Zinc_Metal', textures=[], swatch=None), entry(path='Kit.Materials.Old_Brick'),
            entry(path='Kit.Materials.Grey_Brick', usage=['bUsedWithFracturedMeshes']),
            entry(path='Kit.Materials.Alpha_Brick'), entry(path='TheWorld.PersistentLevel.MIC_Brick')])
        got = offer.offer(index, 'wall', 'lwr')
        self.assertEqual((got['on'], got['use'], got['total'], got['offered'], got['refused'], got['levelOwn']),
                         ('wall', 'fracturing', 4, 3, 1, 1))
        self.assertEqual([r['path'] for r in got['rows']], ['Kit.Materials.Alpha_Brick', 'Kit.Materials.Old_Brick',
                                                             'Kit.Materials.Zinc_Metal', 'Kit.Materials.Grey_Brick'])
        counts = {k['key']: k['count'] for k in got['kinds']}
        self.assertEqual((counts['brick'], counts['metal'], counts['stone']), (2, 1, 0))
        self.assertEqual([k['key'] for k in got['kinds']], [k for k, _ in offer.KINDS])
        self.assertEqual(offer.offer(index, 'ground', 'lwr')['use'], 'ground')
        with self.assertRaises(ValueError):
            offer.offer(index, 'walls')

    def test_a_few_paths_judged_one_no_map_holds_refused(self):
        index = dict(materials=[entry(), entry(path='TheWorld.PersistentLevel.MIC_7', restrictions=[
            dict(code='level', words="a map's own instance")])])
        got = offer.judged(index, 'floor', [ENTRY['path'], 'No.Such.Path', 'TheWorld.PersistentLevel.MIC_7'], 'lwr')
        self.assertEqual(got[ENTRY['path']]['status'], 'offered')
        self.assertEqual((got['No.Such.Path']['status'], got['No.Such.Path']['code']), ('refused', 'not-indexed'))
        self.assertEqual((got['TheWorld.PersistentLevel.MIC_7']['status'], got['TheWorld.PersistentLevel.MIC_7']['code']),
                         ('refused', 'level'))


class Mine(unittest.TestCase):
    """The library's materials made from pictures beside the game's (stage L4a): each judged for the piece's kind by
    the Build's own table of its base, with its repeat, mapping, zone form and weight once a map."""

    def setUp(self):
        import shutil
        import tempfile
        sys.path.insert(0, str(HERE.parents[1] / 'tests'))
        import shared_fixtures as sf
        from asset_store import AssetStore
        self.temp = Path(tempfile.mkdtemp(prefix='material-offer-'))
        self.addCleanup(shutil.rmtree, self.temp, ignore_errors=True)
        self.store = AssetStore(self.temp / 'assets')
        sf.save_material(self.store, 'dado', name='Blue dado', surface='tile', mapping='along', repeat=[192, 192])
        sf.save_material(self.store, 'sand', name='Dune sand', surface='sand')

    def test_each_is_judged_for_the_kind_with_its_repeat_and_weight(self):
        rows = offer.mine(self.store, 'wall', self.temp / 'cache')
        self.assertEqual([(r['asset'], r['name'], r['kind'], r['tiling'], r['status'], r['evidence']) for r in rows],
                         [('dado', 'Blue dado', 'tiles', 'bands', 'offered', 'played'),
                          ('sand', 'Dune sand', 'earth', 'tiles', 'offered', 'played')])
        dado = rows[0]
        self.assertTrue(dado['mine'])
        self.assertEqual((dado['repeat'], dado['zone'], dado['base'].split('.')[-1], dado['phys'].split('.')[-1]),
                         ([192.0, 192.0], dict(material=dict(asset='dado', revision=1)), 'PROP_Objects', 'PM_Masonry'))
        self.assertEqual(dado['mapping'], dict(mode='size', u=192.0, v=192.0, world=True, modeV='fit'))
        self.assertEqual(dado['sample'], '/assets/materials/dado/sample.png')
        self.assertGreater(dado['weight']['memory'], 0)
        self.assertIsNone(offer.mine(None, 'wall'))
        with self.assertRaises(ValueError):
            offer.mine(self.store, 'walls')

    def test_a_use_whose_base_is_not_offered_is_refused_in_the_builds_words(self):
        import material_bases
        from unittest import mock
        with mock.patch.object(material_bases, 'offered', lambda key: False):
            rows = offer.mine(self.store, 'ground', self.temp / 'cache')
        self.assertEqual({(r['status'], r['code']) for r in rows}, {('refused', 'custom-material-use')})
        self.assertIn('not offered', rows[0]['why'])


if __name__ == '__main__':
    unittest.main()
