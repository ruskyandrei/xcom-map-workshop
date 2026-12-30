"""Exercise the installed command and generator through a saved workspace and a stand-in package."""
import copy
from unittest import mock

import mapmaking_fixtures as fx
import spine_fixtures as sf
import game_scene
import map_doc
import paths
import projects
import settings

paths.use('bake', 'upk')
import base_cues  # noqa: E402


def row():
    return dict(actor='TriggerVolume_3', actorClass='TriggerVolume', export=38, sha256=sf.SHA, location=[5, 6, 7],
                rotation=[0, 0, 0], bounds=[0, 1, 2, 10, 11, 12], blocked=[], brush=dict(export=7, sha256='b' * 64),
                references=[dict(node='TheWorld.PersistentLevel.Sequence.SeqEvent_Touch_1', export=120, field='Originator')])


class CueCommands(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.folder, self.base = sf.make_map(self.ws, cleared={})
        self.package = settings.game_cooked(self.game) / (sf.MAP + '.upk')
        self.package.write_bytes(sf.MAP.encode('ascii'))
        self.doc = map_doc.Doc(self.base, game_scene.Scene(sf.scene_data()), sf.kept_sources())

    def command(self):
        with mock.patch('package.Package'), mock.patch.object(base_cues, 'inventory', return_value=({row()['actor']: row()}, [])):
            return sf.run_main('cues', 'yard', '--workspace', self.ws.root)

    def test_public_preview_roundtrip_and_unrounded_pose(self):
        code, result, _ = self.command()
        self.assertEqual(code, 0, result)
        cue, = result['data']['cues']
        self.assertEqual(cue, row())
        self.doc.move_cue(cue, 100, 100, -16)
        self.doc.move_cue(cue, 75.125, 26, -93.75)
        saved = self.doc.document()
        self.assertEqual(len(saved['overrides']), 1)
        projects.ProjectStore(self.ws.projects).save(saved['id'], saved, 0)
        code, result, _ = self.command()
        self.assertEqual(code, 0, result)
        target, = result['data']['destinations']
        self.assertEqual(target['location'], [75.125, 26, -93.75])
        self.assertEqual(target['bounds'], [70.125, 21, -98.75, 80.125, 31, -88.75])
        self.assertEqual(target['references'], cue['references'])
        self.assertEqual(result['data']['cues'], [row()])
        code, response, _ = sf.run_main('api', 'move_cue')
        self.assertEqual(code, 0, response)
        self.assertIn('d.move_cue', str(response))

    def test_wrong_installed_package_never_gives_originals(self):
        self.package.write_bytes(b'changed')
        code, result, _ = self.command()
        self.assertEqual(code, 3, result)
        self.assertNotIn('cues', result['data'])

    def test_refuses_wrong_actor_or_other_overrides(self):
        for bad in (dict(sha256='1' * 64), dict(actorClass='XComAlienPod'), dict(export=True), dict(actor='Other.Level')):
            with self.assertRaises(ValueError):
                self.doc.move_cue(dict(row(), **bad), 5, 6, 7)
        with self.assertRaises(ValueError):
            self.doc.move_cue(row(), 5, float('inf'), 7)
        record = self.doc.move_cue(row(), 5, 6, 7)
        record['deleted'] = True
        with self.assertRaises(ValueError):
            self.doc.move_cue(row(), 5, 6, 9)
        self.assertTrue(self.doc.document()['overrides'][0]['deleted'])

    def test_readback_rejects_lost_cue_links_and_changes_in_place(self):
        original = row()
        live = copy.deepcopy(original)
        for key, value in (('rotation', [0, 1, 0]), ('references', []), ('export', 77), ('brush', None),
                           ('location', [5, 4, 7]), ('bounds', [0, 1, 2, 10, 12, 13])):
            with self.subTest(key=key), mock.patch.object(base_cues, 'inventory',
                    return_value=({'a': dict(live, **{key: value})}, [])), self.assertRaises(ValueError):
                base_cues.check(None, {'a': original}, sf.SHA)
