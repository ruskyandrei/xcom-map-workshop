"""Plain Enemy Within under the asset library (the asset library plan, 4 and 8; stage M5). What the library's work reads
of an install, read in the code: the maps list (DefaultMaps.ini, which plain EW has, its display names without
Long War's " |0"), the donor maps it names that Firaxis cooked (library_donors.donors: licensee 64, which plain EW's
maps are too), the shader and texture caches, the blank stage (Bake preview) and the material control's map (URB_Bar);
none of Long War's own files (DefaultLWRebalance.ini or DefaultLZMutator.ini). On a generated plain install of
made-up maps (its config and cooked folders, no Long War file), with the same install as LWR beside it:

- it is told as plain EW (settings.game_kind 'ew') and its donor maps are found from its maps list as LWR's are;
- the material index scans it, publishes, names its install, and is stale when a map changes and not before;
- a game material's map changed on disk makes a build of it stale (asset_pins.material_changes), as on LWR;
- Bake preview keys on its blank stage;
- the limit, said in words: the support table's one game run (EXP-146, a PROP_Objects copy drawn) was played on LWR, so
  on plain EW a material it covers is offered as measured, naming that run and the install it was played on, never
  as played (material_rows.support).
"""
import hashlib
import os
import shutil
import sys
import tempfile
import unittest
from pathlib import Path
from unittest import mock

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE))
import asset_pins  # noqa: E402
import bake_preview  # noqa: E402
import installs  # noqa: E402
import library_donors  # noqa: E402
import material_index as mi  # noqa: E402
import material_rows  # noqa: E402
import material_scan  # noqa: E402
import settings  # noqa: E402
from viewer_fixtures import game_folder, material_map, material_schema  # noqa: E402


class Shaders:
    """The install's shader cache stood in for: every material draws with these factories."""
    def __init__(self, game, keep=None):
        pass

    def __call__(self, materials, path):
        return dict(match='exact', map=7, factories={'FLocalVertexFactory': 3})


def install(root, kind):
    """A generated install of `kind` ('ew' or 'lwr'): its maps list naming URB_Bar, its cooked folder holding URB_Bar
    as a made-up map the index reads and the blank stage; plain EW with no Long War file and its names without " |0"."""
    game = Path(root)
    game_folder(game, b"", kind=kind)
    config = game / 'XEW' / 'XComGame' / 'Config'
    if kind == 'ew':
        (config / 'DefaultLZMutator.ini').unlink()
        maps = config / 'DefaultMaps.ini'
        maps.write_bytes(maps.read_bytes().replace(b' |0"', b'"'))
    cooked = settings.game_cooked(game)
    (cooked / 'URB_Bar.upk').write_bytes(material_map()[0])
    (cooked / 'CB2_MP_Blank.upk').write_bytes(b'the blank stage')
    return game


class PlainEnemyWithin(unittest.TestCase):
    def setUp(self):
        self.root = Path(tempfile.mkdtemp(prefix='plain-ew-'))
        self.addCleanup(shutil.rmtree, self.root, ignore_errors=True)
        self.plain, self.lwr = install(self.root / 'EW', 'ew'), install(self.root / 'LWR', 'lwr')
        for p in (mock.patch.object(material_scan, '_schema', lambda folder: material_schema()),
                  mock.patch.object(mi, 'Shaders', Shaders)):
            p.start()
            self.addCleanup(p.stop)

    def test_it_is_told_and_its_donor_maps_found_from_its_maps_list(self):
        config = self.plain / 'XEW' / 'XComGame' / 'Config'
        self.assertEqual((settings.game_kind(self.plain), settings.game_kind(self.lwr)), ('ew', 'lwr'))
        self.assertFalse((config / 'DefaultLWRebalance.ini').exists() or (config / 'DefaultLZMutator.ini').exists())
        self.assertNotIn(' |0"', installs.maps_text(self.plain))
        plain = [(n, role) for n, role, _ in library_donors.donors(self.plain)]
        self.assertIn(('URB_Bar', 'base'), plain)
        self.assertEqual(plain, [(n, role) for n, role, _ in library_donors.donors(self.lwr)])

    def test_the_material_index_scans_it_and_is_stale_when_a_map_changes(self):
        cache = self.root / 'cache'
        result = mi.scan(self.plain, cache, jobs=1, pool=False, wait=5)
        self.assertEqual((result['state'], result['failed']), ('done', []))
        index = mi.load_index(cache)
        self.assertEqual(index['install'], dict(kind='ew', label='Enemy Within'))
        self.assertIn('Kit.Wall', {e['path'] for e in index['materials']})
        self.assertIsNone(mi.stale(index, self.plain))
        bar = settings.game_cooked(self.plain) / 'URB_Bar.upk'
        bar.write_bytes(material_map(tile=4.0)[0])
        later = bar.stat().st_mtime + 60          # (a map is judged changed by its size and time, as the scan judges it)
        os.utime(bar, (later, later))
        self.assertEqual(mi.stale(index, self.plain)['changed'], ['URB_Bar'])

    def test_a_game_materials_map_changed_makes_a_build_stale(self):
        holder = settings.game_cooked(self.plain) / 'URB_Bar.upk'
        manifest = dict(namedMaterials=dict(materials=[dict(
            path='Kit.Wall', how='holder', package='URB_Bar', sha256=hashlib.sha256(holder.read_bytes()).hexdigest(),
            file=asset_pins.INSTALL + '\\XEW\\XComGame\\CookedPCConsole\\URB_Bar.upk')]))
        self.assertEqual(asset_pins.material_changes(manifest, self.plain), [])
        holder.write_bytes(material_map(tile=4.0)[0])
        later = holder.stat().st_mtime + 60
        os.utime(holder, (later, later))
        (found,) = asset_pins.material_changes(manifest, self.plain)
        self.assertEqual((found['id'], found['game']), ('Kit.Wall', True))

    def test_bake_preview_keys_on_its_blank_stage(self):
        self.assertEqual(bake_preview.stage_digest(self.plain), hashlib.sha256(b'the blank stage').hexdigest())

    def test_the_support_tables_run_played_on_lwr_is_named_not_taken_on_plain_ew(self):
        e = dict(rootHeld=True, root='Kit.PROP_Objects', permutation='none',
                 shader=dict(match='exact', map=7, factories={'FLocalVertexFactory': 3}),
                 uses=dict(plain=3, debris=0, fracturing=0))
        lwr, plain = material_rows.support(e, 'plain', 'lwr'), material_rows.support(e, 'plain', 'ew')
        self.assertEqual((lwr['status'], lwr['evidence']), ('played', 'EXP-146'))
        self.assertEqual(plain['status'], 'measured')
        self.assertIn('on lwr (EXP-146)', plain['reason'])


if __name__ == '__main__':
    unittest.main()
