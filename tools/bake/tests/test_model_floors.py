"""Placed models in the building floors' cutaway (KB-170), on the install's URB_Bar built unbaked without tiles and read
back with a fresh reader (buildings.survey).

A model is listed with the floors it stands in as a made shape of the structure role is: by its own box and its own
collision, never its donor's, and one asked to hide with its floor (`hidesWithFloor`) though it collides with nothing
by its own box too. Each copy's label says what it shows:
- in the map's buildings the project leaves as they are (XComBuildingVolume_4 and _8): Inside (it collides), Ghost
  (it collides with nothing and is asked to hide), GhostAway (asked to hide, its own box outside _8, its donor's box
  reaching into it), GhostUnmarked (it collides with nothing and is not asked);
- in a building made from nothing (Shed): ShedInside, ShedGhost, ShedMarked, and ShedAway (it collides, its own box
  outside the shed, its donor's box reaching into it);
- in the map's buildings edited in place (XComBuildingVolume_2, and the bar, XComBuildingVolume_0): EditInside,
  EditGhost, and EditDeck, a model on XComLevelActor_4, a deck at 362 to 397 that the bar's map lists on floor 2
  where the rule gives floor 1: the model stands on floor 1 alone, and the donor's listing is no guide to it.
The donor of the others is the colliding asphalt XComLevelActor_131, a plate 960 units across at the height it is
placed at, whose box reaches 480 units past the model's every side. A model is a cube 64 units a side, its box from
its place up (made_model.local_box)."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
sys.path.insert(0, str(HERE.parents[1] / 'tests'))
import fixtures  # noqa: E402,F401
import labpaths  # noqa: E402
import shared_fixtures as sf  # noqa: E402

BAR, NO_BAR = labpaths.test_file('XCOM_BAR_UPK', labpaths.lwr_cooked('URB_Bar.upk'), 'URB_Bar.upk')
PL = 'TheWorld.PersistentLevel.'
ASPHALT = 'XComLevelActor_131'
DECK = 'XComLevelActor_4'
SHED = [1400.0, -700.0, 0.0, 1600.0, -500.0, 192.0]


def model_copy(pins, label, asset, at, donor=ASPHALT, **extra):
    """The copy tool's copy of a placed model as the compiler makes it (model_edits.model_add's request)."""
    import asset_refs
    import made_model
    import piece_flags
    record = pins.model(asset)['record']
    g = dict(kind='model', version=1, model=dict(asset=asset, revision=pins.row('model', asset)['revision']))
    scale = asset_refs.scale_of(g)
    digest = pins.row('model', asset)['digest']
    key = made_model.variant_key(digest, scale, record['collision']['mode'], float(record['light']['density']))
    g['build'] = dict(digest=digest, cut=[0, 1], placement=label, collides=piece_flags.model_collides(record),
                      roles=piece_flags.model_roles(record),
                      box=made_model.local_box(pins.geometry(asset), scale, float(record['light']['density']), None, key))
    return dict(actor=donor, label=label, location=list(at), rotation=[0, 0, 0], generated=g, **extra)


def edit_of(survey, name):
    """The edit of the map's building `name` that keeps its boxes (buildings.edit lists its pieces anew)."""
    b = survey[name]
    return dict(id='map:PersistentLevel.' + name, actor=name, name=name, kind='building', deleted=False, moved=False,
                floors=[dict(boxes=[list(v['box']) for v in f['volumes']], volumes=[v['name'] for v in f['volumes']])
                        for f in b['floors']])


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ModelsInTheCutaway(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        import asset_pins
        import buildings
        import lighting_records as lighting
        import native_copy
        from asset_store import AssetStore
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        store = AssetStore(root / 'assets')
        for aid in ('crate', 'ghost'):
            store.import_model(sf.box_model(size=(1.0, 1.0, 1.0)), name=aid.title(), asset_id=aid, file_name=aid + '.glb')
        record = store.load('model', 'ghost')
        store.save('model', 'ghost', dict(record, collision=dict(mode='none')), expected=record['revision'])
        doc = dict(added=[dict(generated=dict(kind='model', version=1, model=dict(asset=a, revision=1)))
                          for a in ('crate', 'ghost')])
        pins = asset_pins.capture(store, doc, root / 'pins')
        pins.cache = root / 'cache'
        cls.p = lighting.Package(BAR)
        cls.before = {b['name']: b for b in buildings.survey(cls.p)}
        listed = dict(hidesWithFloor=True)
        copies = [
            model_copy(pins, 'Inside', 'crate', (-2300.0, 820.0, 4.0)),
            model_copy(pins, 'Ghost', 'ghost', (1500.0, 1300.0, 4.0), **listed),
            model_copy(pins, 'GhostAway', 'ghost', (1100.0, 1300.0, 4.0), **listed),
            model_copy(pins, 'GhostUnmarked', 'ghost', (1600.0, 1300.0, 4.0)),
            model_copy(pins, 'ShedInside', 'crate', (1500.0, -680.0, 0.0)),
            model_copy(pins, 'ShedGhost', 'ghost', (1420.0, -680.0, 0.0)),
            model_copy(pins, 'ShedMarked', 'ghost', (1420.0, -600.0, 0.0), **listed),
            model_copy(pins, 'ShedAway', 'crate', (1200.0, -650.0, 0.0)),
            model_copy(pins, 'EditInside', 'crate', (-300.0, -1600.0, 16.0)),
            model_copy(pins, 'EditGhost', 'ghost', (-300.0, -1800.0, 16.0)),
            model_copy(pins, 'EditDeck', 'crate', (-1000.0, 600.0, 220.0), donor=DECK)]
        shed = dict(id='b1', name='Shed', kind='building', floors=[dict(boxes=[SHED])])
        out = root / 'out'
        cls.m = native_copy.build(native_copy.BuildState(
            str(BAR), out, 'ModelFloors', copies, tiles=False, assets=root / 'pins', asset_cache=root / 'cache',
            buildings=[shed], building_edits=[edit_of(cls.before, 'XComBuildingVolume_2'),
                                              edit_of(cls.before, 'XComBuildingVolume_0')]))
        cls.q = lighting.Package(out / 'ModelFloors.upk')
        cls.after = {b['name']: b for b in buildings.survey(cls.q)}
        cls.copy = {c['label']: cls.q.name(c['export']).split('.')[-1] for c in cls.m['nativeCopies']['copies']}
        shed_copy = cls.m['nativeCopies']['buildings'][0]['copy']
        cls.after['Shed'] = cls.after[shed_copy]

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def floors_of(self, label, building):
        """[(floor, CutdownFloor)] the written building lists the copy `label` on."""
        name = self.copy[label]
        return sorted((k, m['cutdown']) for k, f in enumerate(self.after[building]['floors']) for m in f['members']
                      if m['actor'] == name)

    def test_in_a_building_left_as_it_is_a_colliding_model_is_listed_by_its_own_box(self):
        self.assertEqual(self.floors_of('Inside', 'XComBuildingVolume_4'), [(0, 0)])
        found = {d['wall']: d for d in self.m['nativeCopies'].get('madeWallFloors', [])}
        self.assertEqual(found[self.copy['Inside']]['building'], 'XComBuildingVolume_4')
        # (the building's other entries are what its map saved)
        names = [[m['actor'] for m in f['members']] for f in self.after['XComBuildingVolume_4']['floors']]
        self.assertEqual([[a for a in f if a != self.copy['Inside']] for f in names],
                         [[m['actor'] for m in f['members']] for f in self.before['XComBuildingVolume_4']['floors']])

    def test_one_that_collides_with_nothing_is_listed_where_it_is_asked_to_hide_by_its_own_box(self):
        self.assertEqual(self.floors_of('Ghost', 'XComBuildingVolume_8'), [(0, 0)])
        self.assertEqual(self.floors_of('GhostUnmarked', 'XComBuildingVolume_8'), [])
        # (outside the building, though its donor's box reaches into it)
        self.assertEqual(self.floors_of('GhostAway', 'XComBuildingVolume_8'), [])
        forced = [d for d in self.m['nativeCopies'].get('forcedListings', []) if d['building'] == 'XComBuildingVolume_8']
        self.assertEqual([(d['piece'], d['floors']) for d in forced], [('Ghost', [[0, 0]])])

    def test_in_a_building_made_from_nothing_it_is_judged_by_its_own_box_and_collision(self):
        self.assertEqual(self.floors_of('ShedInside', 'Shed'), [(0, 0)])
        self.assertEqual(self.floors_of('ShedMarked', 'Shed'), [(0, 0)])
        self.assertEqual(self.floors_of('ShedGhost', 'Shed'), [])
        self.assertEqual(self.floors_of('ShedAway', 'Shed'), [])

    def test_in_a_building_edited_in_place_it_is_judged_by_its_own_box_and_collision(self):
        self.assertEqual(self.floors_of('EditInside', 'XComBuildingVolume_2'), [(0, 0)])
        self.assertEqual(self.floors_of('EditGhost', 'XComBuildingVolume_2'), [])
        # (on floor 1, where its own box stands: never its donor's listing on floor 2)
        self.assertEqual(self.floors_of('EditDeck', 'XComBuildingVolume_0'), [(1, 0)])
        # (the donor itself keeps what the map saved)
        deck = sorted((k, m['cutdown']) for k, f in enumerate(self.after['XComBuildingVolume_0']['floors'])
                      for m in f['members'] if m['actor'] == DECK)
        self.assertEqual(deck, [(2, 0)])

    def test_no_model_is_on_another_buildings_list(self):
        mine = {self.copy[label]: label for label in self.copy}
        expected = dict(Inside='XComBuildingVolume_4', Ghost='XComBuildingVolume_8', ShedInside='Shed',
                        ShedMarked='Shed', EditInside='XComBuildingVolume_2', EditDeck='XComBuildingVolume_0')
        shed = self.m['nativeCopies']['buildings'][0]['copy']
        got = {}
        for name, b in self.after.items():
            if name == shed:
                continue
            for f in b['floors']:
                for m in f['members']:
                    if m['actor'] in mine:
                        got.setdefault(mine[m['actor']], set()).add(name)
        self.assertEqual(got, {label: {building} for label, building in expected.items()})


def with_tops(pins, copy, corner):
    """The copy of a placed model that is a deck with its tops, as the compiler gives them (model_edits.deck_tops):
    forecast from its collision at its place on the map's tile grid through `corner`, its Floor on."""
    import asset_refs
    import made_cursors
    import made_model
    import model_tiles
    g = copy['generated']
    record = pins.model(g['model']['asset'])['record']
    elements, _ = made_model.solids(pins.geometry(g['model']['asset']), asset_refs.scale_of(g),
                                    record['collision']['mode'], record['collision'].get('cell'))
    tops = model_tiles.tops(elements, copy['location'], copy['rotation'], corner, dict(g['build']['roles'], floor=True))
    g['build']['tops'] = made_cursors.deck_slabs(tops)
    return copy


@unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
class ModelDecks(unittest.TestCase):
    """KB-172 and F-980: a raised model that collides, its Floor on, is a deck (made_cursors.is_deck), as a made shape
    is: the Build brings cursor floors over its tops, breaking 2 under the solid under each, and the written map lists
    them. The platform is 128 by 128 and 16 high at 260 to 276; Legs is a deck drawn with its legs in one model, a plate
    192 square at 164 to 180 on four legs 12 square to the ground (sf.legged_deck_model). URB_Bar's map-wide cursor
    floors break at 210, 402 and 594, and each deck's break takes 210's place. The platform's twin with the Floor off,
    and one asked to be a floor that collides with nothing, bring none. Before F-980's fix the Build broke Legs's floors
    2 under its whole box, -2: nothing changed, and the cursor's first storey stopped on its plate."""

    @classmethod
    def setUpClass(cls):
        import asset_pins
        import native_copy
        from asset_store import AssetStore
        from package import Package
        cls.tmp = tempfile.TemporaryDirectory()
        root = Path(cls.tmp.name)
        store = AssetStore(root / 'assets')
        for aid in ('platform', 'ghost'):
            store.import_model(sf.box_model(size=(2.0, 0.25, 2.0)), name=aid.title(), asset_id=aid, file_name=aid + '.glb')
        record = store.load('model', 'ghost')
        store.save('model', 'ghost', dict(record, collision=dict(mode='none')), expected=record['revision'])
        store.import_model(sf.legged_deck_model(), name='Legs', asset_id='legs', file_name='legs.glb')
        record = store.load('model', 'legs')
        store.save('model', 'legs', dict(record, collision=dict(mode='hulls')), expected=record['revision'])
        doc = dict(added=[dict(generated=dict(kind='model', version=1, model=dict(asset=a, revision=1)))
                          for a in ('platform', 'ghost', 'legs')])
        pins = asset_pins.capture(store, doc, root / 'pins')
        pins.cache = root / 'cache'
        floor = dict(flags=dict(floor=True))
        grid = native_copy.level_grid(Package(BAR))
        corner = (grid['tx'], grid['ty'])
        copies = [with_tops(pins, model_copy(pins, 'Platform', 'platform', (300.0, -1000.0, 260.0), **floor), corner),
                  model_copy(pins, 'Plain', 'platform', (700.0, -1000.0, 260.0)),
                  model_copy(pins, 'Ghost', 'ghost', (1100.0, -1000.0, 260.0), **floor),
                  with_tops(pins, model_copy(pins, 'Legs', 'legs', (1500.0, -1000.0, 0.0), **floor), corner)]
        cls.tops = {c['label']: c['generated']['build'].get('tops') for c in copies}
        cls.m = native_copy.build(native_copy.BuildState(str(BAR), root / 'out', 'Decks', copies, tiles=False,
                                                         assets=root / 'pins', asset_cache=root / 'cache'))
        cls.q = Package(root / 'out' / 'Decks.upk')
        cls.box = {r['label']: r['box'] for r in cls.m['nativeCopies']['generatedWalls']}

    @classmethod
    def tearDownClass(cls):
        cls.tmp.cleanup()

    def listed_over(self, label):
        """(bottom, top, floor) of the written map's listed cursor volumes over the middle of the copy `label`."""
        import native_copy
        import shell
        q, b = self.q, self.box[label]
        x, y = (b[0] + b[1]) / 2, (b[2] + b[3]) / 2
        live = shell.listed(q)
        out = []
        for i in shell.actors(q, 'XComCursorVolume'):
            if i not in live or any(q.own(i, 'Rotation', [0, 0, 0])):
                continue
            lo, hi = native_copy.brush_box(q, i)
            if lo[0] <= x <= hi[0] and lo[1] <= y <= hi[1]:
                out.append((round(lo[2]), round(hi[2]), q.effective(i, 'm_iFloorNumber') or 0))
        return sorted(out)

    def test_a_colliding_model_whose_floor_is_on_brings_its_cursor_floors(self):
        self.assertEqual([round(v) for v in self.box['Platform'][4:]], [260, 276])
        rec = self.m['nativeCopies'].get('madeCursors')
        self.assertTrue(rec)
        for label, floors in (('Platform', [(0, 258, 1), (258, 402, 2), (402, 594, 3), (594, 768, 4)]),
                              ('Legs', [(0, 162, 1), (162, 402, 2), (402, 594, 3), (594, 768, 4)])):
            with self.subTest(label):
                # (over its tops: the tiles whose middles it covers, cut to its collision's box)
                [t] = self.tops[label]
                over = sorted((round(a['box'][2]), round(a['box'][5]), a['floor']) for a in rec['added']
                              if a['over'] and all(abs(a['box'][k] - t[k]) < 0.01 for k in (0, 1, 3, 4)))
                self.assertEqual(over, floors)
                # (read back: the written map's cursor floors over it break under the solid under its top)
                self.assertEqual(self.listed_over(label), over)
        # (Legs's tops: its plate's four tiles, from its underside to its top over the ground at 0)
        self.assertEqual([round(v) for v in self.tops['Legs'][0][2::3]], [164, 180])

    def test_one_whose_floor_is_off_or_that_collides_with_nothing_brings_none(self):
        bar = [(0, 210, 1), (210, 402, 2), (402, 594, 3), (594, 768, 4)]
        for label in ('Plain', 'Ghost'):
            self.assertEqual(self.listed_over(label), bar, label)


if __name__ == '__main__':
    unittest.main()
