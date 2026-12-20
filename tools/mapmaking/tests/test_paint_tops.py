"""The same commands and API select ground shell charts and breakable floor tops."""
import copy
import unittest
from types import SimpleNamespace

import edit_fixtures as ef
import map_doc
import paint_ops
import prefab_doc
import prefab_fixtures as pf
import spine_fixtures as sf
import test_paint_commands as base
import slab_paint


def floor_sources(mesh):
    donor = slab_paint.FLOORS[mesh]
    part = sf.part(donor['actor'], [0, 0, 0], cls='XComFracLevelActor')
    part.update(component=part['actor'] + '.' + donor['component'], package=donor['package'])
    return dict(floor=dict(parts=[part], packages={donor['package']: sf.SHA}))


def stacked():
    part = dict(kind='plate', outline=[[0, 0], [384, 0], [384, 384], [0, 384]], z0=-8, z1=32)
    return dict(role='ground', skins=[dict(look=base.LOOK, map=dict(mode='flat', repeat=192), colour='0000ff00')],
                parts=[part, dict(part, at=[0, 0, 128])])


class Tops(unittest.TestCase):
    def test_floor_binding_and_distinct_wear_recipes(self):
        for mesh, layer, red in [(slab_paint.WOOD, 'char', 0), (slab_paint.TILE, 'clean', 255)]:
            scene = SimpleNamespace(origin=[0, 0, 0], dimensions=[27, 27, 8])
            for maker in [map_doc.Doc(dict(id='test'), scene, floor_sources(mesh)),
                          prefab_doc.Prefab('Wear', [8, 8], floor_sources(mesh))]:
                with self.subTest(mesh=mesh, maker=maker):
                    actor = maker.slab(dict(mesh=mesh, donor='floor'), 0, 0, 0, 768, 768)
                    piece = (maker.pieces if hasattr(maker, 'pieces') else maker.added)[0]
                    before = copy.deepcopy(piece)
                    op = dict(base.DAB, layer=layer, strength=1)
                    preview = maker.paint(actor, op, dry_run=True)
                    self.assertGreater(preview['cost']['triangles'], 0)
                    self.assertEqual(piece, before)
                    maker.paint(actor, op)
                    point = paint_ops.inspect(piece, [192.25, 96.5])
                    self.assertEqual(point['sample']['red'], red)
                    self.assertEqual(point['support']['layers'], [layer])
                    for bad in [base.DAB, dict(op='smooth', paths=base.DAB['paths'])]:
                        with self.assertRaises(ValueError):
                            maker.paint(actor, bad)
                    maker.paint(actor, dict(op='reset'))
                    self.assertEqual(piece, before)
                    piece['components'][0] += '_other'
                    with self.assertRaises(ValueError):
                        maker.paint(actor, op)

    def test_stacked_shell_charts_do_not_share_undo_or_paint(self):
        p = base.prefab()
        actor = p.shell('field', stacked(), 0, 0, 0)
        with self.assertRaisesRegex(ValueError, 'chart'):
            p.paint(actor, base.DAB)
        charts = paint_ops.inspect(p.pieces[0])['charts']
        for c in charts:
            p.paint(actor, dict(op='fill', layer='earth'), chart=c['chart'])
        self.assertEqual(paint_ops.inspect(p.pieces[0])['cost']['strokes'], 2)
        p.paint(actor, dict(op='reset'), chart=charts[0]['chart'])
        saved = p.document()['pieces'][0]
        for c, red in zip(charts, [255, 0]):
            self.assertEqual(paint_ops.inspect(saved, [96, 96], c['chart'])['sample']['red'], red)


class PrefabCLI(base.Workspace):
    def test_verified_floor_donors_in_ordinary_look_search(self):
        library = ef.library()
        for mesh, floor in slab_paint.FLOORS.items():
            library.looks.setdefault('slabs', []).append(dict(name=mesh, mesh=mesh, map=floor['package'], actor=floor['actor']))
        self.stand = sf.Stand(self, self.ws, library=library)
        rows = self.mm('looks', 'slab', 'paint')['looks']
        self.assertEqual({r['surfacePaint']['layers'][0] for r in rows}, {'clean', 'char'})

    def test_saved_shell_discover_and_address_one_of_two_tops(self):
        self.stand = pf.Stand(self, self.ws)
        p = base.prefab()
        target = 'piece:' + p.shell('field', stacked(), 0, 0, 0)
        doc = self.stand.add_prefab(p.document())
        routes = self.stand.editor.routes
        routes[('GET', '/prefabs/%s/recovery.json' % doc['id'])] = lambda _: None
        routes[('POST', '/prefabs/import')] = lambda req: self.stand.prefabs.import_file(
            req['document'], req['clash'], req['expectedRevision'], req['require'])
        cmd = ('paint', 'inspect', doc['id'], target, '--prefab')
        info = self.mm(*cmd)
        lower, upper = [c['chart'] for c in info['charts']]
        row = info['copy']
        changes = dict(format='mapmaker-changes', version=1, project=row['project'], operation='peak',
                       copy=dict(sha256=row['sha256'], revision=row['revision']),
                       changes=[dict(op='paint', target=target, chart=upper, stroke=dict(op='fill', layer='earth'))])
        apply = ('paint', 'apply', doc['id'], ef.write_list(self.home, changes), '--prefab')
        self.assertEqual(self.mm(*apply, '--dry-run')['paint'][0]['chart'], upper)
        self.assertTrue(self.mm(*apply)['saved'])
        self.assertTrue(self.mm(*apply)['retried'])
        for chart, red in [(lower, 255), (upper, 0)]:
            data = self.mm(*cmd, '--chart', chart, '--at', '192', '192')
            self.assertEqual(data['sample']['red'], red)
