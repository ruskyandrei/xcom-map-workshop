"""Materials made from pictures through mapmaker (material_commands.py; the asset library plan, 8; stage L4a): an agent
in a fresh workspace with nothing else installed makes one from two pictures (a preview writing nothing first), sees
each picture as read and as built, the green its normal map's name gave, its uses on PROP_Objects and its weight at
each size, checks it, changes its repeat and picture in a new revision, lists it to name on a zone, binds a model's
slot to it and back, is refused a picture the reader can't take with the remedy and nothing written, and deletes it
being told what names it. The user's own asset library is never read or written. Every picture is made by the test."""
import io
import json
import sys
import unittest

import mapmaking_fixtures as fx
from mapmaking_fixtures import box_model
import mapmaker


def png(size=(128, 64), rgb=(180, 150, 110)):
    from PIL import Image
    out = io.BytesIO()
    Image.new('RGB', size, rgb).save(out, 'PNG')
    return out.getvalue()


def main_json(*argv):
    out, real = io.StringIO(), sys.stdout
    sys.stdout = out
    try:
        code = mapmaker.main([str(a) for a in argv] + ['--json'])
    finally:
        sys.stdout = real
    return code, json.loads(out.getvalue())


class Materials(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.pictures = self.home / 'pictures'
        self.pictures.mkdir()
        (self.pictures / 'Dado_Color.png').write_bytes(png((256, 128), (40, 70, 160)))
        (self.pictures / 'Dado_NormalGL.png').write_bytes(png((256, 128), (128, 128, 255)))
        (self.pictures / 'Plaster.jpg').write_bytes(png())          # (a PNG under a JPEG's name: told by its bytes)
        (self.pictures / 'Plaster.gif').write_bytes(b'GIF89a' + bytes(64))
        self.user_assets = self.user / 'assets'

    def asset(self, *argv):
        return main_json('asset', *argv, '--workspace', self.ws.root)

    def test_an_agent_makes_shows_checks_and_changes_a_material(self):
        colour, normal = self.pictures / 'Dado_Color.png', self.pictures / 'Dado_NormalGL.png'
        code, answer = self.asset('new', 'material', 'blue-dado', '--name', 'Blue dado', '--colour', colour, '--normal',
                                  normal, '--repeat', '128x64', '--fit-across', '--surface', 'tile', '--preview')
        self.assertEqual((code, answer['status']), (0, 'ok'), answer)
        self.assertIn('Would make material blue-dado', answer['summary'])
        self.assertFalse((self.ws.assets / 'materials').exists())
        code, answer = self.asset('new', 'material', 'blue-dado', '--name', 'Blue dado', '--colour', colour, '--normal',
                                  normal, '--repeat', '128x64', '--fit-across', '--surface', 'tile')
        self.assertEqual((code, answer['revision']), (0, 1), answer)
        record = answer['data']['record']
        self.assertEqual((record['mapping'], record['repeat'], record['normal']),
                         ('along', [128.0, 64.0], dict(green='opengl', by='name')))
        self.assertEqual(sorted(record['files']), ['colour.png', 'normal.png'])
        self.assertIn('repeats along and fits once across', answer['summary'])
        self.assertIn('{"asset": "blue-dado", "revision": 1}', answer['next'])
        code, answer = self.asset('show', 'blue-dado', '--type', 'material')
        self.assertEqual(code, 0, answer)
        facts = answer['data']['material']
        self.assertEqual(facts['built']['Diffuse'], [256, 128])
        self.assertTrue(all(u['works'] and u['base'] == 'PROP_Objects' for u in facts['uses']))
        self.assertEqual([c['size'] for c in facts['weight']['choices']['colour']][:2], [[256, 128], [128, 64]])
        self.assertIn('normal-green', [f['code'] for f in answer['findings']])
        code, answer = self.asset('check', 'blue-dado', '--type', 'material')
        self.assertEqual(code, 0, answer)
        self.assertIn('every texture is made', answer['summary'])
        code, answer = self.asset('set', 'blue-dado', '--repeat', '96', '--normal-green', 'directx')
        self.assertEqual((code, answer['revision']), (0, 2), answer)
        code, answer = self.asset('show', 'blue-dado', '--type', 'material')
        self.assertEqual((answer['data']['record']['repeat'], answer['data']['record']['normal']['green']),
                         ([96.0, 96.0], 'directx'))
        code, answer = main_json('looks', 'material', '--mine', '--workspace', self.ws.root)
        self.assertEqual(code, 0, answer)
        self.assertEqual(answer['data']['materials'][0]['zone'], dict(asset='blue-dado', revision=2))
        self.assertTrue(answer['data']['materials'][0]['surfacePaint']['supported'])
        self.assertEqual(answer['data']['materials'][0]['brush'], dict(asset='blue-dado', revision=2))
        self.assertEqual(answer['data']['materials'][0]['surfacePaint']['sourceModes'], ['tiled', 'baked'])
        self.assertFalse(self.user_assets.exists())

    def test_a_picture_the_reader_refuses_writes_nothing(self):
        code, answer = self.asset('new', 'material', 'plaster', '--colour', self.pictures / 'Plaster.gif')
        self.assertNotEqual(code, 0)
        self.assertEqual(answer['data']['code'], 'picture-kind', answer)
        self.assertIn('nothing was written', answer['next'])
        self.assertFalse((self.ws.assets / 'materials' / 'plaster').exists())
        # (a picture's kind is its bytes', whatever its name says: kept as colour.png)
        code, answer = self.asset('new', 'material', 'plaster', '--colour', self.pictures / 'Plaster.jpg')
        self.assertEqual((code, sorted(answer['data']['record']['files'])), (0, ['colour.png']), answer)

    def test_a_models_slot_is_bound_and_a_delete_names_it(self):
        code, _ = self.asset('new', 'material', 'blue-dado', '--colour', self.pictures / 'Dado_Color.png')
        self.assertEqual(code, 0)
        model = self.home / 'Crate.glb'
        model.write_bytes(box_model())
        code, answer = self.asset('import', model)
        self.assertEqual(code, 0, answer)
        code, answer = self.asset('set', 'crate', '--material', 'Baked=blue-dado')
        self.assertEqual((code, answer['revision']), (0, 2), answer)
        self.assertEqual(answer['data']['after']['slots'][0]['material'], dict(asset='blue-dado', revision=1))
        notes = [f for f in answer['findings'] if f['code'] == 'slot-library']
        self.assertTrue(notes and 'built from its pictures' in notes[0]['message'], answer['findings'])
        code, answer = self.asset('show', 'blue-dado', '--type', 'material')
        self.assertEqual([u['id'] for u in answer['data']['usedBy']], ['crate'])
        code, answer = self.asset('delete', 'blue-dado')
        self.assertEqual(code, 0, answer)
        self.assertIn('material-in-use', [f['code'] for f in answer['findings']])
        code, answer = self.asset('set', 'crate', '--material', 'Baked=file')
        self.assertEqual((code, answer['revision']), (0, 3), answer)
        self.assertNotIn('material', answer['data']['after']['slots'][0])


class Naming(unittest.TestCase):
    """A generator's materials= and a change list name one as {asset, revision}."""

    WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0,
                                                      tall='repeat', openings=[], seed=2))

    def test_a_generators_materials(self):
        import piece_sources
        g = piece_sources.zoned(self.WALL, {'A': {'asset': 'limewash', 'revision': 1},
                                            'A.band': {'asset': 'blue-dado', 'revision': 2,
                                                       'mapping': {'mode': 'size', 'u': 64, 'v': 64}}})
        self.assertEqual(g['wall']['sides']['A'], {'surface': {'material': {'asset': 'limewash', 'revision': 1}},
                                                   'band': {'material': {'asset': 'blue-dado', 'revision': 2},
                                                            'mapping': {'mode': 'size', 'u': 64, 'v': 64}}})
        with self.assertRaises(ValueError) as caught:
            piece_sources.zoned(self.WALL, {'A': {'asset': 'limewash'}})
        self.assertIn('mapmaker asset show limewash --type material', str(caught.exception))

    def test_a_change_lists_material(self):
        import change_lists
        from patch_ops import PatchError
        base = {'format': 'mapmaker-changes', 'version': 1, 'project': '6f2b8c1e-4d7a-4e3b-9c5f-2a1d8e7b6c40',
                'copy': {'sha256': '4f55762b22365320fe97efb22ec755804f365d1e23dc339dbe9a517de5c3abc5', 'revision': 9},
                'operation': 'dado', 'snap': 'off'}
        ok = dict(base, changes=[{'op': 'material', 'target': 'added:00000000-0000-4000-8000-000000000010',
                                  'zone': 'A.band', 'material': {'asset': 'blue-dado', 'revision': 1}}])
        self.assertEqual(len(change_lists.parse(ok).changes), 1)
        bad = dict(base, changes=[dict(ok['changes'][0], material={'asset': 'blue-dado'})])
        with self.assertRaises((ValueError, PatchError)):
            change_lists.parse(bad)


if __name__ == '__main__':
    unittest.main()
