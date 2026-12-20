"""The pieces a map copies from, resolved and measured (piece_sources.py), against a stand-in library: the records a
copy is made of, a piece found by its exact name (never a similar one), by its placing, by a mesh of a prepared map, a
set kept together, a look for a made piece, the editor's measure asked with a valid prefab, and the kept sources.json
taken again only while it is of the same packages and the same version. No game install is read."""
import io
import json
import shutil
import sys
import unittest

import mapmaking_fixtures as fx
import spine_fixtures as sf
from command_results import FAILED, UNAVAILABLE, USAGE, Stop
import map_runs
import piece_sources
from piece_sources import P, copy_records, part_of, yaw
import prefabs


def names():
    serial = iter(range(1, 100))
    return lambda base: '%s_copy%d' % (base, next(serial))


class CopyRecords(unittest.TestCase):
    def parts(self, key):
        library = sf.Library()
        return [part_of(o, key[0]) for o in library.records[key]]

    def test_one_part(self):
        [record] = copy_records(self.parts((sf.MAP, 'XComDestructibleActor_3')), 10.5, -20.25, 30, 90, names())
        self.assertEqual(record, {'actor': P + 'XComDestructibleActor_3_copy1',
                                  'from': {'package': sf.MAP, 'level': 'base', 'actor': P + 'XComDestructibleActor_3'},
                                  'components': [P + 'XComDestructibleActor_3.StaticMeshComponent_0'],
                                  'location': [10.5, -20.25, 30], 'rotation': [0, 16384, 0], 'prefab': None, 'partner': None})

    def test_an_assembly_turns_about_its_first_parts_pivot(self):
        parts = self.parts((sf.MAP, 'XComDestructibleActor_20'))   # the body turned a quarter; the door 60 along y, 10 up, an eighth more
        # at the body's own turn the parts stand as they stood
        body, door, glass = copy_records(parts, 1000, 2000, 5, 90, names())
        self.assertEqual((body['location'], body['rotation']), ([1000, 2000, 5], [0, 16384, 0]))
        self.assertEqual((door['location'], door['rotation']), ([1000, 2060, 15], [0, 16384 + 8192, 0]))
        self.assertEqual(glass['location'], [1000, 2000, 45])
        # a quarter more: the door's offset turns with it (from +y toward -x), and keeps its own eighth
        body, door, glass = copy_records(parts, 1000, 2000, 5, 180, names())
        self.assertEqual(body['rotation'], [0, 32768, 0])
        self.assertEqual((door['location'], door['rotation']), ([940, 2000, 15], [0, 32768 + 8192, 0]))
        # the body names its glass: its copy names the glass's copy
        self.assertEqual(body['partner'], glass['actor'])
        self.assertEqual((door['partner'], glass['partner']), (None, None))
        self.assertTrue(all(r['prefab'] is None for r in (body, door, glass)))

    def test_pitch_and_roll(self):
        [record] = copy_records(self.parts((sf.MAP, 'XComDestructibleActor_3')), 0, 0, 0, 0, names(), pitch=10, roll=-5)
        self.assertEqual(record['rotation'], [yaw(10), 0, yaw(-5)])
        self.assertEqual((yaw(10), yaw(-5), yaw(360)), (1820, -910, 65536))


class Resolving(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.library = sf.Library()
        self.stand = sf.Stand(self, library=self.library)
        self.path = self.ws.maps / 'yard' / 'sources.json'
        self.sources = piece_sources.Sources(self.path, self.stand.client)

    def asked(self, path):
        return [c[1] for c in self.stand.asked('GET', path)]

    def test_by_name_the_most_placed_or_the_preferred_map(self):
        crate = self.sources.name('CrateA')
        # the entry the game places most of the placeable ones (one placed more is held back)
        self.assertEqual(crate['library'], dict(key='crate-other', name='CrateA', kind='Destructible'))
        self.assertEqual((crate['parts'][0]['package'], crate['packages']), (sf.OTHER, {sf.OTHER: sf.OTHER_SHA}))
        self.assertEqual((crate['box'], crate['size']), ([-10, 70, -30, 50, 5, 85], [80, 80, 80]))
        here = self.sources.name('CrateA', prefer=sf.MAP)
        self.assertEqual((here['name'], here['library']['key']), ('CrateA@URB_Spine', 'crate-spine'))
        self.assertEqual(self.sources.fallbacks, {})
        # a map that has none: the most placed all the same, and that is said (a progress line, a note to list)
        err, real = io.StringIO(), sys.stderr
        sys.stderr = err
        try:
            self.assertEqual(self.sources.name('CrateA', prefer='URB_Nowhere')['library']['key'], 'crate-other')
            self.sources.name('CrateA', prefer='URB_Nowhere')           # (said once)
        finally:
            sys.stderr = real
        self.assertEqual(self.sources.fallbacks, {'CrateA@URB_Nowhere': 'CrateA: URB_Nowhere is not prepared here (mapmaker prepare '
                                                                         'URB_Nowhere, for its own placing), so it is URB_Other\'s '
                                                                         'XComLevelActor_7 (the map that places it most)'})
        self.assertEqual(err.getvalue().count('URB_Nowhere is not prepared here'), 1)
        self.assertEqual(self.sources.used, {'CrateA', 'CrateA@URB_Spine', 'CrateA@URB_Nowhere'})
        # kept in sources.json and read again: still said
        self.sources.save()
        again = piece_sources.Sources(self.path, self.stand.client)
        again.name('CrateA', prefer='URB_Nowhere')
        self.assertEqual(list(again.fallbacks), ['CrateA@URB_Nowhere'])

    def test_a_missing_name_stops_with_near_names_and_is_never_substituted(self):
        with self.assertRaises(Stop) as stop:
            self.sources.name('Crate')
        self.assertEqual((stop.exception.status, stop.exception.code, stop.exception.next), (FAILED, 'no-piece', 'mapmaker library Crate'))
        self.assertIn('near it: CrateA, CrateBig', stop.exception.message)
        with self.assertRaises(Stop) as stop:
            self.sources.name('cratea')         # the name is exact: no other case is taken
        self.assertIn('near it: CrateA', stop.exception.message)
        with self.assertRaises(Stop):
            self.sources.name('FireSmall')      # an effect has no mesh to copy as a piece
        self.assertEqual(self.asked('/library/piece.json'), [])
        self.assertEqual(self.sources.kept['sources'], {})

    def test_by_placing(self):
        rail = self.sources.actor(sf.MAP, P + 'XComLevelActor_9')
        self.assertEqual((rail['name'], rail['kind'], len(rail['parts'])), ('URB_Spine:XComLevelActor_9', 'piece', 1))
        self.assertEqual(self.asked('/library/piece.json'), ['/library/piece.json?package=URB_Spine&level=base&actor=XComLevelActor_9'])
        self.assertIs(self.sources.actor(sf.MAP, 'XComLevelActor_9'), rail)
        with self.assertRaises(Stop) as stop:
            self.sources.actor(sf.MAP, 'XComLevelActor_404')
        self.assertEqual((stop.exception.status, stop.exception.code), (FAILED, 'no-piece'))

    def test_a_set_is_resolved_again_when_its_members_change(self):
        members = [(sf.MAP, 'XComLevelActor_2'), (sf.MAP, P + 'XComDestructibleActor_3')]
        pair = self.sources.set('Pair', members)
        self.assertEqual((pair['name'], pair['kind'], len(pair['parts'])), ('set:Pair', 'set', 2))
        self.assertEqual(pair['members'], [[sf.MAP, 'XComLevelActor_2'], [sf.MAP, 'XComDestructibleActor_3']])
        asked = len(self.asked('/library/piece.json'))
        self.assertIs(self.sources.set('Pair', members), pair)
        self.assertEqual(len(self.asked('/library/piece.json')), asked)
        again = self.sources.set('Pair', [(sf.MAP, 'XComLevelActor_2'), (sf.MAP, 'XComDestructibleActor_1')])
        self.assertEqual(game_short(again['parts'][1]['actor']), 'XComDestructibleActor_1')
        self.assertGreater(len(self.asked('/library/piece.json')), asked)

    def test_the_preferred_maps_own_placing_when_the_library_names_another_maps(self):
        # the library keeps one placing a piece, in the map that places it most: the preferred map's own placing of
        # the entry's mesh is read from its prepared scene
        self.library.entries.append(sf.entry('crate-far', 'CrateFar', sf.OTHER, 'XComLevelActor_7', 4, mesh='Pack.Meshes.CrateA'))
        self.library.entries.append(sf.entry('rail-far', 'RailFar', sf.OTHER, 'XComLevelActor_7', 4, mesh='Pack.Meshes.NoSuchMesh'))
        sf.write_scene(self.ws.cache)
        here = self.sources.name('CrateFar', prefer=sf.MAP)
        self.assertEqual((here['name'], game_short(here['parts'][0]['actor']), here['packages']),
                         ('CrateFar@URB_Spine', 'XComDestructibleActor_3', {sf.MAP: sf.SHA}))
        self.assertEqual(here['library']['key'], 'crate-far')
        self.assertEqual(self.sources.fallbacks, {})
        # a prepared map that places none: said as that
        err, real = io.StringIO(), sys.stderr
        sys.stderr = err
        try:
            self.sources.name('RailFar', prefer=sf.MAP)
        finally:
            sys.stderr = real
        self.assertIn('RailFar: URB_Spine places none, so it is URB_Other\'s XComLevelActor_7', self.sources.fallbacks['RailFar@URB_Spine'])

    def test_by_mesh_of_a_prepared_map(self):
        sf.write_scene(self.ws.cache)
        crate = self.sources.mesh(sf.MAP, 'CrateA')
        self.assertEqual((crate['name'], game_short(crate['parts'][0]['actor'])), ('URB_Spine/CrateA', 'XComDestructibleActor_3'))
        level = self.sources.mesh(sf.MAP, 'CrateA', cls='XComLevelActor')
        self.assertEqual((level['name'], game_short(level['parts'][0]['actor'])), ('URB_Spine/CrateA/XComLevelActor', 'XComLevelActor_2'))
        with self.assertRaises(Stop) as stop:
            self.sources.mesh(sf.MAP, 'NoSuchMesh')
        self.assertEqual((stop.exception.code, stop.exception.next), ('no-piece', 'mapmaker scene pieces URB_Spine'))
        with self.assertRaises(Stop) as stop:
            self.sources.mesh('URB_Bar', 'CrateA')      # a map not prepared here
        self.assertEqual(stop.exception.status, UNAVAILABLE)

    def test_a_look_needs_one_match(self):
        brick = self.sources.look('wall', 'warehouse brick')       # two names hold the words; one is exactly them
        self.assertEqual((brick['look'], brick['mesh'], brick['material'], brick['donor']),
                         ('Warehouse Brick', 'BrickWall256', 'Bricks.Warehouse', 'URB_Spine:XComLevelActor_31'))
        self.assertEqual((brick['kind'], brick['of'], brick['box']), ('look', 'wall', [0, 256, -8, 8, 0, 256]))
        self.assertEqual(self.sources.look('wall', 'BrickWall256B')['look'], 'Warehouse Brick Dark')     # a mesh exactly
        self.assertEqual(self.sources.look('ground', 'dirt')['material'], 'Ground.Dirt')
        for words, code in (('plaster', 'Office Plaster, Office Plaster Cracked'), ('brick', 'Warehouse Brick, Warehouse Brick Dark'),
                            ('marble', None)):
            with self.assertRaises(Stop, msg=words) as stop:
                self.sources.look('wall', words)
            self.assertEqual((stop.exception.status, stop.exception.code), (FAILED, 'no-look'))
            self.assertIn(code or 'no wall look matches', stop.exception.message)
        with self.assertRaises(Stop) as stop:
            self.sources.look('roof', 'brick')
        self.assertEqual(stop.exception.status, USAGE)

    def test_get_takes_each_form(self):
        crate = self.sources.name('CrateA')
        self.assertIs(self.sources.get(crate), crate)
        self.assertIs(self.sources.get('CrateA'), crate)
        self.assertEqual(self.sources.get('URB_Spine:XComLevelActor_9')['name'], 'URB_Spine:XComLevelActor_9')
        self.assertEqual(self.sources.get('RailLong')['library']['key'], 'rail')
        pair = self.sources.set('Pair', [(sf.MAP, 'XComLevelActor_2'), (sf.MAP, 'XComDestructibleActor_3')])
        self.assertIs(self.sources.get('set:Pair'), pair)
        with self.assertRaises(Stop) as stop:
            self.sources.get(5)
        self.assertEqual(stop.exception.status, USAGE)
        with self.assertRaises(Stop):
            self.sources.get('set:Unknown')

    def test_the_measure_is_asked_with_a_valid_prefab_and_unknown_is_a_failure(self):
        sedan = self.sources.name('SedanA')
        document = self.library.measured[-1]
        self.assertEqual(prefabs.validate(document, document['id']), [])
        self.assertEqual((document['schemaVersion'], document['floor'], document['mission']), (prefabs.SCHEMA_VERSION, {'tiles': [1, 1]}, None))
        self.assertEqual(document['donors'], [dict(package=sf.MAP, sha256=sf.SHA)])
        # one copy at the origin, unturned: the body's quarter turn taken off, so the door's offset along y lies along x
        self.assertEqual([p['location'] for p in document['pieces']], [[0, 0, 0], [60, 0, 10], [0, 0, 40]])
        self.assertEqual([p['rotation'][1] for p in document['pieces']], [0, 8192, 0])
        self.assertEqual(document['pieces'][0]['partner'], document['pieces'][2]['actor'])
        self.assertEqual(sedan['box'], [-100, 100, -50, 50, 0, 120])
        self.library.unknown.add('XComLevelActor_7')
        with self.assertRaises(Stop) as stop:
            self.sources.name('CrateA')
        self.assertEqual((stop.exception.status, stop.exception.code), (FAILED, 'no-measure'))
        self.assertIn('not at hand', stop.exception.message)
        self.assertNotIn('CrateA', self.sources.kept['sources'])        # no box of zero size kept

    def test_the_kept_sources_are_read_again_only_while_current(self):
        crate = self.sources.name('CrateA')
        self.sources.save()
        # a second Sources reads them without asking the server ...
        offline = piece_sources.Sources(self.path)
        self.assertEqual(offline.name('CrateA'), crate)
        # ... or, with a server, asks it only whether the packages are still the same
        before = len(self.asked('/library/piece.json'))
        self.assertEqual(piece_sources.Sources(self.path, self.stand.client).name('CrateA'), crate)
        self.assertEqual(len(self.asked('/library/piece.json')), before)
        self.assertEqual(len(self.library.measured), 1)
        # the package changed in the install: resolved again
        self.library.donors[sf.OTHER] = sf.sha256(b'another URB_Other')
        changed = piece_sources.Sources(self.path, self.stand.client)
        again = changed.name('CrateA')
        self.assertEqual(again['packages'], {sf.OTHER: self.library.donors[sf.OTHER]})
        self.assertEqual(len(self.asked('/library/piece.json')), before + 1)
        changed.save()
        # made by another version of this tool: resolved again, and offline that is a stop, never the old one
        kept = map_runs.read_json(self.path)
        kept['sources']['CrateA']['tool'] = piece_sources.VERSION - 1
        map_runs.write_json(self.path, kept)
        with self.assertRaises(Stop) as stop:
            piece_sources.Sources(self.path).name('CrateA')
        self.assertEqual((stop.exception.status, stop.exception.code), (UNAVAILABLE, 'no-server'))
        piece_sources.Sources(self.path, self.stand.client).name('CrateA')
        self.assertEqual(len(self.asked('/library/piece.json')), before + 2)
        # a file of another version is not read at all
        kept['version'] = piece_sources.VERSION + 1
        map_runs.write_json(self.path, kept)
        self.assertEqual(piece_sources.Sources(self.path).kept['sources'], {})

    def test_lighter(self):
        crate = self.sources.name('CrateA')
        lighter = dict(crate['parts'][0], package=sf.MAP, actor=P + 'XComDestructibleActor_3')
        self.sources.kept['lighter']['URB_Other:XComLevelActor_7'] = lighter
        self.assertEqual(self.sources.lighter(crate['parts'][0]), lighter)
        self.assertIsNone(self.sources.lighter(lighter))


def quiet(act):
    """`act()` with the progress lines it writes kept off the test's output."""
    err, real = io.StringIO(), sys.stderr
    sys.stderr = err
    try:
        return act()
    finally:
        sys.stderr = real


class KeptAgainstFresh(fx.Computer):
    """A source asked for with prefer=<map>, kept in sources.json and asked for again after the preferred map was
    prepared, exported again or found to have no such piece: the same donor, box and warning a lookup with nothing kept
    gives, a donor's lighter placing going with it, and a cache whose inputs stand asking and measuring nothing (KB-85)."""

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.library = sf.Library()
        # (the library keeps one placing a piece, here another map's: the preferred map's own is read from its scene)
        self.library.entries.append(sf.entry('crate-far', 'CrateFar', sf.OTHER, 'XComLevelActor_7', 4, mesh='Pack.Meshes.CrateA'))
        self.library.entries.append(sf.entry('rail-far', 'RailFar', sf.OTHER, 'XComLevelActor_7', 4, mesh='Pack.Meshes.NoSuchMesh'))
        self.stand = sf.Stand(self, library=self.library)
        self.path = self.ws.maps / 'yard' / 'sources.json'
        self.fresh_count = 0

    def kept(self):
        return piece_sources.Sources(self.path, self.stand.client)

    def fresh(self, name):
        """The same request with nothing kept: (its Sources, the source)."""
        self.fresh_count += 1
        sources = piece_sources.Sources(self.ws.maps / ('fresh%d' % self.fresh_count) / 'sources.json', self.stand.client)
        return sources, quiet(lambda: sources.name(name, prefer=sf.MAP))

    def costs(self):
        """(the pieces' records asked for, the measures asked for) so far."""
        return len(self.stand.asked('GET', '/library/piece.json')), len(self.library.measured)

    def as_fresh(self, name):
        """The request answered from sources.json, held to a fresh lookup's donor, box and warning, then kept."""
        kept = self.kept()
        source = quiet(lambda: kept.name(name, prefer=sf.MAP))
        costs = self.costs()
        fresh_sources, fresh = self.fresh(name)
        self.assertEqual([(p['package'], p['actor']) for p in source['parts']], [(p['package'], p['actor']) for p in fresh['parts']])
        self.assertEqual((source['box'], source['packages']), (fresh['box'], fresh['packages']))
        self.assertEqual(list(kept.fallbacks.values()), list(fresh_sources.fallbacks.values()))
        kept.save()
        return kept, source, costs

    def test_preparing_the_preferred_map_is_seen_by_the_kept_source(self):
        # the review's case: resolved before the preferred map was prepared, from another map, and said so
        first = self.kept()
        crate = quiet(lambda: first.name('CrateFar', prefer=sf.MAP))
        self.assertEqual(crate['packages'], {sf.OTHER: sf.OTHER_SHA})
        self.assertIn('is not prepared here', first.fallbacks['CrateFar@URB_Spine'])
        first.save()
        # prepared, and asked again: the map's own placing, measured anew, with no warning
        sf.write_scene(self.ws.cache)
        measured = len(self.library.measured)
        kept, crate, _ = self.as_fresh('CrateFar')
        self.assertEqual((crate['packages'], game_short(crate['parts'][0]['actor'])), ({sf.MAP: sf.SHA}, 'XComDestructibleActor_3'))
        self.assertEqual(kept.fallbacks, {})
        self.assertEqual(crate['box'], self.library.boxes['XComDestructibleActor_3'])
        self.assertGreater(len(self.library.measured), measured)
        # and now it stands: read again, nothing is asked or measured
        before = self.costs()
        again = self.kept()
        self.assertEqual(quiet(lambda: again.name('CrateFar', prefer=sf.MAP)), crate)
        self.assertEqual(self.costs(), before)

    def test_a_prepared_map_without_the_piece_keeps_the_donor_and_says_why(self):
        first = self.kept()
        quiet(lambda: first.name('RailFar', prefer=sf.MAP))
        self.assertIn('is not prepared here', first.fallbacks['RailFar@URB_Spine'])
        first.save()
        sf.write_scene(self.ws.cache)
        measured = len(self.library.measured)
        kept, rail, _ = self.as_fresh('RailFar')
        self.assertEqual(rail['packages'], {sf.OTHER: sf.OTHER_SHA})
        self.assertIn('RailFar: URB_Spine places none', kept.fallbacks['RailFar@URB_Spine'])
        self.assertEqual(len(self.library.measured) - measured, 1)      # (the fresh lookup's alone: the same donor keeps its box)

    def test_mesh_follows_the_prepared_export(self):
        sf.write_scene(self.ws.cache)
        sources = self.kept()
        first = sources.mesh(sf.MAP, 'CrateA')
        data = sf.scene_data()
        data['objects'] = [o for o in data['objects'] if not o['actor'].endswith('XComDestructibleActor_3')]
        for old in (self.ws.cache / sf.MAP).glob('*-map'):
            shutil.rmtree(old)
        sf.write_scene(self.ws.cache, data, version=sf.EXPORTER + 1)
        second = sources.mesh(sf.MAP, 'CrateA')
        self.assertNotEqual(first['meshLookup']['actor'], second['meshLookup']['actor'])

    def test_another_export_of_the_preferred_map_is_looked_at_again(self):
        sf.write_scene(self.ws.cache)
        self.as_fresh('CrateFar')
        # exported again by a newer exporter, the placing it had gone: the other placing, measured anew
        data = sf.scene_data()
        data['objects'] = [o for o in data['objects'] if not o['actor'].endswith('XComDestructibleActor_3')]
        for old in (self.ws.cache / sf.MAP).glob('*-map'):
            shutil.rmtree(old)
        sf.write_scene(self.ws.cache, data, version=sf.EXPORTER + 1)
        kept, crate, _ = self.as_fresh('CrateFar')
        self.assertEqual(game_short(crate['parts'][0]['actor']), 'XComDestructibleActor_1')
        self.assertEqual(crate['lookup']['scene']['exporter'], sf.EXPORTER + 1)

    def test_a_lighter_placing_goes_with_its_donor_unless_another_source_copies_it(self):
        for shared in (False, True):
            with self.subTest(shared=shared):
                shutil.rmtree(self.ws.cache, True)
                self.path.unlink(missing_ok=True)
                first = self.kept()
                crate = quiet(lambda: first.name('CrateFar', prefer=sf.MAP))
                if shared:
                    quiet(lambda: first.name('CrateA'))         # (the most placed CrateA: the same placing of URB_Other)
                lighter = dict(crate['parts'][0], package=sf.OTHER, actor=P + 'XComLevelActor_9')
                first.kept['lighter']['URB_Other:XComLevelActor_7'] = lighter
                first.save()
                sf.write_scene(self.ws.cache)
                kept = self.kept()
                quiet(lambda: kept.name('CrateFar', prefer=sf.MAP))
                if shared:
                    self.assertEqual(kept.kept['lighter'], {'URB_Other:XComLevelActor_7': lighter})
                    self.assertEqual(kept.dropped, {})
                else:
                    self.assertEqual(kept.kept['lighter'], {})
                    self.assertIn('URB_Other:XComLevelActor_7', kept.dropped['URB_Other:XComLevelActor_7'])

    def test_a_source_kept_before_its_lookup_was_is_looked_at_once(self):
        sf.write_scene(self.ws.cache)
        first = self.kept()
        quiet(lambda: first.name('CrateFar', prefer=sf.MAP))
        first.save()
        old = map_runs.read_json(self.path)
        old['sources']['CrateFar@URB_Spine'].pop('lookup')       # (as an older map maker kept it)
        map_runs.write_json(self.path, old)
        before = self.costs()
        kept = self.kept()
        crate = quiet(lambda: kept.name('CrateFar', prefer=sf.MAP))
        self.assertEqual(self.costs()[1], before[1])                # the same donor: its box stands, nothing measured
        self.assertIn('lookup', crate)


class ResolveCommand(fx.Computer):
    def test_sources_resolve(self):
        ws = self.workspace()
        library = sf.Library()
        stand = sf.Stand(self, ws, library)
        folder, _ = sf.make_map(ws, store=stand.projects)
        with stand.serving():
            code, answer, _ = sf.run_main('sources', 'resolve', 'yard', 'CrateA', 'URB_Spine:XComLevelActor_9', 'NoSuchPiece',
                                          '--workspace', ws.root)
        self.assertEqual(code, 1)       # the piece that is not there fails it
        self.assertEqual(sorted(answer['data']['sources']), ['CrateA', 'URB_Spine:XComLevelActor_9'])
        self.assertEqual([f['code'] for f in answer['findings'] if f['level'] == 'error'], ['no-piece'])
        self.assertEqual(sorted(json.loads(folder.sources_file.read_text(encoding='utf-8'))['sources']), ['CrateA', 'URB_Spine:XComLevelActor_9'])
        # --prefer: a library name's placing in that map, as a generator's prefer; one it does not place is said
        with stand.serving():
            code, answer, _ = sf.run_main('sources', 'resolve', 'yard', 'CrateA', 'RailLong', 'URB_Spine:XComLevelActor_9', '--prefer', sf.OTHER,
                                          '--workspace', ws.root)
        self.assertEqual(code, 0, answer)
        self.assertEqual(sorted(answer['data']['sources']), ['CrateA', 'RailLong', 'URB_Spine:XComLevelActor_9'])
        self.assertEqual(answer['data']['sources']['CrateA']['name'], 'CrateA@URB_Other')
        [other] = [f for f in answer['findings'] if f['code'] == 'other-map']
        self.assertEqual(other['level'], 'warning')
        self.assertIn('RailLong: URB_Other is not prepared here (mapmaker prepare URB_Other, for its own placing), so it is '
                      'URB_Spine\'s XComLevelActor_9', other['message'])
        # the preferred map prepared since: the listing says the lookup is to be made again, the rest stand
        sf.write_scene(ws.cache, sf.scene_data(name=sf.OTHER, sha=sf.OTHER_SHA))
        with stand.serving():
            code, answer, _ = sf.run_main('sources', 'resolve', 'yard', '--workspace', ws.root)
        self.assertEqual(code, 0, answer)
        [stale] = [f for f in answer['findings'] if f['code'] == 'stale']
        self.assertEqual(stale['where'], 'RailLong@URB_Other')
        self.assertIn('looked up again when next used', stale['message'])


class MaterialsCommand(fx.Computer):
    """mapmaker looks material: the game's materials by name, from the server's index (material_index.py's routes)."""

    ENTRY = dict(path='TexLibrary_Surfaces.Materials.WallBrickD_Tan', name='WallBrickD_Tan', cls='MaterialInstanceConstant',
                 root='GEN_MaterialParents.Master_Materials.BLDG_Enterable', permutation='own', blend='BLEND_Opaque',
                 tags=['stone'], tiling=dict(kind='tiles', why='its uses run past one repeat and agree on it'),
                 repeat=dict(u=192.0, v=192.1, spread=[0.999, 1.001], uses=27, source='uses'),
                 support=dict(plain='measured', fracturing='untested'), uses=dict(plain=113, fracturing=0), holders=15,
                 source='Act1_IntroLevel', bytes=38828, paint='ffffffff', twin=None, swatch='a9ded904d43ecea4')

    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = sf.Stand(self, self.ws)
        self.ready, self.stale = False, None
        routes = self.stand.editor.routes
        routes[('GET', '/materials.json')] = lambda body: dict(
            ready=self.ready, stale=self.stale, summary=dict(game=5025) if self.ready else None,
            scan=dict(state='ready' if self.ready else 'idle'), last=None)

        def scanned(body):
            self.ready = True
            return dict(state='ready', progress=dict(what='reading the materials', done=2, total=2, fraction=1.0))
        routes[('POST', '/materials/scan')] = lambda body: (202, dict(state='running'))
        routes[('GET', '/materials/scan.json')] = sf.scripted([
            dict(state='running', progress=dict(what='reading the materials', done=1, total=2, fraction=0.5)), scanned])
        routes[('POST', '/materials/search.json')] = lambda body: dict(
            total=3, entries=[self.ENTRY], stale=self.stale, summary=dict(game=5025))

    def run_looks(self, *words):
        with self.stand.serving():
            return sf.run_main('looks', 'material', *words, '--workspace', self.ws.root)

    def test_an_index_not_made_is_said_with_how_to_make_it(self):
        code, answer, _ = self.run_looks('brick')
        self.assertEqual((code, answer['status'], answer['data']['code']), (4, UNAVAILABLE, 'materials-not-scanned'))
        self.assertIn("has not been built in this workspace's cache", answer['summary'])
        self.assertTrue(answer['next'].startswith('mapmaker looks material --scan'))
        self.assertEqual(self.stand.asked('POST', '/materials/search.json'), [])

    def test_a_scan_then_a_search_by_words_and_filters(self):
        code, answer, err = self.run_looks('brick', 'wall', '--scan', '--tiles', '--on', 'plain', '--setting', 'stone',
                                           '--limit', '1')
        self.assertEqual(code, 0, answer)
        self.assertEqual(len(self.stand.asked('POST', '/materials/scan')), 1)
        self.assertIn('reading the materials 1/2', err)
        [(_, _, body)] = self.stand.asked('POST', '/materials/search.json')
        self.assertEqual(body, dict(words='brick wall', setting='stone', tiles=True, on='plain', limit=1))
        self.assertEqual((answer['data']['materials'], answer['data']['total']), ([self.ENTRY], 3))
        lines = answer['summary'].splitlines()
        self.assertTrue(lines[0].startswith('TexLibrary_Surfaces.Materials.WallBrickD_Tan'), lines[0])
        self.assertIn('tiles 192x192', lines[0])
        self.assertIn('plain measured', lines[0])
        self.assertEqual(lines[1], '... and 2 more (add a word, or --limit)')
        self.assertIn('--on wall, floor or ground lists those a made piece of that kind takes on its zones', answer['summary'])
        # made: no second scan, and an index out of date is said
        self.stale = dict(changed=['URB_Bar'], missing=[], gone=[], inputs=['Textures.tfc'])
        code, answer, _ = self.run_looks('brick')
        self.assertEqual(code, 0, answer)
        self.assertEqual(len(self.stand.asked('POST', '/materials/scan')), 1)
        [warning] = [f for f in answer['findings'] if f['code'] == 'materials-stale']
        self.assertIn('1 map, Textures.tfc', warning['message'])

    def test_native_surface_paint_support_keeps_the_original_colour(self):
        self.ready = True
        path = 'GroundForest.Materials.GroundForest_Dirt'
        self.ENTRY = dict(self.ENTRY, path=path, paint='0000ff00')
        code, answer, _ = self.run_looks('GroundForest')
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['materials'][0]['paint'], '0000ff00')
        self.assertEqual(answer['data']['surfacePaint'][path]['layers'], ['earth', 'grass', 'leaves'])
        self.assertEqual(answer['data']['surfacePaint'][path]['modes'], ['native', 'baked'])
        self.assertIn('original ground look', answer['summary'])

    def test_texture_brush_search_lists_individual_game_pictures(self):
        self.ready = True
        path = 'TexLibrary_Floor.Textures.WoodDiffuse'
        row = dict(status='offered', path=path, name='Wood', kind='wood', picture=True,
                   tags=['wood'], tiling='tiles')
        self.stand.editor.routes[('POST', '/materials/offer.json')] = lambda body: dict(
            rows=[row, dict(row, status='refused'), dict(row, tiling='atlas')])
        code, answer, _ = self.run_looks('wood', '--on', 'paint', '--tiles')
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['materials'], [dict(row, brush=dict(game=path))])
        self.assertEqual(self.stand.asked('POST', '/materials/offer.json')[0][-1], dict(on='paint'))

    def test_on_a_kind_of_made_piece_the_answer_says_it_is_offered(self):
        offered = dict(self.ENTRY, fitness=dict(use='fracturing', status='offered', evidence='measured', tiling='tiles',
                                                repeat=dict(u=192.0, v=192.1), destroyed='Brick.Materials.Brick_Brown_Destroyed'))
        self.stand.editor.routes[('POST', '/materials/search.json')] = lambda body: dict(total=1, entries=[offered], stale=None,
                                                                                        summary=dict(game=5025))
        self.ready = True
        code, answer, _ = self.run_looks('brick', '--on', 'wall')
        self.assertEqual(code, 0, answer)
        [(_, _, body)] = self.stand.asked('POST', '/materials/search.json')
        self.assertEqual(body['on'], 'wall')
        self.assertIn('offered (measured), breaks to its twin', answer['summary'].splitlines()[0])
        self.assertIn('offered on a made wall by the rule the Build keeps', answer['summary'])

    def test_the_material_flags_belong_to_material(self):
        with self.stand.serving():
            code, answer, _ = sf.run_main('looks', 'wall', 'brick', '--tiles', '--workspace', self.ws.root)
        self.assertEqual((code, answer['status']), (2, USAGE))
        self.assertIn('--tiles is for mapmaker looks material only', answer['summary'])

    def test_an_editor_without_the_index_says_so(self):
        del self.stand.editor.routes[('GET', '/materials.json')]
        code, answer, _ = self.run_looks('brick')
        self.assertEqual((code, answer['data']['code']), (4, 'no-material-index'))


def game_short(actor):
    return actor.split('.')[-1]


if __name__ == '__main__':
    unittest.main()
