"""A prefab written as a document (prefab_doc.py): records in prefab space as the editor writes them, nothing rounded,
ids and names kept on the object and the same from run to run, the document checked by the server's own rule before
it is sent, and saved with the revision the edit started from (a moved revision, a lost answer). On a scratch
computer with a stand-in editor; no game install is read."""
import json
import math

import mapmaking_fixtures as fx
import prefab_fixtures as pfx
from command_results import CONFLICT, Stop
import prefab_doc
import prefabs


def made(sources, name='Loading Dock', tiles=(6, 4), client=None, **more):
    return prefab_doc.Prefab(name, tiles, sources, client, **more)


def layout(p):
    """A little of everything: copies, an assembly, a tilted piece placed as its map has it, made pieces, a light, a
    spot, an effect, cover for the crates, a building and a group."""
    crates = p.copy('CrateA', 144.5, 96, 0, deg=37.25) + p.copy('CrateA', 240, 96, 0)
    car = p.copy('SedanA', 400, 250, 0, deg=90)
    sign = p.like('SignA', anchor=(1200, -340, 0), target=(96, 96, 0), deg=90)
    wall = p.wall(p.sources.look('wall', 'Depot Brick'), 0, 376, 0, 0, 576, openings=[(96, 192, 0, 200)])
    slab = p.slab(p.sources.look('slab', 'Depot Floor'), 0, 0, 204, 576, 384)
    ground = p.ground(p.sources.look('ground', 'Depot Dirt'), 0, 0, 0, 576, 384)
    lamp = p.point(288, 192, 220, (255, 214, 170), 1.2, 512)
    spot = p.spot(96, 96, 300, (255, 255, 255), 2, 600, 40, inner=10)
    smoke = p.effect(pfx.DONOR, 'Emitter_3', 300, 300, 0, deg=45, values={'scale': 1.5})
    block = p.cover('low', 96, 48, 0, 192, 96, on=crates)
    shed = p.building('Shed', [[[0, 0, -10, 576, 384, 204]], [[0, 0, 204, 576, 384, 460]]])
    held = p.group([wall, slab], buildings=[shed])
    return dict(crates=crates, car=car, sign=sign, wall=wall, slab=slab, ground=ground, lamp=lamp, spot=spot, smoke=smoke,
                block=block, shed=shed, held=held)


class Records(fx.Computer):
    def test_durability_on_prefab_pieces(self):
        p = made(pfx.kept_sources())
        p.copy('CrateA', 96, 96, durability=37)
        p.wall(p.sources.look('wall', 'Depot Brick'), 0, 376, 0, 0, 576, durability='indestructible')
        p.slab(p.sources.look('slab', 'Depot Floor'), 0, 0, 204, 576, 384, durability=100)
        p.copy('CrateA', 192, 96, durability='default')
        for invalid in (False, 0, 5.5, 2147483648):
            with self.assertRaisesRegex(ValueError, 'durability'):
                p.copy('CrateA', 0, 0, durability=invalid)
        doc = p.document()
        self.assertEqual([piece.get('durability') for piece in doc['pieces']], [37, 'indestructible', 100, None])
        self.assertNotIn('durability', doc['pieces'][-1])
        self.assertEqual(prefabs.validate(doc, doc['id']), [])
        body, door, glass = p.copy('SedanA', 384, 192, durability=25)
        p.durability(glass, 1)
        p.durability(body, 'default')
        self.assertEqual([r.get('durability') for r in p.document()['pieces'][-3:]], [None, None, 1])
        with self.assertRaisesRegex(ValueError, 'destructible'):
            p.durability(p.point(96, 96, 216, (100, 100, 100), 1, 200), 3)

    def test_a_document_the_server_takes_in_the_schema_it_writes(self):
        p = made(pfx.kept_sources())
        layout(p)
        d = p.document()
        self.assertEqual((d['schema'], d['schemaVersion'], d['floor']), (prefabs.SCHEMA, prefabs.SCHEMA_VERSION, {'tiles': [6, 4]}))
        self.assertEqual(prefabs.validate(d, d['id']), [])          # (no field the editor doesn't know)
        self.assertIsNone(d['mission'])
        self.assertTrue(all('id' not in piece for piece in d['pieces']))       # (a prefab's records have no id)
        self.assertEqual(d['donors'], [dict(package=pfx.DONOR, sha256=pfx.DONOR_SHA)])

    def test_places_and_turns_are_kept_as_given(self):
        p = made(pfx.kept_sources())
        out = layout(p)
        by = {piece['actor']: piece for piece in p.document()['pieces']}
        crate = by[out['crates'][0]]
        self.assertEqual(crate['location'], [144.5, 96, 0])
        self.assertEqual(crate['rotation'], [0, round(37.25 * 65536 / 360), 0])
        self.assertEqual(crate['from'], dict(package=pfx.DONOR, level='base', actor=pfx.P + 'XComDestructibleActor_7'))
        # an assembly: one link, its parts about the first part's pivot, its partner renamed with it
        body, door, glass = (by[a] for a in out['car'])
        self.assertEqual(body['prefab'], door['prefab'])
        self.assertTrue(body['prefab'].endswith(':PrefabInstance_4'))
        self.assertEqual(body['partner'], glass['actor'])
        self.assertEqual(door['location'], [400, 310, 10])       # (turned as its map has it: its offset kept)
        self.assertEqual(door['rotation'][1] - body['rotation'][1], 8192)
        # placed as its map has it about an anchor, turned a quarter there: its own tilt kept
        sign = by[out['sign'][0]]
        self.assertAlmostEqual(sign['location'][0], 96 - 40, places=3)     # (100, 40) from the anchor, turned a quarter: (-40, 100)
        self.assertAlmostEqual(sign['location'][1], 96 + 100, places=3)
        self.assertEqual(sign['location'][2], 120)
        self.assertEqual(sign['rotation'], [1820, 8192 + 16384, -910])
        # made pieces: numbers from the look, their donor the look's piece
        wall = by[out['wall']]
        self.assertEqual(wall['generated']['kind'], 'fracWall')
        self.assertEqual(wall['generated']['wall']['openings'], [dict(x0=96, x1=192, z0=0, z1=200)])
        self.assertEqual(wall['generated']['wall']['look'], dict(mesh='BrickWall256', measure=1))
        self.assertEqual(by[out['ground']]['generated']['ground']['look']['material'], 'Ground.Dirt')
        # lights in the prefab's order (their values before their pose), a spot pointing down
        self.assertEqual(list(by[out['lamp']]), ['actor', 'template', 'light', 'location', 'rotation'])
        self.assertEqual(by[out['spot']]['rotation'], [-16384, 0, 0])
        self.assertEqual(by[out['spot']]['light']['outerConeAngle'], 40)
        smoke = by[out['smoke']]
        self.assertEqual((smoke['kind'], smoke['effect'], smoke['rotation']), ('effect', {'scale': 1.5}, [0, 8192, 0]))
        self.assertEqual(by[out['block']]['cover'], dict(type='low', size=[192, 96], heights=[-12.0, 84.0]))

    def test_cover_rejects_invalid_dimensions_before_adding_a_piece(self):
        p = made(pfx.kept_sources())
        for kind, size, heights in [('block', 7.99, None), ('high', 96, [10, 11]), ('floor', 96, [0, 8])]:
            with self.assertRaises(ValueError):
                p.cover(kind, 0, 0, 0, size, 96, heights=heights)
        self.assertEqual(p.pieces, [])
        p.cover('block', 0, 0, 0, 8, 8.5)
        self.assertEqual(p.pieces[0]['cover']['size'], [8, 8.5])

    def test_groups_buildings_and_cover_with_its_crates(self):
        p = made(pfx.kept_sources())
        out = layout(p)
        d = p.document()
        shed = next(b for b in d['buildings'] if b['id'] == out['shed'])
        self.assertEqual(shed['floors'][1], dict(boxes=[[0, 0, 204, 576, 384, 460]]))
        groups = {g['id']: g for g in d['groups']}
        self.assertEqual(groups[out['held']]['members'], [dict(added=out['wall']), dict(added=out['slab']), dict(building=out['shed'])])
        pair = next(g for g in d['groups'] if g['id'] != out['held'])
        self.assertTrue(pair['breakTogether'])
        self.assertEqual({m['added'] for m in pair['members']}, {out['block'], *out['crates']})
        with self.assertRaises(ValueError):
            p.group([out['lamp']])          # (one member is no group)

    def test_the_same_layout_twice_is_the_same_document_and_two_prefabs_keep_apart(self):
        first, second = made(pfx.kept_sources()), made(pfx.kept_sources())
        other = made(pfx.kept_sources(), name='Other Dock')
        layout(first)
        other.copy('CrateA', 0, 0, 0)          # (made between them: changes neither)
        layout(second)
        self.assertEqual(json.dumps(first.document(), sort_keys=True), json.dumps(second.document(), sort_keys=True))
        self.assertNotEqual(first.id, other.id)
        self.assertEqual(other.document()['pieces'][0]['actor'], pfx.P + 'XComDestructibleActor_7_copy1')
        self.assertEqual(first.id, made(pfx.kept_sources()).id)        # (made from the name: the same each run)

    def test_what_the_server_would_refuse_is_named_before_anything_is_sent(self):
        p = made(pfx.kept_sources())
        p.point(0, 0, 0, (300, 0, 0), 1, 100)        # (a colour the light can't have)
        with self.assertRaises(ValueError) as caught:
            p.document()
        self.assertIn('colour', str(caught.exception))
        with self.assertRaises(ValueError):
            made(pfx.kept_sources()).document()        # (empty)
        with self.assertRaises(ValueError):
            made(pfx.kept_sources(), tiles=(0, 3))
        with self.assertRaises(ValueError):
            made(pfx.kept_sources()).cover('tall', 0, 0, 0, 96, 96)

    def test_a_cover_block_in_another_group_is_refused(self):
        p = made(pfx.kept_sources())
        crate = p.copy('CrateA', 48, 48, 0)
        block = p.cover('high', 0, 0, 0, 96, 96, on=crate)
        p.group([crate[0], p.point(0, 0, 100, (255, 255, 255), 1, 100)])
        with self.assertRaises(ValueError):
            p.document()
        self.assertTrue(block)


class Saving(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pfx.Stand(self, self.ws)

    def layout(self, **more):
        p = made(pfx.kept_sources(self.stand.client), client=self.stand.client, **more)
        self.stand.serve_prefab(p.id)
        layout(p)
        return p

    def test_a_new_prefab_is_saved_at_revision_0_then_over_its_own(self):
        p = self.layout()
        self.assertEqual(p.base_revision, 0)
        saved = p.save()
        self.assertEqual((saved['revision'], saved['tiles'], saved['problems']), (1, [6, 4], []))
        put = self.stand.asked('PUT', '/prefabs/')[-1][2]
        self.assertEqual(put['expectedRevision'], 0)
        self.assertEqual(self.stand.prefabs.load(p.id)['name'], 'Loading Dock')
        again = self.layout()
        self.assertEqual((again.id, again.base_revision), (p.id, 1))      # (the library's prefab of that name)
        self.assertEqual(again.save()['revision'], 2)
        # the prefab it replaced is kept where the generator's run says
        kept = self.layout(keep=self.home / 'run')
        kept.save()
        self.assertEqual(json.loads((self.home / 'run' / ('prefab-%s-before.json' % p.id)).read_text(encoding='utf-8'))['revision'], 2)

    def test_a_prefab_saved_meanwhile_is_a_conflict_not_overwritten(self):
        p = self.layout()
        p.save()
        late = self.layout()                    # (its edit starts from revision 1)
        self.stand.prefabs.save(p.id, dict(self.stand.prefabs.load(p.id), name='Loading Dock'), 1)     # (saved by hand)
        with self.assertRaises(Stop) as caught:
            late.save()
        self.assertEqual((caught.exception.status, caught.exception.code), (CONFLICT, 'prefab-moved'))
        self.assertEqual(self.stand.prefabs.load(p.id)['revision'], 2)

    def test_a_lost_answer_is_read_back_and_never_sent_again(self):
        p = self.layout()
        self.stand.client.lose[('PUT', prefab_doc.prefab_path(p.id))] = 1
        saved = p.save()
        self.assertEqual(saved['revision'], 1)
        self.assertIn('lost', saved['problems'][0])
        self.assertEqual(len(self.stand.asked('PUT', '/prefabs/')), 1)

    def test_what_the_measure_says_is_told(self):
        p = self.layout()
        self.stand.size = dict(bounds=[-576, 0, -16, 576, 875, 256], tiles=[12, 10], unknown=[pfx.P + 'XComDestructibleActor_7_copy1'],
                               outside=['Shed'], warnings=[], errors=[], supported=True, verified=False)
        saved = p.save()
        self.assertEqual(saved['unknown'], [pfx.P + 'XComDestructibleActor_7_copy1'])
        words = ' '.join(saved['problems'])
        self.assertIn('can\'t be measured', words)
        self.assertIn('the server measures it 12 by 10 tiles', words)

    def test_a_layout_past_its_footprint_is_said(self):
        p = made(pfx.kept_sources(self.stand.client), client=self.stand.client, tiles=(2, 2))
        self.stand.serve_prefab(p.id)
        p.copy('CrateA', 300, 48, 0)
        self.assertIn('outside the 2 by 2 tiles', p.save()['problems'][0])

    def test_saving_needs_the_server(self):
        p = made(pfx.kept_sources())
        p.copy('CrateA', 48, 48, 0)
        with self.assertRaises(Stop):
            p.save()

    def test_the_generators_hook(self):
        class Ctx:
            sources, out = pfx.kept_sources(self.stand.client), self.home / 'run'
        p = prefab_doc.make(Ctx, 'Hooked', (2, 2))
        self.stand.serve_prefab(p.id)
        self.assertIs(p.client, self.stand.client)
        p.copy('CrateA', 48, 48, 0)
        self.assertEqual(p.save()['revision'], 1)


class TurnedBoxes(fx.Computer):
    def test_a_box_turned_a_quarter(self):
        box = prefab_doc.turned_box([0, 100, -10, 10, 0, 50], 1000, 2000, 5, 90)
        self.assertTrue(all(math.isclose(a, b, abs_tol=1e-9) for a, b in zip(box, [990, 1010, 2000, 2100, 5, 55])))
