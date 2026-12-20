"""A New map edited only through its original ground, on an isolated saved workspace."""
import contextlib
import copy
import uuid
from unittest import mock

import mapmaking_fixtures as fx
import edit_fixtures as ef
import spine_fixtures as sf
import game_scene
import map_doc
import map_runs
import map_settings
import new_map
import project_edits
import project_needs
import projects
import starter_paint_ops
import starter_surface
import workspace_server


TARGET = 'starter:ground'
TRACK = dict(op='paint', layer='earth', paths=[[[-1512.25, -480], [-984, -480]]], strength=0.5)


def make_blank():
    blank = dict(version=2, game='lwr', grid=[14, 16, 8], ground='flat', mission='Abduction',
                 inputs={k: 'a' * 64 for k in new_map.INPUTS})
    source = new_map._source(new_map.source_name(blank), sf.SHA)
    doc = sf.project_document(str(uuid.uuid4()), source=source, blankBase=blank,
                              mapIdentity=dict(mode='independent'), missions=[dict(record=0)])
    del doc['cleared']
    data = sf.scene_data(name=source['map'], origin=[-2112, -1344, 0], dimensions=blank['grid'])
    data.update(objects=[], buildings=[], materials={'1': dict(name='Grass_GreenYellow')},
                meshes={'1': dict(name=starter_surface.PLANE, vertices=24, triangles=12)})
    for i in range(4):
        actor = sf.P + 'XComLevelActor_%d' % (i + 1)
        data['objects'].append(dict(id=str(i), actor=actor, component=actor + '.StaticMeshComponent_2', layer='base',
                                    actorClass='XComLevelActor', mesh='1', location=starter_surface.centre([i % 2, i // 2]),
                                    materials=['1'], rotation=[0, 0, 0], scale=[1, 1, 1]))
    return doc, data


class StarterPaint(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.base, data = make_blank()
        self.scene = game_scene.Scene(data)
        self.pid = self.base['id']
        path = sf.write_scene(self.ws.cache, data, version=new_map.export.EXPORT_VERSION)
        (path.parent / new_map.RECEIPT).write_bytes(new_map._fingerprint(path.parent).encode('ascii'))
        self.store = projects.ProjectStore(self.ws.projects)
        self.store.save(self.pid, self.base, 0)
        self.folder = map_runs.MapFolder(self.ws, 'yard')
        map_runs.write_json(self.folder.base_file, self.base)
        self.folder.write_record(id=self.pid, name=self.base['name'], map=data['name'], sha256=sf.SHA)
        self.saves = 0

    def save_project(self, pid, body, revision, require):
        self.assertEqual(require, {'drafts': 'none'})
        self.saves += 1
        return self.store.save(pid, body, revision, require=require)

    def mm(self, *args, status=0):
        # Use the real store and prepared scene. No editor process or game is needed.
        with mock.patch.object(workspace_server, 'session', return_value=contextlib.nullcontext(self)):
            code, answer, err = sf.run_main(*args, '--workspace', self.ws.root)
        self.assertNotEqual(answer.get('data', {}).get('code'), 'internal', err)
        self.assertEqual(code, status, (answer, err))
        return answer['data']

    def path(self, name, *changes):
        return ef.write_list(self.home, ef.change_list(self.ws, self.pid, name, changes))

    def inspect(self, x=-1248, y=-480):
        return self.mm('paint', 'inspect', 'yard', TARGET, '--at', x, y)

    def test_generator_dry_run_uses_one_world_frame_and_preserves_the_recipe(self):
        d = map_doc.Doc(self.base, self.scene, None)
        before = copy.deepcopy(d.document())
        with self.assertRaises(ValueError):
            d.paint('starter', TRACK)
        with self.assertRaises(ValueError):
            d.set('starterSurface', {})
        preview = d.paint('starter', TRACK, assign=True, dry_run=True, snap='tile')
        self.assertEqual(d.document(), before)
        self.assertEqual(preview['cost']['blocks'], 4)
        self.assertEqual(preview['bounds'], [-2112, -1344, -768, 192])
        applied = d.paint('starter', TRACK, assign=True, snap='tile')
        self.assertEqual(applied['stroke']['paths'], [[[-1512.25, -480], [-936.25, -480]]])
        applied['stroke']['paths'].clear()
        doc = d.document()
        self.assertEqual(doc['added'], [])
        self.assertEqual(doc['overrides'], [])
        self.assertEqual(doc['blankBase'], before['blankBase'])
        self.assertTrue(doc['starterSurface']['surfacePaint']['surfaces'][0]['strokes'][0]['paths'])
        self.assertIn('starterSurface', map_settings.NOT_SETTINGS)
        self.assertIn(starter_surface.HOLDER, [r['package'] for r in project_needs.requirements(doc) if r['role'] == 'donor'])
        d.paint('starter', dict(op='reset', restore=True))
        self.assertEqual(d.document(), before)

    def test_assignment_readback_retry_erase_reset_and_stock(self):
        info = self.inspect()
        self.assertEqual((info['assigned'], info['blocks'], info['sample']['red']), (False, 4, None))
        assign = dict(op='paint', target=TARGET, stroke=dict(op='assign'), was=dict(assigned=False))
        draw = dict(op='paint', target=TARGET, stroke=TRACK, was=dict(assigned=True))
        path = self.path('road', assign, draw)
        cmd = ('patch', 'apply', 'yard', path)
        preview = self.mm(*cmd, '--dry-run')
        self.assertEqual(self.saves, 0)
        self.assertTrue(preview['paint'][1]['assigned'])
        self.assertFalse(project_edits.Ledger(self.folder, 'road').path.exists())
        self.mm(*cmd)
        self.assertTrue(self.mm(*cmd)['retried'])
        self.assertEqual(self.saves, 1)
        saved = self.store.load(self.pid)
        self.assertEqual(saved['added'], [])
        self.assertEqual(saved['overrides'], [])
        self.assertEqual(saved['source'], self.base['source'])
        self.assertEqual(saved['starterSurface']['sourceSha256'], saved['source']['sha256'])
        self.assertEqual(self.inspect()['sample']['red'], 128)
        self.assertEqual(self.inspect()['cost']['strokes'], 1)
        forecast = self.mm('check', 'size', 'yard', '--forecast')['forecast']['surfacePaint']
        self.assertEqual(forecast['starter'], self.inspect()['forecast'])
        self.assertEqual(forecast['placements'], 4)
        self.assertEqual(forecast['extraVertices'], 4 * (1389 - 24))
        self.assertEqual(forecast['extraTriangles'], 4 * (2602 - 12))
        erase = dict(op='erase', paths=[[[-1248, -480]]])
        self.mm('patch', 'apply', 'yard', self.path('erase', dict(draw, stroke=erase)))
        self.assertEqual(self.inspect()['sample']['red'], 255)
        self.mm('patch', 'apply', 'yard', self.path('clear', dict(draw, stroke=dict(op='reset'))))
        self.assertEqual(self.store.load(self.pid)['starterSurface'], starter_surface.record(self.base))
        self.mm('patch', 'apply', 'yard', self.path('restore', dict(draw, stroke=dict(op='reset', restore=True))))
        self.assertNotIn('starterSurface', self.store.load(self.pid))

    def test_stale_draft_bad_target_and_precondition_never_persist_assignment(self):
        draw = dict(op='paint', target=TARGET, stroke=TRACK, assign=True)
        stale = self.path('road', draw)
        self.store.save_recovery(self.pid, dict(baseRevision=1))
        self.assertEqual(self.mm('patch', 'apply', 'yard', stale, status=3)['code'], 'draft')
        self.store.drop_recovery(self.pid)
        conflict = self.path('bad', draw, dict(draw, was=dict(assigned=False)))
        self.assertEqual(self.mm('patch', 'apply', 'yard', conflict, status=3)['code'], 'target-changed')
        invalid = self.path('unknown', draw, dict(draw, stroke=dict(op='fill', layer='other')))
        self.mm('patch', 'apply', 'yard', invalid, status=1)
        self.assertEqual(self.saves, 0)
        self.assertNotIn('starterSurface', self.store.load(self.pid))

    def test_deleted_block_remains_unpainted_on_restore(self):
        doc = copy.deepcopy(self.base)
        doc['overrides'] = [dict(target=dict(package=doc['source']['map'], level='base',
                                             actor=self.scene.s['objects'][0]['actor']), deleted=True)]
        d = map_doc.Doc(doc, self.scene, None)
        result = d.paint('starter', dict(op='fill', layer='earth'), assign=True)
        self.assertEqual(result['cost']['blocks'], 3)
        self.assertEqual(len(result['skipped']), 1)
        surface = d.document()['starterSurface']
        self.assertEqual(surface['surfacePaint']['surfaces'][0]['strokes'][0]['clip']['excluded'],
                         [[-2112, -1344, -1248, -480]])
        restored = dict(self.base, starterSurface=surface)
        for point, red in [([-1680, -912], 255), ([-1000, -912], 0)]:
            row = starter_paint_ops.inspect(restored, self.scene, point)
            self.assertEqual(row['sample']['red'], red)

    def test_an_old_grid_clip_ends_at_the_partial_edge_when_the_map_grows(self):
        d = map_doc.Doc(self.base, self.scene, None)
        fill = dict(op='fill', layer='earth', clip=dict(bounds=[-3000, -3000, 1000, 1000]))
        result = d.paint('starter', fill, assign=True)
        self.assertEqual(result['stroke']['clip']['bounds'], [-2112, -1344, -768, 192])
        d.set('stage', dict(grid=[20, 18, 8]))
        grown = starter_paint_ops.inspect(d.document(), self.scene, [-500, -1000])
        self.assertEqual((grown['blocks'], grown['sample']['red']), (6, 255))
        self.assertIn('starterSurface', d.document())
        d.set('stage', dict(grid=[20, 18, 8], ground=False))
        hidden = starter_paint_ops.inspect(d.document(), self.scene, [-230, -1000])
        self.assertEqual((hidden['blocks'], hidden['sample']['skipped']), (4, True))

    def test_stale_source_and_unverified_planes_refuse_the_whole_edit(self):
        for change in ('source', 'missing', 'rotation', 'unsupported', 'old-schema'):
            doc, scene = copy.deepcopy(self.base), copy.deepcopy(self.scene)
            if change == 'source':
                scene.s['source']['sha256'] = 'f' * 64
            elif change == 'missing':
                scene.s['objects'].pop()
            elif change == 'rotation':
                scene.s['objects'][0]['rotation'][1] = 16384
            elif change == 'unsupported':
                doc.pop('blankBase')
            else:
                doc['schemaVersion'] = 25
            d = map_doc.Doc(doc, scene, None)
            with self.subTest(change=change), self.assertRaises(ValueError):
                d.paint('starter', TRACK, assign=True)
            self.assertNotIn('starterSurface', d.document())
