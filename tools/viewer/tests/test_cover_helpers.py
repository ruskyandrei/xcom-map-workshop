"""Long War's hidden cover blocks and the map pieces they stand in (cover_helpers.py; KNOWN-BUGS.md KB-39, F-265)."""
import json
import os
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'editor'))
import cover_helpers  # noqa: E402

PL = 'TheWorld.PersistentLevel.'
BAR_SHA = 'a3ae5a73457c3c3f3e490fde9e1ad935f667c4843792fc8d140abc66878e09b5'
COVERS = dict(collides=True, roles=dict(cover='on'))


def piece(name, at, mesh='box', cover='on', **extra):
    return dict(dict(actor=PL + name, actorClass='XComDestructibleActor', sourcePackage='URB_Bar', layer='base',
                     location=list(at), rotation=[0, 0, 0], scale=[1, 1, 1], mesh=mesh,
                     pieceFlags=dict(collides=True, roles=dict(cover=cover))), **extra)


def block(name, at, mesh='high', **extra):
    return dict(dict(actor=PL + name, actorClass='XComLevelActor', sourcePackage='patch_bar', layer='stream',
                     location=list(at), rotation=[0, 0, 0], scale=[1, 1, 1], mesh=mesh, hidden=True), **extra)


def scene(objects, blocks, spheres=()):
    # the meshes as the export gives them (bounds: origin, extent, radius); CoverPatch.High2x2 and highcover are
    # Long War's own, a dumpster 197 × 132 × 132 like the Bar's, a road plate and a fence
    meshes = {'high': dict(name='CoverPatch.High2x2', bounds=[0, 0, 0, 96, 96, 96, 166]),
              'tile': dict(name='CoverPatch.highcover', bounds=[48, -48, -96, 48, 48, 96, 117]),
              'floor': dict(name='CoverPatch.Floor', bounds=[48, -48, -1, 48, 48, 1, 68]),
              'wall': dict(name='CoverPatch.Wall', bounds=[48, 0, 48, 48, 1, 48, 68]),
              'box': dict(name='Dumpster_A.Meshes.Dumpster_A', bounds=[0, 0, 66, 98, 66, 66, 140]),
              'plate': dict(name='Roads.Meshes.Plate', bounds=[0, 0, 4, 200, 200, 4, 283])}
    return dict(name='URB_Bar', objects=objects, meshes=meshes,
                streams={'patch_bar': dict(kind='lwr', objects=blocks, rebuildSpheres=list(spheres)),
                         'URB_Bar_CNH': dict(kind='mission', objects=[dict(blocks[0], actor=PL + 'Mission_1')] if blocks else [])})


class RuleTests(unittest.TestCase):
    def test_a_block_stands_in_the_pieces_that_rise_through_it(self):
        dumpster = piece('XComDestructibleActor_61', (-2688, -1344, 0))
        found = cover_helpers.blocks(scene([dumpster], [block('XComLevelActor_1', (-2688, -1344, 4))],
                                           [dict(actor=PL + 'XComRebuildWorldDataVolume_1', centre=[-2528, -1280, 4], radius=455.5)]))
        self.assertEqual(len(found), 1)
        b = found[0]
        self.assertEqual((b['stream'], b['actor'], b['mesh'], b['cover'], b['tiles']),
                         ('patch_bar', PL + 'XComLevelActor_1', 'CoverPatch.High2x2', 'high', [2, 2]))
        self.assertEqual(b['box'], [-2784, -2592, -1440, -1248, -92, 100])
        self.assertEqual(b['pieces'], [PL + 'XComDestructibleActor_61'])
        self.assertEqual(b['reworked'], ['XComRebuildWorldDataVolume_1'])      # the battle reworks its tiles anyway
        self.assertEqual(cover_helpers.words(b), 'high cover, 2 × 2 tiles')
        # (a mission stream's piece on the mesh is none of Long War's: only patch levels count)
        self.assertEqual({x['stream'] for x in found}, {'patch_bar'})

    def test_what_a_block_does_not_stand_in(self):
        at = (-2688, -1344, 0)
        cases = [
            ('a piece that gives no cover by its flags (a fence, a trash pile)', piece('XComDestructibleActor_9', at, cover='off')),
            ('a piece that collides with nothing', dict(piece('XComDestructibleActor_9', at), pieceFlags=dict(collides=False, roles=dict(cover='on')))),
            ('the environment', piece('XComLevelActor_9', at, environment=True)),
            ('the backdrop', piece('XComLevelActor_9', at, sceneryRole='backdrop')),
            ('a volume', piece('XComLevelVolume_4', at, actorClass='XComLevelVolume')),
            ('a piece of a streamed level', piece('XComLevelActor_9', at, layer='stream', sourcePackage='patch_bar')),
            ('a flat piece under it (a road plate, a floor)', piece('XComLevelActor_9', at, mesh='plate')),
            ('a piece off to one side, covering less than a quarter of it', piece('XComDestructibleActor_9', (-2688 + 150, -1344, 0))),
            ('a piece wholly above it', piece('XComDestructibleActor_9', (-2688, -1344, 120))),
        ]
        for why, p in cases:
            with self.subTest(why):
                self.assertEqual(cover_helpers.blocks(scene([p], [block('XComLevelActor_1', (-2688, -1344, 4))])), [])
        # a quarter of it is enough (here 84 of its 192 across and 132 of them along: 0.30; 150 off, 0.16 above)
        side = piece('XComDestructibleActor_9', (-2688 + 110, -1344, 0))
        self.assertEqual(len(cover_helpers.blocks(scene([side], [block('XComLevelActor_1', (-2688, -1344, 4))]))), 1)

    def test_floors_unhidden_blocks_and_flat_walls_are_no_cover_blocks(self):
        dumpster = piece('XComDestructibleActor_61', (-2688, -1344, 0))
        for why, b in (('a hidden floor', block('XComLevelActor_2', (-2736, -1296, 60), mesh='floor')),
                       ('a block drawn in the game', block('XComLevelActor_3', (-2688, -1344, 4), hidden=False)),
                       ('a wall laid flat', block('XComLevelActor_4', (-2736, -1344, 60), mesh='wall', rotation=[0, 0, -16384]))):
            with self.subTest(why):
                self.assertEqual(cover_helpers.blocks(scene([dumpster], [b])), [])
        # standing, a wall is one, a tile wide, its cover not named
        found = cover_helpers.blocks(scene([dumpster], [block('XComLevelActor_4', (-2736, -1344, 10), mesh='wall')]))
        self.assertEqual(len(found), 1)
        self.assertEqual((found[0]['tiles'], cover_helpers.words(found[0])), ([0, 1], 'cover, 1 tile wide'))

    def test_the_meshes_kinds_as_the_page_reads_them(self):
        # the cases patch_rules.js coverKind meets too (patch_rules_test.mjs)
        cases = json.loads((HERE / 'patch_part_cases.json').read_text(encoding='utf-8'))['cases']
        for case in cases:
            with self.subTest(case['mesh']):
                self.assertEqual(cover_helpers.kind_of(case['mesh']), (case['block'], case['cover']))

    def test_stale_blocks_go_with_their_last_piece(self):
        van = [PL + 'XComDestructibleActor_101', PL + 'XComLevelActor_1']
        found = [dict(actor=PL + 'XComLevelActor_25', pieces=van), dict(actor=PL + 'XComLevelActor_3', pieces=[PL + 'XComDestructibleActor_62'])]
        self.assertEqual(cover_helpers.stale(found, {}), ([], []))
        out, held = cover_helpers.stale(found, {van[0]: 'deleted'})
        self.assertEqual((out, held), ([], [(found[0], [van[0]], [van[1]])]))
        out, held = cover_helpers.stale(found, {van[0]: 'deleted', van[1]: 'moved', PL + 'XComDestructibleActor_62': 'moved'})
        self.assertEqual((out, held), (found, []))
        self.assertEqual(cover_helpers.by_piece(found), {van[0]: [found[0]], van[1]: [found[0]], PL + 'XComDestructibleActor_62': [found[1]]})


class BarTests(unittest.TestCase):
    """The rule on the Bar's own export (F-265's fifteen blocks in patch_bar), when the viewer cache has it."""
    @classmethod
    def setUpClass(cls):
        import compiler
        import settings
        cache = Path(os.environ.get('XCOM_VIEWER_CACHE') or settings.configured('cache') or 'no-cache-configured')
        try:
            cls.scene = compiler.find_export(cache, dict(source=dict(map='URB_Bar', sha256=BAR_SHA)), minimum=41)[1]
        except compiler.ExportMissing:
            cls.scene = None

    def setUp(self):
        if self.scene is None:
            self.skipTest('no export 41 or newer of the URB_Bar these tests pin (SHA-256 %s...) in the viewer cache' % BAR_SHA[:16])

    def test_the_bars_fifteen_blocks_and_their_pieces(self):
        found = cover_helpers.blocks(self.scene)
        short = lambda a: a.rsplit('.', 1)[-1]  # noqa: E731
        got = {short(b['actor']): (b['mesh'].split('.')[-1], [short(a) for a in b['pieces']]) for b in found}
        dumpsters = {'XComLevelActor_1': ('High2x2', ['XComDestructibleActor_61']),
                     'XComLevelActor_3': ('High2x2', ['XComDestructibleActor_62'])}
        # the three moving vans: the blocks in each stand in its base and its cab, not its walls, glass or the road
        vans = {('XComDestructibleActor_101', 'XComLevelActor_1'): (25, 26, 40, 44, 46),
                ('XComDestructibleActor_76', 'XComLevelActor_33'): (33, 34, 35, 36),
                ('XComDestructibleActor_456', 'XComLevelActor_66'): (31, 37, 38, 39)}
        expected = dict(dumpsters, **{'XComLevelActor_%d' % n: ('highcover', list(van)) for van, ns in vans.items() for n in ns})
        self.assertEqual(got, expected)
        self.assertEqual({b['stream'] for b in found}, {'patch_bar'})
        # each lies inside one of patch_bar's rebuild volumes as the battle reads them: the battle reworks its tiles at
        # its start, with the block or without it, so taking the block out needs no rebuild volume of the Build's own
        # (the plan's K3)
        self.assertEqual([short(b['actor']) for b in found if not b['reworked']], [])
        # and the fences beside the dumpsters, which a 2 by 2 block reaches over, are none of its pieces
        self.assertFalse(any('XComDestructibleActor_89' in a or 'XComDestructibleActor_18' in a for b in found for a in b['pieces']))


if __name__ == '__main__':
    unittest.main()
