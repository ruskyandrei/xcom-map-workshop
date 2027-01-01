"""A placed model of the user's assets in the compiler (model_edits.py; the asset library plan, 7.1 and 7.4): its record
held to the shared cases, its donor chosen in the map being built, its box its own geometry's at its scale, its copies
cut by the real limits, its flags a structure's with its asset's over them, and a model whose asset is missing left out
with its reason and kept."""
import copy
import json
import shutil
import sys
import tempfile
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import editor_fixtures as fx  # noqa: E402
import shared_fixtures as sf  # noqa: E402
import compiler  # noqa: E402
import asset_pins  # noqa: E402
from asset_store import AssetStore  # noqa: E402

CASES = json.loads((HERE.parents[1] / 'viewer' / 'tests' / 'model_record_cases.json').read_text(encoding='utf-8'))['cases']
PL = fx.PL


def placed(name, asset='crate', revision=1, scale=None, hint='XComLevelActor_2', **extra):
    g = dict(kind='model', version=1, model=dict(asset=asset, revision=revision))
    if scale is not None:
        g['scale'] = scale
    rec = dict(id='m-' + name, actor=PL + name, location=[480.0, 480.0, 0.0], rotation=[0, 0, 0], generated=g,
               **{'from': fx.target(hint)}, components=[PL + hint + '.StaticMeshComponent_0'])
    rec.update(extra)
    return rec


class Compiles:
    """A scratch asset store holding the crate, and a compile of added records with its capture."""

    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='model-compile-'))
        self.store = AssetStore(self.root / 'assets')
        self.store.import_model(sf.box_model(size=(2.0, 1.0, 4.0)), name='Crate', asset_id='crate', file_name='crate.glb')

    def tearDown(self):
        shutil.rmtree(self.root, ignore_errors=True)

    def compile(self, added, store=True, scene=None):
        doc = fx.document(added=added)
        pins = asset_pins.capture(self.store if store else None, doc, self.root / 'pins')
        return compiler.compile_project(doc, scene or fx.scene(), assets=pins)

    def copies(self, spec):
        copy = next(o for o in spec['objects'] if o['type'] == 'copy')
        return [(label, gen) for label, gen in zip(copy['labels'], copy.get('generated') or []) if gen and gen.get('kind') == 'model']


class Models(Compiles, unittest.TestCase):
    def test_point_checks_follow_model_collision_and_keep_floor_checks(self):
        scene, at = fx.MissionScenes().spawn_scene()
        point = at(10, 10, 0)
        loc = [point[0] - 32, point[1] - 32, 0]
        rec = self.store.load('model', 'crate')
        for mode, rev in (('boxes', 1), ('none', 2)):
            if mode == 'none':
                self.store.save('model', 'crate', dict(rec, collision=dict(mode='none')), expected=rec['revision'])
            item = placed('Crate_copy1', location=loc, revision=rev)
            _, report = self.compile([item], scene=scene)
            self.assertEqual(fx.left_out(report), [])
            self.assertEqual(report['models'][0]['collision'], mode)
            for code in ('spawn-pod-places', 'spawn-meld-group', 'mission-object', 'mission-spawns'):
                self.assertEqual(code in fx.warned(report) + fx.noted(report), mode == 'boxes', code)
        gone = dict(target=fx.target('XComLevelActor_1'), deleted=True)
        doc = fx.document([gone], added=[item])
        pins = asset_pins.capture(self.store, doc, self.root / 'without-floor')
        _, report = compiler.compile_project(doc, scene, assets=pins)
        self.assertIn('mission-capture', fx.warned(report))

    def test_a_model_is_placed_on_the_lightest_plain_piece_whatever_its_hint(self):
        for hint in ('XComLevelActor_2', 'XComDestructibleActor_4', 'XComLevelActor_5'):
            spec, report = self.compile([placed('Crate_copy1', hint=hint)])
            self.assertTrue(report['ok'], report['errors'])
            self.assertEqual(fx.left_out(report), [])
            row = report['models'][0]
            # (XComLevelActor_2 is a usable hint; a destructible and an offset mesh are not, and the lightest is taken)
            self.assertEqual(row['donor'], 'XComLevelActor_2' if hint == 'XComLevelActor_2' else 'XComLevelActor_1')
            copy = next(o for o in spec['objects'] if o['type'] == 'copy')
            self.assertEqual(copy['from'][0], row['donor'])
            self.assertIn('generated-model', fx.noted(report))
            self.assertIn('model-quick-light', fx.noted(report))

    def test_its_box_is_its_own_geometry_at_its_scale(self):
        spec, report = self.compile([placed('Crate_copy1', scale=[-1, 1.25, 1])])
        copy = next(o for o in spec['objects'] if o['type'] == 'copy')
        x0, x1, y0, y1, z0, z1 = copy['boxes'][0]
        # (a box of 2 by 1 by 4 metres: 128 by 64 by 256 units in the game's frame, its x mirrored, its y 1.25 times)
        self.assertAlmostEqual(x1 - x0, 128.0, places=3)
        self.assertAlmostEqual(y1 - y0, 256.0 * 1.25, places=3)
        self.assertAlmostEqual(z1 - z0, 64.0, places=3)
        self.assertAlmostEqual(x1, 480.0, places=3)
        gen = self.copies(spec)[0][1]
        # (the request is one the Build's check takes: model_writer.check, through frac_walls.check)
        import frac_walls
        self.assertIs(frac_walls.check(gen), gen)
        self.assertEqual(gen['build']['box'], [x0 - 480.0, x1 - 480.0, y0 - 480.0, y1 - 480.0, z0, z1])
        self.assertEqual(gen['build']['cut'], [0, 1])
        self.assertEqual(gen['build']['placement'], 'm-Crate_copy1')
        self.assertTrue(report['models'][0]['mirrored'])

    def test_its_flags_are_a_structures_with_its_assets_over_them(self):
        spec, report = self.compile([placed('Crate_copy1')])
        gen = self.copies(spec)[0][1]
        self.assertEqual(gen['build']['roles'], dict(walking=True, cover=True, sight=True, floor=False, mouse=True))
        record = self.store.load('model', 'crate')
        self.store.save('model', 'crate', dict(record, flags=dict(floor=True, cover=False)), expected=record['revision'])
        spec, report = self.compile([placed('Crate_copy1', revision=2)])
        gen = self.copies(spec)[0][1]
        self.assertEqual(gen['build']['roles'], dict(walking=True, cover=False, sight=True, floor=True, mouse=True))

    def test_a_side_too_far_into_its_tile_is_warned_of_from_its_collision(self):
        # (128 units along x from a tile line of Bar's grid: its +X side 32 into its tile, the tile beyond with no cover)
        spec, report = self.compile([placed('Crate_copy1')])
        self.assertIn('cover-gap', fx.warned(report))
        gap = next(w for w in report['warnings'] if w['code'] == 'cover-gap')
        self.assertEqual(gap['sides'], ['-X'])
        self.assertIn('filled box', next(n['message'] for n in report['notes'] if n['code'] == 'generated-model'))
        # (32 units on, both sides are 64 into their tiles: within cover's reach of the next tiles)
        spec, report = self.compile([placed('Crate_copy1', location=[512.0, 480.0, 0.0])])
        self.assertNotIn('cover-gap', fx.warned(report))
        # (one whose cover is off has none to lose)
        spec, report = self.compile([placed('Crate_copy1', flags={'cover': False})])
        self.assertNotIn('cover-gap', fx.warned(report))

    def test_its_tiles_are_forecast_on_the_tiles_the_game_counts(self):
        # (KB-135: the game counts its tiles from a unit under the level volume's grid on every axis, so a side a unit
        # or two from a tile's middle line is met or missed by the cover sweep as the game's grid has it, not the
        # editor's: the forecast's tiles are the game's)
        import compiler_tables
        spec, report = self.compile([placed('Crate_copy1')])
        gap = next(w for w in report['warnings'] if w['code'] == 'cover-gap')
        corner = compiler_tables.tile_corner(fx.scene()['tileGrid'])
        self.assertTrue(gap['tiles'])
        for at in gap['tiles']:
            for k in range(2):
                self.assertLess(abs((at[k] - corner[k]) % 96 - 48), 0.01, at)

    def test_boxes_of_its_own_are_its_collision_its_cover_gap_and_what_they_close(self):
        # (stage C1: the crate's own boxes, in its own frame: one as large as the crate keeps its side 32 into its tile,
        # one 96 across puts it on the tile line, one 50 past its +X side fills open space, its side 82 into its tile)
        record = self.store.load('model', 'crate')
        for revision, box, gap, closed in ((2, dict(centre=[64, -128, 32], size=[128, 256, 64]), True, False),
                                           (3, dict(centre=[48, -128, 32], size=[96, 256, 64]), False, False),
                                           (4, dict(centre=[89, -128, 32], size=[178, 256, 64]), False, True)):
            with self.subTest(box=box):
                self.store.save('model', 'crate', dict(record, collision=dict(mode='own', boxes=[box])),
                                expected=revision - 1)
                record = self.store.load('model', 'crate')
                spec, report = self.compile([placed('Crate_copy1', revision=revision)])
                self.assertEqual(fx.left_out(report), [])
                self.assertIn('the 1 box of its own', next(n['message'] for n in report['notes'] if n['code'] == 'generated-model'))
                self.assertEqual(report['models'][0]['collision'], 'own')
                self.assertEqual('cover-gap' in fx.warned(report), gap)
                self.assertEqual('model-collision-own-closed' in fx.noted(report), closed)

    def test_what_a_slots_conversion_changes_is_noted_once_an_asset(self):
        g = sf.Glb()
        pos, nrm, uv, idx = sf.box_arrays((1.0, 1.0, 1.0))
        m = g.material('Fence', extra=dict(alphaMode='MASK', doubleSided=True))
        g.scene([g.node(g.mesh(pos, idx, nrm, uv, m), name='Fence')])
        self.store.import_model(g.data(), name='Fence', asset_id='fence', file_name='fence.glb')
        spec, report = self.compile([placed('Fence_copy1', asset='fence'), placed('Fence_copy2', asset='fence',
                                                                                  location=[960.0, 480.0, 0.0])])
        # (glTF's metal factor is 1 where a file gives none: a metal, said too; the cut-out is cut, EXP-196 having
        # passed its base)
        self.assertEqual(sorted(fx.noted(report, 'model-slot')), ['model-slot-cutout', 'model-slot-metal',
                                                                  'model-slot-one-sided', 'model-slot-shine-one'])
        self.assertEqual(fx.warned(report, 'model-slot'), [])
        # Glass gets the tested translucent recipe and a warning about its fixed opacity.
        g = sf.Glb()
        m = g.material('Pane', extra=dict(alphaMode='BLEND'))
        g.scene([g.node(g.mesh(pos, idx, nrm, uv, m), name='Pane')])
        self.store.import_model(g.data(), name='Pane', asset_id='pane', file_name='pane.glb')
        spec, report = self.compile([placed('Pane_copy1', asset='pane')])
        slot, = self.copies(spec)[0][1]['build']['slots']
        self.assertEqual((slot['base'], slot['built'], slot['route']), ('PROP_Glass', 'BLEND', 'recipe'))
        self.assertEqual(fx.warned(report, 'model-slot'), ['model-slot-glass'])
        glass = next(n for n in report['warnings'] if n['code'] == 'model-slot-glass')
        self.assertIn('opacity at 0.1', glass['message'])
        self.assertIn('PROP_Glass', glass['message'])
        self.assertIn('"Pane"', glass['message'])
        sf.save_material(self.store, 'paint', 'Paint')
        record = self.store.load('model', 'pane')
        record['slots'][0]['material'] = dict(asset='paint', revision=1)
        self.store.save('model', 'pane', record, expected=1)
        spec, report = self.compile([placed('Pane_copy1', asset='pane', revision=2)])
        slot, = self.copies(spec)[0][1]['build']['slots']
        self.assertEqual((slot['base'], slot['built']), ('PROP_Objects', 'OPAQUE'))
        self.assertNotIn('model-slot-glass', fx.warned(report))
        # (the crate's slot glows: its note says what the glow does to its colour)
        spec, report = self.compile([placed('Crate_copy1')])
        self.assertIn('model-slot-glow', fx.noted(report))

    def test_a_missing_asset_is_left_out_with_its_reason_and_kept(self):
        for store, words in ((True, 'No such model'), (False, 'no assets folder is set')):
            spec, report = self.compile([placed('Gone_copy1', asset='gone')], store=store)
            self.assertTrue(report['ok'])
            self.assertEqual(fx.left_out(report), ['model-missing'])
            row = report['leftOut'][0]
            self.assertIn('gone', row['message'])
            self.assertIn('restore it', row['message'])
            self.assertIn(words, row['message'])
            self.assertEqual(report['assets'][0]['state'], 'missing')
        # (no compile given assets at all: left out the same)
        doc = fx.document(added=[placed('Crate_copy1')])
        spec, report = compiler.compile_project(doc, fx.scene())
        self.assertEqual(fx.left_out(report), ['model-missing'])

    def test_a_stale_revision_builds_the_current_one_with_a_note(self):
        spec, report = self.compile([placed('Crate_copy1', revision=7)])
        self.assertEqual(fx.left_out(report), [])
        self.assertIn('model-revision', fx.noted(report))
        self.assertEqual(report['models'][0]['revision'], 1)

    def test_refused_fields_and_records(self):
        for extra, code in ((dict(state='broken'), 'model-state'),
                            (dict(blasts=[]), 'model-field'), (dict(sizeBy=[2, 2, 2]), 'size-kind')):
            spec, report = self.compile([placed('Crate_copy1', **extra)])
            self.assertIn(code, fx.left_out(report), extra)
        # (a durability on a model whose asset stays whole: built as it is, the durability ignored with a warning)
        plain, _ = self.compile([placed('Crate_copy1')])
        spec, report = self.compile([placed('Crate_copy1', durability='indestructible')])
        self.assertEqual(fx.left_out(report), [])
        self.assertIn('durability-model-whole', fx.warned(report))
        self.assertEqual(self.copies(spec), self.copies(plain))
        for c in CASES:
            if c['problem'] is None:
                continue
            rec = placed('Crate_copy1')
            rec['generated'] = c['generated']
            spec, report = self.compile([rec])
            self.assertEqual(fx.left_out(report), ['malformed'], c['name'])
        # (a forged cut is refused by name)
        rec = placed('Crate_copy1')
        rec['generated'] = dict(rec['generated'], build=dict(cut=[0, 1], digest='0' * 64))
        spec, report = self.compile([rec])
        self.assertEqual(fx.left_out(report), ['malformed'])

    def test_a_map_with_no_plain_piece_is_told_what_to_add(self):
        scene = fx.scene()
        scene['objects'] = [o for o in scene['objects'] if o['actorClass'] not in ('XComLevelActor', 'StaticMeshActor')]
        spec, report = self.compile([placed('Crate_copy1')], scene=scene)
        self.assertEqual(fx.left_out(report), ['model-donor'])
        self.assertIn('no plain piece', report['leftOut'][0]['message'])

    def test_two_equal_placements_share_their_variant_and_a_mirrored_one_does_not(self):
        spec, report = self.compile([placed('A_copy1'), placed('B_copy2'), placed('C_copy3', scale=[-1, 1, 1])])
        keys = {r['actor']: r['key'] for r in report['models']}
        self.assertEqual(keys['A_copy1'], keys['B_copy2'])
        self.assertNotEqual(keys['A_copy1'], keys['C_copy3'])
        self.assertEqual(report['assets'][0]['placements'], ['m-A_copy1', 'm-B_copy2', 'm-C_copy3'])


def flagged(s):
    """The scene as an export with pieces' flags (27 on) and the cursor's floors (20 on), of which it saves none."""
    import piece_flags
    s['exporterVersion'] = 62
    for o in s['objects']:
        family = piece_flags.family_of(o['actorClass'])
        if family and o['layer'] == 'base':
            values = piece_flags.CLASS_DEFAULTS[o['actorClass']]
            raw = {k: [values[k], 'class'] for k in piece_flags.FAMILY_PROPS[family] if k in values}
            o['pieceFlags'] = dict(family=family, raw=raw, roles=piece_flags.states(o['actorClass'], values),
                                   collides=True, bodySetup=True)
    return s


class DeckCompiles(Compiles):
    """A compile of one placed model, Platform_copy1, on a flagged scene (by default the small one on a grid from 0,
    its storeys a level of 192), and what was added beside it; its report kept."""

    def compiled(self, asset='platform', location=(300.0, 600.0, 260.0), scene=None, added=(), **extra):
        s = flagged(scene or fx.scene())
        if scene is None:
            s['tileGrid'] = dict(origin=[0.0, 0.0, 0.0], dimensions=[20, 20, 8], size=[96, 96, 192])
        doc = fx.document(added=[placed('Platform_copy1', asset=asset, location=list(location), **extra)] + list(added))
        pins = asset_pins.capture(self.store, doc, self.root / 'pins')
        c = compiler.Compiler(doc, s, assets=pins)
        self.spec, self.report = c.run()
        self.assertEqual(fx.left_out(self.report), [])
        return c

    def said(self, kind, code):
        return [d['message'] for d in self.report[kind] if d['code'] == code]


class Decks(DeckCompiles, unittest.TestCase):
    """KB-172: a raised model that collides, its Floor on, is a deck: the compiler's cursor floors break 2 under its
    underside over its top's tiles, as the Build's build_slabs gives them (tools/bake/tests/test_model_floors.py
    ModelDecks reads them in the written map). A platform of 128 by 128, 16 high, at 260 to 276, on a map whose cursor
    floors are the Build's (export 20 with no cursor volumes: one storey a level of the grid)."""

    def setUp(self):
        super().setUp()
        self.store.import_model(sf.box_model(size=(2.0, 0.25, 2.0)), name='Platform', asset_id='platform',
                                file_name='platform.glb')

    def test_its_cursor_floors_break_under_it(self):
        # (over the tiles whose middles it covers, the grid's corner a unit under its origin: x 287 to 383 and y 575 to
        # 767, cut to its box)
        c = self.compiled(flags=dict(floor=True))
        self.assertEqual([[round(v, 3) for v in s['box']] for s in c.made_edits.made_slab_boxes()],
                         [[300.0, 600.0, 260.0, 383.0, 728.0, 276.0]])
        over = sorted((f, b[2], b[5]) for f, b in c.floor_edits.cursor_storeys() if b[:2] == [300.0, 600.0])
        self.assertIn(258.0, [z for _, z, _ in over])
        [words] = self.said('notes', 'model-deck')
        self.assertIn("its top at 276 over the 2 tiles it is a floor on, the cursor's floors there breaking at 258", words)
        # (its Floor off: no deck)
        self.assertEqual(self.compiled().made_edits.made_slab_boxes(), [])
        self.assertEqual(self.said('notes', 'model-deck'), [])


class LeggedDecks(DeckCompiles, unittest.TestCase):
    """KB-204, F-980: a deck drawn with its legs brings the cursor floors of its plate, and a ladder to its top climbs:
    the compiler's cursor floors and its ladder check read the deck's tops (its request's build.tops), which the Build's
    cursor floors break under too (made_cursors.build_slabs). Before the fix both went by its whole box: no break, as
    its underside was the ground, and no floor at its top, as a model taller than a flat piece gave none."""

    def setUp(self):
        super().setUp()
        # (a plate 192 square, 164 to 180 over its foot, on four legs 12 square at its corners: sf.legged_deck_model)
        self.store.import_model(sf.legged_deck_model(), name='Deck', asset_id='deck', file_name='deck.glb')
        record = self.store.load('model', 'deck')
        self.store.save('model', 'deck', dict(record, collision=dict(mode='hulls')), expected=record['revision'])

    def test_its_cursor_floors_break_under_its_plate(self):
        # (its middle on the corner of tiles 2 and 3 by 5 and 6: its plate over those four tiles)
        c = self.compiled('deck', (287.0, 575.0, 0.0), revision=2, flags=dict(floor=True))
        self.assertEqual([[round(v, 3) for v in s['box']] for s in c.made_edits.made_slab_boxes()],
                         [[191.0, 479.0, 164.0, 383.0, 671.0, 180.0]])
        over = sorted((b[2], b[5], f) for f, b in c.floor_edits.cursor_storeys() if b[:2] == [191.0, 479.0])
        self.assertEqual(over[:2], [(0.0, 162.0, 1), (162.0, 384.0, 2)])
        # (the request the Build reads carries them, and its check takes it)
        [deck] = [x for x in c.copies if x['label'] == 'Platform_copy1']
        self.assertEqual(deck['generated']['build']['tops'], [[191.0, 479.0, 164.0, 383.0, 671.0, 180.0]])
        import model_writer
        model_writer.check(deck['generated'])

    def test_a_ladder_to_its_top_climbs(self):
        # (on Bar's grid past x tile 40, where no roof is: an invisible ladder 192 high from the ground at tile 42, 20
        # has its top tile 43, 20, 3, over the plate's top at 196; the deck's middle on the corner of tiles 43 and 44
        # by 20 and 21, its foot on the ground at 16)
        s = fx.assembly_scene()
        ox, oy = s['tileGrid']['origin'][:2]
        ladder = {'id': '00000000-0000-4000-8000-000000000009', 'actor': PL + 'InvisibleLadder_copy9',
                  'template': dict(kind='ladder', version=1), 'ladder': dict(type='ladder', height=192.0),
                  'location': [1300.0, 0.0, 16.0], 'rotation': [0, 0, 0]}
        for yaw, floor, climbs in ((0, True, True), (0, False, False), (8192, True, True), (8192, False, False)):
            with self.subTest(yaw=yaw, floor=floor):
                self.compiled('deck', (ox + 96 * 44, oy + 96 * 21, 16.0), scene=copy.deepcopy(s), added=[ladder],
                              revision=2, rotation=[0, yaw, 0], flags=dict(floor=floor))
                warned = fx.warned(self.report)
                self.assertEqual('ladder-climb' not in warned, climbs, warned)
                self.assertEqual('ladder-new-floor' in warned, climbs, warned)
                if climbs:
                    self.assertIn('Platform_copy1', self.said('warnings', 'ladder-new-floor')[0])
                    [l] = [l for o in self.spec['objects'] if o.get('type') == 'ladders' for l in o['ladders']]
                    self.assertEqual(l['ends'], dict(foot=[42, 20, 0], top=[43, 20, 3]))


class InTheCutaway(Compiles, unittest.TestCase):
    """KB-170: a model hides with its building's floor as a made shape does. The Build lists it by its own box where
    it collides (tools/bake/tests/test_model_floors.py), and where it is asked to (`hidesWithFloor`) though it collides
    with nothing: the request reaches each of its copies, through the native edit, and the floor notes say what the
    Build does. The scene's one building floor: x -200 to 200, y 0 to 400, z 0 to 200; the crate stands at x 96 to 224,
    y 192 to 448 (128 by 256 by 64)."""

    def setUp(self):
        super().setUp()
        self.store.import_model(sf.box_model(size=(2.0, 1.0, 4.0)), name='Ghost', asset_id='ghost', file_name='ghost.glb')
        record = self.store.load('model', 'ghost')
        self.store.save('model', 'ghost', dict(record, collision=dict(mode='none')), expected=record['revision'])

    def scene(self):
        s = fx.scene()
        s['buildings'] = [dict(name=PL + 'XComBuildingVolume_7', floors=[
            dict(index=0, boxes=[dict(min=[-200, 0, 0], max=[200, 400, 200])], members=[])])]
        return s

    def at(self, name, asset='crate', where=(96.0, 192.0, 0.0), **extra):
        return placed(name, asset=asset, revision=2 if asset == 'ghost' else 1, location=list(where), **extra)

    def listed(self, spec):
        copy = next(o for o in spec['objects'] if o['type'] == 'copy')
        return dict(zip(copy['labels'], copy.get('hidesWithFloor') or [False] * len(copy['labels'])))

    def floor_codes(self, report):
        return sorted(w['code'] for w in report['warnings'] + report['notes']
                      if w['code'] == 'building-floor' or w['code'].startswith('floor-listing'))

    def test_the_request_reaches_its_copy_and_the_native_edit(self):
        for value, want in ((True, True), (None, False), (False, False)):
            extra = {} if value is None else dict(hidesWithFloor=value)
            spec, report = self.compile([self.at('Ghost_copy1', 'ghost', **extra)], scene=self.scene())
            self.assertEqual(fx.left_out(report), [])
            self.assertEqual(self.listed(spec), dict(Ghost_copy1=want), value)
            _, native = compiler.native_split(spec)
            self.assertEqual([bool(c.get('hidesWithFloor')) for c in native['copies']], [want], value)

    def test_every_mesh_of_a_cut_model_carries_it(self):
        spec, report = self.compile([self.at('Big_copy1', 'ghost', scale=[15, 15, 15], hidesWithFloor=True)],
                                    scene=self.scene())
        self.assertIn('made-model-cut', fx.noted(report))
        got = self.listed(spec)
        self.assertGreater(len(got), 1)
        self.assertEqual(set(got.values()), {True})

    def test_the_floor_notes_say_what_the_build_does(self):
        # (one that collides is listed by its own box: no warning that it won't hide)
        spec, report = self.compile([self.at('Crate_copy1')], scene=self.scene())
        self.assertEqual(self.floor_codes(report), [])
        # (one that collides with nothing stays drawn when its floor hides, unless it is asked to hide with it)
        spec, report = self.compile([self.at('Ghost_copy1', 'ghost')], scene=self.scene())
        self.assertEqual(self.floor_codes(report), ['building-floor'])
        words = next(w['message'] for w in report['warnings'] if w['code'] == 'building-floor')
        self.assertIn('collides with nothing', words)
        self.assertIn("Hides with its building's floor", words)
        spec, report = self.compile([self.at('Ghost_copy1', 'ghost', hidesWithFloor=True)], scene=self.scene())
        self.assertEqual(self.floor_codes(report), [])
        # (asked to hide where it stands in no floor: nothing lists it, said once for its every mesh)
        spec, report = self.compile([self.at('Ghost_copy1', 'ghost', where=(960.0, 960.0, 0.0), hidesWithFloor=True),
                                     self.at('Big_copy2', 'ghost', where=(-3000.0, -3000.0, 0.0), scale=[15, 15, 15],
                                             hidesWithFloor=True)], scene=self.scene())
        self.assertEqual(self.floor_codes(report), ['floor-listing-none', 'floor-listing-none'])

    def test_one_in_a_building_the_project_adds_is_warned_of_too(self):
        # (F-982: the project's own building, the scene's floor box made a building of the project's, its second floor
        # 200 to 400; the ghost on it) warned as in a building of the map; asked to hide, or colliding, no warning
        shed = dict(id='b1', name='Shed', kind='building', floors=[dict(boxes=[[-200, 0, 0, 200, 400, 200]]),
                                                                   dict(boxes=[[-200, 0, 200, 200, 400, 400]])])
        for asset, extra, warned in (('ghost', {}, True), ('ghost', dict(hidesWithFloor=True), False), ('crate', {}, False)):
            with self.subTest(asset=asset, extra=extra):
                doc = fx.document(added=[self.at('Sign_copy1', asset, where=(96.0, 192.0, 200.0), **extra)], buildings=[shed])
                pins = asset_pins.capture(self.store, doc, self.root / 'pins')
                s = fx.scene()
                s['tileGrid'].update(dimensions=[52, 39, 12], size=[96, 96, 64])     # (a building needs a grid)
                _, report = compiler.compile_project(doc, s, assets=pins)
                self.assertEqual(fx.left_out(report), [])
                words = [w['message'] for w in report['warnings'] if w['code'] == 'building-floor']
                self.assertEqual(len(words), 1 if warned else 0, words)
                if warned:
                    self.assertIn('it stands in floor 2 of Shed', words[0])


if __name__ == '__main__':
    unittest.main()
