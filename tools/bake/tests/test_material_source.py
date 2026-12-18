"""Where a material named by its path comes from (material_source.py; the asset library plan, 11.2): on a scratch
install of made-up maps (fixtures.material_map: a material Kit.Wall, an instance of Kit.Master, with its texture and a
mesh drawing it) indexed by the material index, and a made-up destination map. Each preference (the destination's own,
an always-loaded package's, the lightest holder), a holder holding another version (the index's and one found only on
opening the file), the tie-break between holders of the same weight, a changed install, a pinned map, a cache with no
index, and bringing: each dependency once, the startup import, the written map holding them."""
import os
from pathlib import Path
import sys
import tempfile
import time
import unittest
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
from fixtures import material_map, material_schema  # noqa: E402
import material_source as ms  # noqa: E402
from library_donors import digest_of  # noqa: E402
import material_index as mi  # noqa: E402
import material_scan  # noqa: E402
import settings  # noqa: E402
import transplant  # noqa: E402
from package import Package  # noqa: E402

PATH = 'Kit.Wall'


class Install(unittest.TestCase):
    """A scratch install (<root>/game) of made-up maps and a scratch cache; the donor lists and the script packages'
    schema stood in for; a destination map outside the install."""

    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        self.root = Path(tmp.name)
        self.game, self.cache = self.root / 'game', self.root / 'cache'
        self.cooked = settings.game_cooked(self.game)
        self.cooked.mkdir(parents=True)
        self.clock = time.time() - 86400
        patches = [mock.patch.object(mi, 'donors', self.donors),
                   mock.patch.object(mi, 'imported_donors', lambda imported: []),
                   mock.patch.object(material_scan, '_schema', lambda folder: material_schema())]
        for p in patches:
            p.start()
            self.addCleanup(p.stop)
        self.opened = {}

    def donors(self, game, imported=None):
        names = sorted(f.stem for f in self.cooked.glob('*.upk') if f.stem not in ms.ALWAYS_LOADED)
        return [(n, 'base', self.cooked / (n + '.upk')) for n in names]

    def put(self, name, folder=None, **made):
        """The made-up map material_map(**made) written as `name` (in the install unless `folder`), its time a minute
        on from the last one's."""
        folder = folder or self.cooked
        folder.mkdir(parents=True, exist_ok=True)
        data, tfc = material_map(**made)
        file = folder / (name + '.upk')
        file.write_bytes(data)
        self.clock += 60
        os.utime(file, (self.clock, self.clock))
        if tfc:
            (folder / 'Textures.tfc').write_bytes(tfc)
        return file

    def index(self):
        result = mi.scan(self.game, self.cache, jobs=1, pool=False, wait=5)
        self.assertEqual(result['state'], 'done')
        return mi.load_index(self.cache)

    def entries(self, *wanted):
        return ms.lookup(self.cache, self.game, wanted or [PATH])[0]

    def dest(self, **made):
        return transplant.Destination(self.put('URB_Dest', self.root / 'dest', **dict(dict(kit='Dest'), **made)))

    def opener(self, package):
        if package not in self.opened:
            self.opened[package] = transplant.Donor(self.cooked / (package + '.upk'), material_schema())
        return self.opened[package]

    def choose(self, dest, entries, **options):
        return ms.choose(dest, [PATH], entries, self.opener, **options)[PATH]


class Preferences(Install):
    def test_the_lightest_holder_by_what_it_adds(self):
        # (URB_Heavy's master's expression saves a long Desc: the same material, more bytes to bring)
        self.put('URB_Heavy', desc='x' * 200)
        self.put('URB_Light')
        self.index()
        entries = self.entries()
        self.assertEqual([h['package'] for h in entries[PATH]['holders']], ['URB_Light', 'URB_Heavy'])
        got = self.choose(self.dest(), entries)
        self.assertEqual((got['how'], got['package']), ('holder', 'URB_Light'))
        self.assertEqual(got['sha256'], digest_of(self.cooked / 'URB_Light.upk'))
        self.assertGreater(got['bytes'], 0)
        self.assertEqual(got['objects'], entries[PATH]['holders'][0]['objects'])
        self.assertEqual((got['rejected'], got['differs'], got['notes']), ([], [], []))

    def test_the_destinations_own_comes_first(self):
        self.put('URB_A')
        self.index()
        got = self.choose(self.dest(kit='Kit'), self.entries())
        self.assertEqual((got['how'], got['package'], got['bytes'], got['notes']), ('here', 'URB_Dest', 0, []))

    def test_the_destinations_own_other_version_is_drawn_and_named(self):
        self.put('URB_A')
        self.index()
        got = self.choose(self.dest(kit='Kit', tile=5.0), self.entries())
        self.assertEqual((got['how'], got['differs']), ('here', ['values']))
        self.assertEqual([n['code'] for n in got['notes']], ['here-differs'])

    def test_an_always_loaded_packages_comes_before_a_holder(self):
        self.put('URB_A')
        self.put('Startup')
        self.index()
        startup = ms.always_loaded(self.game)
        self.assertEqual(startup[PATH], ('Startup', 'MaterialInstanceConstant'))
        got = self.choose(self.dest(), self.entries(), startup=startup)
        self.assertEqual((got['how'], got['package'], got['bytes']), ('startup', 'Startup', 0))

    def test_a_pinned_map_is_taken_as_it_is(self):
        self.put('URB_Heavy', desc='x' * 200)
        self.put('URB_Light')
        self.index()
        got = self.choose(self.dest(), self.entries(), pins={PATH: 'URB_Heavy'})
        self.assertEqual((got['how'], got['package']), ('pinned', 'URB_Heavy'))
        got = self.choose(self.dest(), self.entries(), pins={PATH: 'URB_Light'})
        self.assertEqual((got['how'], got['package']), ('pinned', 'URB_Light'))
        got = ms.choose(self.dest(), ['Kit.Nothing'], {}, self.opener, pins={'Kit.Nothing': 'URB_Light'})['Kit.Nothing']
        self.assertEqual((got['how'], got['code']), ('unavailable', 'not-held'))

    def test_what_no_map_holds_is_unavailable(self):
        self.put('URB_A')
        self.index()
        got = ms.choose(self.dest(), ['Kit.Nothing'], self.entries('Kit.Nothing'), self.opener)['Kit.Nothing']
        self.assertEqual((got['how'], got['code']), ('unavailable', 'not-indexed'))
        with self.assertRaises(ms.Unavailable) as caught:
            ms.bring(self.dest(), {'Kit.Nothing': got}, self.opener)
        self.assertEqual(caught.exception.code, 'not-indexed')


class Versions(Install):
    def test_a_holder_of_another_version_is_never_the_source(self):
        # (URB_Odd's Kit.Wall has another Tile: the index lists it apart, and the choice names it as rejected)
        self.put('URB_A')
        self.put('URB_B')
        self.put('URB_Odd', tile=5.0)
        self.index()
        entries = self.entries()
        self.assertEqual([d['packages'] for d in entries[PATH]['differing']], [['URB_Odd']])
        got = self.choose(self.dest(), entries)
        self.assertEqual((got['how'], got['package']), ('holder', 'URB_A'))
        self.assertEqual(got['rejected'], [dict(package='URB_Odd', why='another version', differs=['scalars'])])

    def test_a_holder_found_another_version_on_opening_is_rejected(self):
        # (the index's holder URB_A rewritten with another Tile after the scan, the index not told: its file is opened,
        # compared down the chain and rejected; URB_B is taken)
        self.put('URB_A')
        self.put('URB_B', cache=None)
        self.index()
        entries = self.entries()
        self.put('URB_A', tile=7.0)
        got = self.choose(self.dest(), entries)
        self.assertEqual((got['how'], got['package']), ('holder', 'URB_B'))
        self.assertEqual(got['rejected'], [dict(package='URB_A', why='another version', differs=['values'])])
        # every holder another version: none
        self.put('URB_B', tile=7.0)
        self.opened.clear()
        got = self.choose(self.dest(), entries)
        self.assertEqual((got['how'], got['code']), ('unavailable', 'no-compatible'))
        self.assertIn('values', got['words'])

    def test_the_comparison_reads_parent_switches_textures_and_formats(self):
        self.put('URB_A')
        self.index()
        entry = self.entries()[PATH]
        mine = ms.describe(Package(self.cooked / 'URB_A.upk'), PATH)
        want = ms.reference(entry)
        self.assertEqual(ms.differs(mine, want), [])
        self.assertEqual(mine['parent'], 'Kit.Master')
        self.assertEqual(mine['textures'], {'Diffuse': 'Kit.Wall_DIF'})
        self.assertEqual(mine['formats'], {'Kit.Wall_DIF': ['PF_DXT1', [8, 8]]})
        self.assertEqual(ms.differs(dict(mine, parent='Kit.Other'), want), ['parent'])
        self.assertEqual(ms.differs(dict(mine, textures={'Diffuse': 'Kit.Other_DIF'}), want), ['textures'])
        self.assertEqual(ms.differs(dict(mine, switches={'Damaged': True}), want), ['switches'])
        self.assertEqual(ms.differs(dict(mine, formats={'Kit.Wall_DIF': ['PF_DXT5', [8, 8]]}), want), ['formats'])
        # (switches and texture defaults are the root's: not compared where one side lacks it)
        self.assertEqual(ms.differs(dict(mine, switches={'Damaged': True}, rootHeld=False), want), [])


class Ties(Install):
    def test_holders_of_one_weight_go_by_name_whatever_their_order(self):
        self.put('URB_Q')
        self.put('URB_P')
        self.index()
        entries = self.entries()
        holders = entries[PATH]['holders']
        self.assertEqual({(h['bytes'], h['objects']) for h in holders}, {(holders[0]['bytes'], holders[0]['objects'])})
        first = self.choose(self.dest(), entries)
        reversed_ = dict(entries, **{PATH: dict(entries[PATH], holders=list(reversed(holders)))})
        second = self.choose(self.dest(), reversed_)
        self.assertEqual((first['package'], second['package']), ('URB_P', 'URB_P'))
        # (only one of a weight is opened)
        self.assertEqual(sorted(self.opened), ['URB_P'])


class Changes(Install):
    def test_a_changed_install_asks_for_a_new_choice(self):
        self.put('URB_A')
        self.index()
        entries = self.entries()
        sources = ms.choose(self.dest(), [PATH], entries, self.opener)
        self.assertEqual(ms.changed(sources), [])
        self.put('URB_A', paint=bytes([10, 20, 30, 255]))     # (the map's own piece repainted: another file)
        self.assertEqual(ms.changed(sources), [PATH])
        self.opened.clear()
        with self.assertRaises(ms.Unavailable) as caught:
            ms.bring(self.dest(), sources, self.opener)
        self.assertEqual(caught.exception.code, 'source-changed')
        # chosen again against the install as it is now: the index's notes say it is stale, the new file is chosen
        entries, notes = ms.lookup(self.cache, self.game, [PATH])
        self.assertEqual([n['code'] for n in notes], ['materials-stale'])
        again = ms.choose(self.dest(), [PATH], entries, self.opener)
        self.assertEqual(ms.changed(again), [])
        ms.bring(self.dest(), again, self.opener)

    def test_a_cache_with_no_index_says_so_and_what_makes_it(self):
        self.put('URB_A')
        entries, notes = ms.lookup(self.cache, self.game, [PATH])
        self.assertEqual([h['package'] for h in entries[PATH]['holders']], ['URB_A'])
        self.assertEqual([n['code'] for n in notes], ['materials-not-scanned'])
        self.assertIn('Cache everything', notes[0]['words'])
        self.assertIn(ms.SCAN, notes[0]['words'])
        self.assertEqual(self.choose(self.dest(), entries)['package'], 'URB_A')
        # (its chain's master looked up with it)
        self.assertIn('Kit.Master', entries)


class Bringing(Install):
    def test_each_dependency_is_brought_once_and_the_map_holds_them(self):
        self.put('URB_A')
        self.index()
        dest = self.dest()
        wanted = [PATH, 'Kit.Master']
        sources = ms.choose(dest, wanted, self.entries(*wanted), self.opener)
        self.assertEqual({s['package'] for s in sources.values()}, {'URB_A'})
        report = ms.bring(dest, sources, self.opener)
        self.assertEqual([(r['package'], r['paths']) for r in report['rows']], [('URB_A', wanted)])
        brought = [b['object'] for b in report['rows'][0]['brought']]
        self.assertEqual(sorted(brought), sorted(set(brought)))
        self.assertIn('Kit.Master', brought)
        self.assertIn('Kit.Wall_DIF', brought)
        # a second bring of the same sources into the same map brings nothing more; a new choice finds them here
        again = ms.bring(dest, sources, self.opener)
        self.assertEqual(again['rows'][0]['objectsBrought'], 0)
        self.assertEqual(ms.choose(dest, [PATH], self.entries(), self.opener)[PATH]['how'], 'here')
        out = self.root / 'out' / 'URB_Dest.upk'
        out.parent.mkdir()
        dest.g.write(str(out))
        q = Package(out)
        self.assertGreater(ms.find(q, PATH), 0)
        self.assertEqual(sum(1 for path in q.paths if path == 'Kit.Master'), 1)
        self.assertEqual(q.name(q.own(ms.find(q, PATH), 'Parent')), 'Kit.Master')

    def test_an_always_loaded_material_is_imported(self):
        self.put('URB_A')
        self.put('Startup')
        self.index()
        dest = self.dest()
        sources = ms.choose(dest, [PATH], self.entries(), self.opener, startup=ms.always_loaded(self.game))
        report = ms.bring(dest, sources, self.opener)
        self.assertEqual((report['rows'], report['imported']), ([], [PATH]))
        out = self.root / 'out' / 'URB_Dest.upk'
        out.parent.mkdir()
        dest.g.write(str(out))
        q = Package(out)
        ref = ms.find(q, PATH)
        self.assertLess(ref, 0)
        self.assertEqual((q.name(ref), q.cls(ref)), (PATH, 'MaterialInstanceConstant'))

    def test_missing_leaves_out_what_the_destination_holds(self):
        self.put('URB_A')
        donor = self.opener('URB_A')
        wall, master = donor.p.by_name[PATH], donor.p.by_name['Kit.Master']
        self.assertEqual(ms.missing(self.dest(), donor, [wall, master, wall, -1, 0]), [wall, master])
        self.assertEqual(ms.missing(self.dest(kit='Kit'), donor, [wall, master]), [])


if __name__ == '__main__':
    unittest.main()
