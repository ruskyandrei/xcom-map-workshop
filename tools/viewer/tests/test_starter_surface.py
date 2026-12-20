"""Starter ground retains its identity, edits and full per-placement colour arrays."""
from concurrent.futures import ThreadPoolExecutor
from copy import deepcopy
from pathlib import Path
import tempfile
import unittest
from unittest import mock

from viewer_fixtures import ID, OTHER, document
import native_copy
import new_map
import projects
import starter_draw as draw
import starter_preview as preview
import starter_surface as surface
import surface_paint


def fixture():
    recipe = dict(version=2, game='lwr', ground='flat', mission='Abduction', grid=[9, 9, 8],
                  inputs={'CB2_MP_Blank': 'a'*64, 'URB_Bar': 'b'*64})
    name = new_map.source_name(recipe)
    source = new_map._source(name, 'c'*64)
    doc = document(source=source, blankBase=recipe, mapIdentity=dict(mode='independent'), overrides=[])
    doc['starterSurface'] = surface.record(doc)
    doc['stage'] = dict(grid=[19, 10, 8])
    stroke = dict(op='paint', layer='earth', size=[240, 240], shape='ellipse', paths=[[[-1248, -480]]],
                  hardness=.5, turn=0, strength=1, seed=71, clip=dict(bounds=surface.bounds(doc)))
    doc['starterSurface']['surfacePaint'] = surface_paint.record([stroke])
    scene = dict(name=name, source=source, tileGrid=dict(origin=[*surface.ORIGIN, 0], size=[96, 96, 64],
                 dimensions=recipe['grid']), meshes=dict(m=dict(name=surface.PLANE, vertices=24, triangles=12)),
                 objects=[dict(layer='base', actor='actor', actorClass='XComLevelActor', component='actor.floor',
                               location=surface.centre((0, 0)), rotation=[0]*3, scale=[1]*3, mesh='m', materials=['mat'])])
    return doc, scene


class StarterGround(unittest.TestCase):
    def test_save_and_recovery(self):
        doc, _ = fixture()
        with tempfile.TemporaryDirectory() as tmp:
            store = projects.ProjectStore(Path(tmp))
            store.save(ID, doc, 0)
            self.assertEqual(store.load(ID)['starterSurface'], doc['starterSurface'])
            draft = dict(owner=OTHER, schemaVersion=26, baseRevision=1, overrides=[], added=[],
                         starterSurface=surface.record(doc))
            store.save_recovery(ID, draft)
            self.assertEqual(store.recovery(ID)['starterSurface'], surface.record(doc))
            with self.assertRaisesRegex(projects.ProjectError, 'schema 26'):
                store.save_recovery(ID, dict(draft, schemaVersion=25))
            with self.assertRaises(projects.ProjectError):
                store.save(ID, dict(doc, schemaVersion=25), 1)

    def test_source_and_material_are_bound(self):
        doc, scene = fixture()
        for key, value in [('sourceSha256', 'd'*64), ('materials', {}), ('surfacePaint', None), ('other', True)]:
            with self.subTest(key=key), self.assertRaises(ValueError):
                surface.validate(dict(doc, starterSurface=dict(doc['starterSurface'], **{key: value})))
        with self.assertRaisesRegex(ValueError, 'LWR'):
            recipe = dict(doc['blankBase'], game='ew')
            surface.record(dict(doc, blankBase=recipe, source=new_map._source(new_map.source_name(recipe), 'c'*64)))
        with self.assertRaisesRegex(ValueError, 'source'):
            surface.layout(doc, dict(scene, name='other'))
        with self.assertRaisesRegex(ValueError, 'duplicate'):
            surface.layout(doc, dict(scene, objects=scene['objects']*2))
        with self.assertRaisesRegex(ValueError, 'moved'):
            scene['objects'][0]['location'][0] += 1
            surface.layout(doc, scene)

    def test_resize_and_detach(self):
        doc, scene = fixture()
        layout = surface.layout(doc, scene)
        self.assertEqual(len(layout['blocks']), 6)
        self.assertEqual(surface.forecast(doc), layout['forecast'])
        self.assertEqual(layout['blocks'][-1]['clip'], [-384, -480, -288, -384])
        self.assertIsNone(layout['blocks'][-1]['actor'])
        self.assertEqual(len(surface.layout(dict(doc, stage=None), scene)['blocks']), 1)
        target = dict(package=scene['name'], actor='actor', level='base')
        for change in [dict(location=[-1680.001, -912, 0]), dict(sizeBy=[1, 2, 1]), dict(deleted=True),
                       dict(flags=dict(floor=False)), dict(rotation=[1, 2, 3])]:
            result = surface.layout(dict(doc, overrides=[dict(target=target, **change)]), scene)
            self.assertEqual(len(result['skipped']), 1)
            self.assertEqual(result['skipped'][0]['block'], [0, 0])
            self.assertTrue(result['skipped'][0]['reason'])
        self.assertFalse(surface.layout(dict(doc, cleared=True), scene)['blocks'])
        doc.pop('starterSurface')
        self.assertFalse(surface.layout(doc, scene)['assigned'])

    def test_shared_corners_skip_and_half_float_phase(self):
        doc, scene = fixture()
        layout = surface.layout(doc, scene)
        areas = draw.regions(doc['starterSurface'], layout['bounds'])
        phases = set()
        for block, vertex in zip([layout['blocks'][i] for i in [0, 1, 3, 4]], [6, 5, 7, 4]):
            data = draw.colours(block, draw.local_strokes(block, areas))
            self.assertEqual(len(data), 4 * surface.VERTICES)
            self.assertEqual(data[vertex*4:vertex*4+4], bytes(4))
            self.assertEqual(data[:16], draw.WHITE * 4)
            self.assertEqual(data[32:96], draw.WHITE * 16)
            u, v = draw.phase(block)
            phases.add((u, v))
            self.assertEqual((u + (-480 - block['bounds'][1])/192) % 1, 0)
            self.assertEqual((v - (-1248 - block['bounds'][0])/192) % 1, 0)
        self.assertEqual(len(phases), 4)
        block = layout['blocks'][0]
        areas[0][0]['clip']['excluded'] = [block['bounds']]
        surface.validate(doc)
        self.assertEqual(draw.local_strokes(block, areas), [])
        self.assertNotEqual(draw.local_strokes(layout['blocks'][1], areas), [])

    def test_starter_leaves_keep_the_grass_underneath_across_all_four_corners(self):
        doc, scene = fixture()
        top = doc['starterSurface']
        stroke = dict(top['surfacePaint']['surfaces'][0]['strokes'][0], layer='leaves')
        top['surfacePaint'] = surface_paint.record([stroke])
        layout = surface.layout(doc, scene)
        areas = draw.regions(top, layout['bounds'])
        for index, vertex in zip([0, 1, 3, 4], [6, 5, 7, 4]):
            block = layout['blocks'][index]
            data = draw.colours(block, draw.local_strokes(block, areas))
            self.assertEqual(data[4*vertex:4*vertex+4], bytes([0, 255, 255, 0]))
            self.assertEqual(data[32:96], draw.WHITE * 16)

    def test_preview_reuses_unpainted_phases_across_threads(self):
        doc, scene = fixture()
        doc['stage']['grid'] = [54, 54, 8]
        self.addCleanup(preview._read.cache_clear)
        self.addCleanup(preview._encoded.cache_clear)
        request = dict(document=doc)
        with mock.patch.object(preview, '_source', return_value=(scene, object(), [])), \
                mock.patch.object(preview, '_encoded', side_effect=lambda _, phase, data: (phase, data)):
            blocks = preview.layout(request, 'game', 'folder', 'cache')['blocks']
            self.assertEqual(len({b['preview'] for b in blocks}), 8)
            def request_one(block):
                return preview.glb(dict(request, block=block['block']), 'game', 'folder', 'cache')

            with ThreadPoolExecutor(max_workers=4) as pool:
                data = list(pool.map(request_one, blocks))
            self.assertEqual(len(set(data)), 8)
            before = [b['preview'] for b in blocks]
            other = deepcopy(doc)
            other['starterSurface']['surfacePaint']['surfaces'][0]['strokes'][0]['strength'] = .25
            after = preview.layout(dict(document=other), 'game', 'folder', 'cache')['blocks']
            self.assertEqual(sum(a != b['preview'] for a, b in zip(before, after)), 4)
            with self.assertRaisesRegex(ValueError, 'active starter'):
                request_one(dict(block=[6, 6]))

    def test_paint_only_is_a_native_edit(self):
        state = native_copy.edit_state('in', 'out', 'map', {'starterGround': {'actors': ['TheWorld.A']}})
        self.assertFalse(state.copies)
        self.assertEqual(state.starter_actors, ('TheWorld.A',))
        self.assertTrue(state.has_edit())
