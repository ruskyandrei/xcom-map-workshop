"""Ground palettes and references via the same installed entry points as native strokes."""
import copy
import unittest
from types import SimpleNamespace

import edit_fixtures as ef
import map_doc
import model_assets
import paint_ops
import prefab_doc
import project_needs
import spine_fixtures as sf
import test_paint_commands as base
from test_placed_models import store_with_models
import shared_fixtures
import asset_pins
import asset_weight
import baked_paint
import surface_paint


ROCK = dict(mesh=surface_paint.ROCK_MESH, material=surface_paint.ROCK)
EARTH = dict(id='earth', source=dict(asset='gravel', revision=1))
TILED = dict(mode='tiled', layers=[EARTH])
BAKED = dict(mode='baked', layers=[dict(id='grass'), dict(EARTH, mapping=dict(mode='size', u=195, v=240, turn=31))])


class Palettes(unittest.TestCase):
    def setUp(self):
        self.assets = store_with_models(self)
        shared_fixtures.save_material(self.assets.store, 'gravel')
        self.scene = SimpleNamespace(origin=[0, 0, 0], dimensions=[27, 27, 8])

    def test_output_detail_is_a_single_owner_property_and_survives_new_strokes(self):
        for look, palette in [(base.LOOK, None), (ROCK, TILED)]:
            p = prefab_doc.Prefab('Path', [8, 8], base.pieces(), assets=self.assets)
            a = p.ground(dict(look, donor='field'), 0, 0, 0, 768, 768)
            fine = dict(op='detail', detail='fine')
            with self.assertRaises(ValueError):
                p.paint(a, fine)
            standard = p.paint(a, base.DAB, palette=palette)
            expected = copy.deepcopy(p.pieces)
            finer = p.paint(a, fine, dry_run=True)
            self.assertEqual(expected, p.pieces)
            self.assertGreater(finer['cost']['vertices'], standard['cost']['vertices'])
            self.assertEqual(p.paint(a, fine)['cost'], finer['cost'])
            self.assertFalse(p.paint(a, fine)['changed'])
            change = p.paint(a, dict(base.DAB, layer='leaves'))
            self.assertEqual(change['detail'], 'fine')
            self.assertEqual(change['cost']['strokes'], 2)
            self.assertEqual(paint_ops.inspect(p.pieces[0])['detail'], 'fine')
            for bad in [dict(fine, detail='unknown'), dict(fine, seed=4)]:
                with self.assertRaises(ValueError):
                    p.paint(a, bad)
            if not palette:
                with self.assertRaisesRegex(ValueError, 'standard'):
                    p.paint(a, dict(op='palette'), palette=BAKED)
            self.assertEqual(p.paint(a, dict(fine, detail='coarse'))['detail'], 'coarse')
            self.assertEqual(p.paint(a, dict(fine, detail='standard'))['detail'], 'standard')

    def test_tiled_sources_survive_followup_erase_dry_run_and_dependencies(self):
        p = prefab_doc.Prefab('Quarry', [8, 8], base.pieces(), assets=self.assets)
        actor = p.ground(dict(ROCK, donor='field'), 0, 0, 0, 768, 768)
        preview = p.paint(actor, base.DAB, palette=TILED, dry_run=True)
        self.assertNotIn('surfacePaint', p.pieces[0])
        self.assertEqual(preview['dependencies'][0]['current'], 1)
        self.assertEqual(p.paint(actor, base.DAB, palette=TILED)['palette'], preview['palette'])
        p.paint(actor, dict(op='erase', paths=base.DAB['paths']))
        doc = p.document()
        self.assertEqual(paint_ops.inspect(doc['pieces'][0])['palette'], preview['palette'])
        self.assertEqual(asset_pins.references(doc), {('material', 'gravel'): [1]})
        self.assertEqual(project_needs.pictured_requirements(doc)[0]['records'], 1)
        forecast = asset_weight.forecast_box(self.assets.store, self.assets.cache, doc)
        self.assertEqual(forecast['assets'][0]['id'], 'gravel')
        self.assertEqual(forecast['surfacePaint']['tiledInstances'], 1)
        self.assertEqual(forecast['surfacePaint']['tiledInstanceBytes'], 1333)
        p.paint(actor, dict(op='palette'), palette=dict(mode='tiled', layers=[dict(EARTH, id='grass')]))
        colour_only = asset_weight.forecast_box(self.assets.store, self.assets.cache, p.document())
        self.assertGreater(forecast['memory'], colour_only['memory'])
        self.assertGreater(colour_only['memory'], 0)
        p.paint(actor, dict(op='palette'), palette=dict(mode='tiled', layers=[]))
        self.assertFalse(asset_pins.references(p.document()))
        self.assertEqual(paint_ops.inspect(p.pieces[0])['cost']['strokes'], 2)

    def test_baked_grid_cost_mapping_and_no_mutation_on_unsupported_or_stale_inputs(self):
        d = map_doc.Doc(dict(id='demo'), self.scene, base.pieces(), assets=self.assets)
        a = d.ground(dict(base.LOOK, donor='field'), 'patch', 0, 0, 0, 1536, 1536)
        result = d.paint(a, base.DAB, snap='fine', palette=BAKED)
        self.assertEqual(result['cost']['pages'], 4)
        self.assertEqual(result['palette']['layers'][1]['mapping'], dict(mode='size', u=192, v=240, turn=30))
        self.assertEqual(BAKED['layers'][1]['mapping']['turn'], 31)
        d.paint(a, dict(op='fill', layer='grass'))
        before = copy.deepcopy(d.added)
        for palette in [TILED, dict(mode='baked', layers=[dict(id='grass'), dict(EARTH, source=dict(asset='gravel', revision=2))]),
                        dict(mode='baked', layers=[dict(id='grass'), dict(EARTH, source=dict(asset='missing', revision=1))]),
                        dict(mode='baked', layers=[EARTH]), dict(mode='baked', layers=[dict(id='grass'), dict(EARTH, bogus=1)])]:
            with self.subTest(palette=palette), self.assertRaises(ValueError):
                d.paint(a, base.DAB, palette=palette)
        self.assertEqual(d.added, before)
        doc = dict(added=d.added)
        forecast = asset_weight.forecast_box(self.assets.store, self.assets.cache, doc)
        self.assertEqual(forecast['assets'], [])
        measured = forecast['surfacePaint']
        self.assertEqual((measured['pages'], measured['pageBytes']), (4, 4 * 3 * baked_paint.BYTES))
        with self.assertRaises(ValueError):
            d.paint(a, dict(base.DAB, layer='leaves'))
        with self.assertRaisesRegex(ValueError, 'native or tiled'):
            d.paint(a, dict(op='detail', detail='fine'))
        d.paint(a, dict(op='reset'))
        self.assertFalse(asset_pins.references(doc))


class MapCLI(base.Workspace):
    def test_baked_save_dry_run_and_readback(self):
        library = ef.library()
        for look in (base.LOOK, ROCK):
            library.looks['ground'].append(dict(name='Ground test', mesh=look['mesh'], map=sf.MAP,
                                                actor='XComLevelActor_33', facts=dict(material=look['material'])))
        self.stand = sf.Stand(self, self.ws, library=library)
        _, saved = ef.fetched(self.ws, self.stand)
        pid = saved['id']
        assets = model_assets.Assets.of(self.ws)
        shared_fixtures.save_material(assets.store, 'gravel')
        tiled, = self.mm('looks', 'ground', 'tiled')['looks']
        self.assertEqual(tiled['material'], ROCK['material'])
        before = ef.copy_now(self.ws, pid)[1]
        changes = ef.change_list(self.ws, pid, 'gravel', [base.GROUND, dict(base.PAINT, palette=BAKED)])
        cmd = ('patch', 'apply', 'depot', ef.write_list(self.home, changes))
        preview = self.mm(*cmd, '--dry-run')
        self.assertEqual(ef.copy_now(self.ws, pid)[1], before)
        self.assertEqual(preview['paint'][0]['cost']['pages'], 1)
        target = self.mm(*cmd)['refs']['plot']
        self.assertTrue(self.mm(*cmd)['retried'])
        result = self.mm('paint', 'inspect', 'depot', target, '--at', '192.25', '96.5')
        self.assertEqual(result['dependencies'][0]['asset'], 'gravel')
        self.assertEqual(result['palette']['mode'], 'baked')
        self.assertEqual(result['sample']['weights']['earth'], .5)
        assets.store.delete('material', 'gravel')
        view = self.mm('paint', 'inspect', 'depot', target)
        self.assertIn('problem', view['dependencies'][0])
