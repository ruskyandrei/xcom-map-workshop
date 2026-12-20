"""Native paint via the installed commands and generators. No game or real editor needed."""
import copy
from types import SimpleNamespace
import unittest
import uuid

import mapmaking_fixtures as fx
import edit_fixtures as ef
import prefab_fixtures as pf
import spine_fixtures as sf
import map_doc
import map_runs
import paint_ops
import prefab_doc
import project_edits

MATERIAL = 'GroundForest.Materials.GroundForest_Dirt'
LOOK = dict(mesh='grassPlanes.grassPlaneFlat', material=MATERIAL)
GROUND = dict(op='ground', ref='plot', look=MATERIAL, at=[0, 3300, -32], size=[768, 768])
DAB = dict(op='paint', layer='earth', strength=0.5, paths=[[[192.25, 96.5]]])
PAINT = dict(op='paint', target='ref:plot', stroke=DAB)


def pieces():
    part = dict(sf.part('XComLevelActor_33', [0, 0, 0], cls='XComLevelActor'), package=sf.MAP)
    return dict(field=dict(parts=[part], packages={sf.MAP: sf.SHA}))


def prefab():
    return prefab_doc.Prefab('Dirt road', [8, 8], pieces())


def tile_patch():
    return dict(kind='ground', version=2,
                ground=dict(shape='patch', x0=0, x1=768, y0=0, y1=768, look=dict(LOOK, measure=1)))


class Generators(unittest.TestCase):
    def test_identical_map_and_prefab_with_snap_and_local_erase(self):
        scene = SimpleNamespace(origin=[0, 0, 0], dimensions=[27, 27, 8])
        d = map_doc.Doc(dict(id=str(uuid.uuid4())), scene, pieces())
        p = prefab()
        look = dict(LOOK, donor='field')
        road = dict(DAB, paths=[[[192.25, 96.5], [190, 99], [156.25, 156.5]]], size=[96.25, 149.5], turn=-7.5)
        results = []
        for maker, actor, records in [(d, d.ground(look, 'patch', 0, 0, 0, 768, 768), d.added),
                                      (p, p.ground(look, 0, 0, 0, 768, 768), p.pieces)]:
            preview = maker.paint(actor, road, snap='fine', dry_run=True)
            self.assertNotIn('surfacePaint', records[0])
            self.assertTrue(preview['dryRun'])
            got = maker.paint(actor, road, snap='fine')
            self.assertEqual(got['stroke']['paths'], [[[192.25, 96.5], [168.25, 168.5]]])
            self.assertEqual(got['stroke']['size'], [96, 144])
            self.assertEqual(got['stroke']['turn'], 0)
            self.assertGreater(got['cost']['vertices'], 20)
            got['stroke']['paths'][0][0][0] += 3
            self.assertEqual(records[0]['surfacePaint']['surfaces'][0]['strokes'][0], preview['stroke'])
            maker.paint(actor, dict(op='fill', layer='earth'))
            self.assertFalse(maker.paint(actor, dict(op='fill', layer='earth'))['changed'])
            erase = dict(op='erase', size=[21.3, 32.4], turn=17.25, paths=DAB['paths'])
            self.assertEqual(maker.paint(actor, erase, snap='off')['stroke']['size'], erase['size'])
            self.assertEqual(paint_ops.inspect(records[0], [192.25, 96.5])['sample']['red'], 255)
            self.assertEqual(paint_ops.inspect(records[0], [700, 40])['sample']['red'], 0)
            results.append(records[0]['surfacePaint'])
            maker.paint(actor, dict(op='reset'))
            self.assertNotIn('surfacePaint', records[0])
        self.assertEqual(results[0], results[1])

    def test_rejects_invalid_inputs_without_assigning_or_altering_the_look(self):
        p = prefab()
        actor = p.ground(dict(LOOK, donor='field'), 0, 0, 0, 768, 768)
        before = copy.deepcopy(p.pieces)
        for s in [dict(op='fill', layer='weeds'), dict(DAB, other=2), dict(DAB, size=[True, 96]),
                  dict(DAB, size=[4, 24]), dict(DAB, paths=[[['x', 1]]]), dict(DAB, strength=-1),
                  dict(op='reset', layer='earth'), dict(DAB, paths=[[[float('nan'), 5]]])]:
            with self.subTest(s=s), self.assertRaises(ValueError):
                p.paint(actor, s, snap='tile')
        self.assertFalse(p.paint(actor, dict(DAB, strength=0))['changed'])
        self.assertFalse(p.paint(actor, dict(DAB, paths=[[[5000, 5000]]]))['changed'])
        self.assertEqual(before, p.pieces)

    def test_tile_patch_converts_only_for_a_supported_effective_edit(self):
        p = prefab()
        actor = p.ground(dict(LOOK, donor='field'), 0, 0, 0, 768, 768)
        piece, = p.pieces
        piece['generated'] = tile_patch()
        before = copy.deepcopy(piece)
        self.assertTrue(p.paint(actor, DAB, dry_run=True)['upgrade'])
        for stroke in [dict(op='reset'), dict(op='erase', paths=DAB['paths']), dict(DAB, strength=0)]:
            self.assertFalse(p.paint(actor, stroke)['upgrade'])
        self.assertEqual(piece, before)
        for bad in [dict(shape='block', height=64), dict(look=dict(LOOK, measure=2)),
                    dict(look=dict(LOOK, measure=1, material='EarthElevation.Materials.GroundForest_Dirt')),
                    dict(x1=54.25), dict(x0=96), dict(y1=767.9998), dict(free=1), dict(z0=9, z1=25)]:
            piece['generated'] = tile_patch()
            piece['generated']['ground'].update(bad)
            with self.subTest(bad=bad), self.assertRaises(ValueError):
                p.paint(actor, DAB)
            self.assertEqual(piece['generated']['version'], 2)
            self.assertNotIn('surfacePaint', piece)
        piece['generated'] = tile_patch()
        self.assertTrue(p.paint(actor, DAB)['upgrade'])
        self.assertEqual(p.document()['pieces'][0]['generated']['version'], 5)


class Workspace(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()

    def mm(self, *argv, status=0):
        with self.stand.serving():
            code, answer, err = sf.run_main(*argv, '--workspace', self.ws.root)
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err)
        self.assertEqual(code, status, (answer, err))
        return answer['data']


class Map(Workspace):
    def setUp(self):
        super().setUp()
        library = ef.library()
        for mat in [MATERIAL, 'EarthElevation.Materials.GroundForest_Dirt']:
            library.looks['ground'].append(dict(name='Ground Forest Dirt', mesh=LOOK['mesh'], map=sf.MAP,
                                                actor='XComLevelActor_33', facts=dict(material=mat)))
        self.stand = sf.Stand(self, self.ws, library=library)
        self.folder, self.saved = ef.fetched(self.ws, self.stand)
        self.pid = self.saved['id']

    def path(self, name, items):
        return ef.write_list(self.home, ef.change_list(self.ws, self.pid, name, items))

    def test_dry_run_apply_retry_and_reset_via_inspect(self):
        looks = self.mm('looks', 'ground', 'ground', 'forest', 'dirt')['looks']
        allowed, = [row for row in looks if row['surfacePaint']['supported']]
        self.assertEqual((len(looks), allowed['material']), (2, MATERIAL))
        api = self.mm('api', 'paint')['methods']
        self.assertEqual({m['owner'] for m in api if m['name'] == 'paint'}, {'ctx.doc', 'p'})
        path = self.path('first', [GROUND, PAINT])
        before = ef.copy_now(self.ws, self.pid)[1]
        preview = self.mm('patch', 'apply', 'depot', path, '--dry-run')
        self.assertTrue(preview['dryRun'])
        self.assertTrue(preview['diff']['changes'])
        self.assertFalse(project_edits.Ledger(self.folder, 'first').path.exists())
        self.assertEqual(ef.copy_now(self.ws, self.pid)[1], before)
        made = self.mm('patch', 'apply', 'depot', path)
        self.assertEqual(made['paint'][0]['bounds'], preview['paint'][0]['bounds'])
        self.assertTrue(self.mm('patch', 'apply', 'depot', path)['retried'])
        target = made['refs']['plot']
        def sample():
            return self.mm('paint', 'inspect', 'depot', target, '--at', '192.25', '96.5')
        point = sample()['sample']
        self.assertEqual((point['red'], point['weights']['earth'], point['shaderContributions']), (128, 0.5, None))
        self.mm('patch', 'apply', 'depot', self.path('second', [dict(PAINT, target=target)]))
        self.assertEqual(sample()['sample']['red'], 64)
        self.mm('patch', 'apply', 'depot', self.path('reset', [dict(PAINT, target=target, stroke=dict(op='reset'))]))
        self.assertEqual(sample()['cost']['strokes'], 0)
        self.assertNotIn('surfacePaint', self.mm('inspect', 'depot', '--target', target)['records'][0])

    def test_one_invalid_stroke_rejects_the_entire_list(self):
        path = self.path('bad', [GROUND, PAINT, dict(PAINT, stroke=dict(DAB, layer='blue'))])
        before = ef.copy_now(self.ws, self.pid)[1]
        self.assertEqual(self.mm('patch', 'apply', 'depot', path, status=1)['code'], 'bad-paint')
        self.assertEqual(ef.copy_now(self.ws, self.pid)[1], before)
        self.assertFalse(project_edits.Ledger(self.folder, 'bad').path.exists())

    def test_saved_tile_drawn_patch_uses_the_catalogue_extents_on_first_paint_only(self):
        made = self.mm('patch', 'apply', 'depot', self.path('ground', [GROUND]))
        target = made['refs']['plot']
        doc = ef.copy_now(self.ws, self.pid)[0]
        piece = next(r for r in doc['added'] if r['id'] == target[6:])
        piece['generated'] = tile_patch()
        self.stand.projects.store.save(self.pid, project_edits.body_of(doc), doc['revision'])
        before = ef.copy_now(self.ws, self.pid)[1]
        inspected = self.mm('paint', 'inspect', 'depot', target)
        self.assertEqual((inspected['generatedVersion'], inspected['editVersion'], inspected['topZ']), (2, 5, 3))
        noop = self.path('noop', [dict(PAINT, target=target, stroke=dict(op='reset'))])
        self.assertFalse(self.mm('patch', 'apply', 'depot', noop)['changed'])
        path = self.path('paint', [dict(PAINT, target=target)])
        preview = self.mm('patch', 'apply', 'depot', path, '--dry-run')
        self.assertTrue(preview['paint'][0]['upgrade'])
        self.assertEqual(ef.copy_now(self.ws, self.pid)[1], before)
        self.assertTrue(self.mm('patch', 'apply', 'depot', path)['paint'][0]['upgrade'])
        saved = self.mm('inspect', 'depot', '--target', target)['records'][0]
        saved.pop('surfacePaint')
        piece['generated']['version'] = 5
        piece['generated']['ground'].update(free=1, z0=-5, z1=3)
        self.assertEqual(saved, piece)
        point = self.mm('paint', 'inspect', 'depot', target, '--at', '192.25', '96.5')
        self.assertEqual((point['generatedVersion'], point['sample']['red']), (5, 128))

    def test_reset_of_plain_patch_has_no_effect_and_mismatched_material_cannot_consume_the_list(self):
        made = self.mm('patch', 'apply', 'depot', self.path('new', [GROUND]))
        target = made['refs']['plot']
        before = ef.copy_now(self.ws, self.pid)[1]
        reset = self.path('noop', [dict(PAINT, target=target, stroke=dict(op='reset'))])
        self.assertFalse(self.mm('patch', 'apply', 'depot', reset, '--dry-run')['changed'])
        self.assertFalse(project_edits.Ledger(self.folder, 'noop').path.exists())
        incompatible = self.path('switch', [dict(PAINT, target=target),
                                             dict(op='material', target=target, zone='top', material='Dirt.Materials.Other')])
        self.mm('patch', 'apply', 'depot', incompatible, status=1)
        self.assertEqual(ef.copy_now(self.ws, self.pid)[1], before)
        self.assertFalse(project_edits.Ledger(self.folder, 'switch').path.exists())

    def test_saved_paint_forecast_counts_just_the_painted_copy(self):
        made = self.mm('patch', 'apply', 'depot', self.path('plots', [GROUND, PAINT, dict(GROUND, ref='plain', at=[800, 3300, -32])]))
        target = made['refs']['plot']
        cost = self.mm('paint', 'inspect', 'depot', target)['cost']
        with self.stand.serving():
            code, answer, _ = sf.run_main('check', 'size', 'depot', '--forecast', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        forecast = answer['data']['forecast']['surfacePaint']
        self.assertEqual((forecast['placements'], forecast['vertices'], forecast['triangles']),
                         (1, cost['vertices'], cost['triangles']))
        self.assertEqual((forecast['extraVertices'], forecast['extraTriangles']), (cost['vertices'] - 20, cost['triangles'] - 10))
        self.assertIn('Painted ground on 1 patch', answer['summary'])


class SavedPrefab(Workspace):
    def setUp(self):
        super().setUp()
        self.stand = pf.Stand(self, self.ws)
        p = prefab()
        for x in (0, 384):
            p.ground(dict(LOOK, donor='field'), x, 0, 0, 384, 768)
        self.doc = self.stand.add_prefab(p.document())
        self.id = self.doc['id']
        self.routes = self.stand.editor.routes
        self.draft = ('GET', '/prefabs/%s/recovery.json' % self.id)
        self.routes[self.draft] = lambda _: None
        self.routes[('POST', '/prefabs/import')] = lambda req: self.stand.prefabs.import_file(
            req['document'], req['clash'], req['expectedRevision'], req['require'])
        self.target = 'piece:' + self.doc['pieces'][0]['actor']

    def test_interrupted_acknowledgement_recovers_without_applying_half_strength_twice(self):
        metadata = self.mm('paint', 'inspect', self.id, '--prefab')
        row = metadata['copy']
        changes = dict(format='mapmaker-changes', version=1, project=row['project'], operation='once',
                       copy=dict(sha256=row['sha256'], revision=row['revision']), changes=[dict(PAINT, target=self.target)])
        cmd = ('paint', 'apply', self.id, ef.write_list(self.home, changes), '--prefab')
        self.assertTrue(self.mm(*cmd)['saved'])
        path = self.ws.state / 'prefab-edits' / self.id / 'paint-once.json'
        record = map_runs.read_json(path)
        record.pop('revision')
        map_runs.write_json(path, dict(record, state='pending'))
        self.assertTrue(self.mm(*cmd)['retried'])
        self.assertEqual(map_runs.read_json(path)['state'], 'done')
        self.assertEqual(len(self.stand.asked('POST', '/prefabs/import')), 1)
        point = self.mm('paint', 'inspect', self.id, self.target, '--prefab', '--at', '192.25', '96.5')
        self.assertEqual(point['sample']['weights']['earth'], 0.5)
        ef.write_list(self.home, dict(changes, changes=[dict(PAINT, target=self.target, stroke=dict(op='reset'))]))
        self.assertEqual(self.mm(*cmd, status=3)['code'], 'operation-reused')

    def test_generated_prefab_reconciliation_rejects_another_paint_save_at_the_same_pose(self):
        candidate = copy.deepcopy(self.doc)
        paint_ops.apply(candidate['pieces'][0], DAB, 'off')
        self.assertFalse(prefab_doc.same_pieces(self.doc, candidate))
        self.assertTrue(prefab_doc.same_pieces(copy.deepcopy(candidate), candidate))

    def test_conditioned_prefab_write_checks_draft_and_protects_the_neighbour(self):
        metadata = self.mm('paint', 'inspect', self.id, '--prefab')
        self.assertIn(self.target, metadata['targets'])
        row = metadata['copy']
        changes = dict(format='mapmaker-changes', version=1, project=row['project'], operation='wear',
                       copy=dict(sha256=row['sha256'], revision=row['revision']), changes=[dict(PAINT, target=self.target)])
        cmd = ('paint', 'apply', self.id, ef.write_list(self.home, changes), '--prefab')
        self.assertTrue(self.mm(*cmd, '--dry-run')['changed'])
        self.routes[self.draft] = lambda _: dict(owner='test')
        self.mm(*cmd, status=3)
        self.assertEqual(self.stand.prefabs.load(self.id), self.doc)
        self.routes[self.draft] = lambda _: None
        self.assertTrue(self.mm(*cmd)['saved'])
        self.assertTrue(self.mm(*cmd)['retried'])
        self.assertEqual(len(self.stand.asked('POST', '/prefabs/import')), 1)
        saved = self.stand.prefabs.load(self.id)
        self.assertEqual(saved['pieces'][1], self.doc['pieces'][1])
        self.assertEqual(saved['revision'], self.doc['revision'] + 1)
        data = self.mm('paint', 'inspect', self.id, self.target, '--prefab', '--at', '192.25', '96.5')
        self.assertEqual(data['sample']['red'], 128)
        ef.write_list(self.home, dict(changes, operation='other'))
        self.assertEqual(self.mm(*cmd, status=3)['code'], 'copy-moved')
