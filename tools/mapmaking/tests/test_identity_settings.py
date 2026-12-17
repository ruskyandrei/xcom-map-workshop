"""Mission names in a workspace, including generator ownership, previews and retries."""
import copy
import json
from unittest import mock

import mapmaking_fixtures as fx
import prefab_fixtures as pf
import spine_fixtures as sf
import editor_client
import identity_settings
import map_ownership
import map_settings
import map_sources
import patch_ops
import workspace_server


def record(package):
    return ('Maps=(MapFamily="%s", Name="%s", DisplayName="%s (Quay) |0", MissionType=eMission_Abduction, '
            'bInRotation=True, TimeOfDay=eMissionTime_Day, ShipType=eShip_None, CouncilType=eFCMType_None)' %
            (package, package, package))


class Identity(fx.Computer):
    def setUp(self):
        super().setUp()
        self.ws = self.workspace()
        self.stand = pf.Stand(self, self.ws)
        self.folder, self.doc = pf.make_map(self.ws, self.stand)
        self.records = [record(self.doc['source']['map'])]
        self.maps = self.game / 'XEW' / 'XComGame' / 'Config' / 'DefaultMaps.ini'
        self.maps.write_bytes(self.records[0].encode('ascii'))
        patch = mock.patch.object(map_sources, 'records_of', return_value=self.records)
        patch.start()
        self.addCleanup(patch.stop)

    def command(self, *args, code=0):
        got, result, err = sf.run_main(*args, '--workspace', self.ws.root)
        self.assertEqual(got, code, (args, result, err[-750:]))
        return result

    def identity(self, *args, code=0):
        return self.command('settings', 'identity', 'plaza', *args, code=code)

    def saved(self):
        return self.stand.projects.load(self.doc['id'])

    def test_identity_help_offers_automatic_names_and_loadout_descriptions(self):
        import io
        import mapmaker
        parser = mapmaker.parser()
        with mock.patch('sys.stdout', new_callable=io.StringIO) as out, self.assertRaises(SystemExit) as shown:
            parser.parse_args(['settings', 'identity', '--help'])
        self.assertEqual(shown.exception.code, 0)
        self.assertIn('generates mission names automatically', out.getvalue())
        self.assertIn('--loadout-area', out.getvalue())
        self.assertNotIn('title', out.getvalue().lower())
        proposal = self.identity('--independent', '--preview')['data']
        self.assertEqual(proposal['mapIdentity'], dict(mode='independent'))
        self.assertEqual(proposal['identity']['rows'][0]['display'], self.doc['output']['shipAs'] + ' (Abduction) |0')

    def test_preview_uses_real_mission_rules_without_a_server_or_a_write(self):
        before = {p: p.read_bytes() for p in self.ws.root.rglob('*') if p.is_file()}
        with mock.patch.object(workspace_server, 'session', side_effect=AssertionError('server started')):
            answer = self.identity('--independent', '--title', 'Pier 7', '--preview')['data']
            self.assertEqual(answer['mapIdentity'], dict(mode='independent', title='Pier 7'))
            plan = answer['identity']
            self.assertEqual((plan['mode'], plan['family']), ('independent', self.doc['output']['shipAs']))
            self.assertIn('Pier 7', plan['rows'][0]['display'])
            self.assertFalse(plan['includeMiniMods'] or plan['borrowPicture'])
            self.assertEqual(self.command('settings', 'show', 'plaza')['data']['identity']['mode'], 'variant')
            for bad in ('Bad |9', 'Bad\nTitle', 'A' * 49, ' Extra spaces '):
                self.assertEqual(self.identity('--independent', '--title', bad, '--preview', code=2)['data']['code'],
                                 'invalid-identity')
            self.identity('--variant', '--clear-title', code=2)
        self.assertEqual({p: p.read_bytes() for p in self.ws.root.rglob('*') if p.is_file()}, before)

    def test_loadout_area_without_mode_can_preview_save_and_restore_the_default(self):
        plan = self.identity('--loadout-area', 'railway', '--preview')['data']['identity']
        self.assertEqual((plan['mode'], plan['loadoutArea']), ('variant', 8))
        self.assertTrue(plan['rows'][0]['display'].endswith('|8'))
        self.assertNotIn('loadoutArea', self.saved())
        self.identity('--loadout-area', 'railway', '--title', 'Pier', code=2)
        self.identity(code=2)
        with self.stand.serving():
            self.identity('--loadout-area', 'railway')
            self.assertEqual(self.folder.base(), dict(self.doc, loadoutArea=8))
            self.assertEqual(self.command('settings', 'show', 'plaza')['data']['loadoutArea'], 8)
            self.identity('--independent', '--title', 'Pier')
            self.assertEqual(self.saved()['loadoutArea'], 8)
            self.identity('--loadout-area', 'commercial-district')
            self.assertEqual(self.saved()['loadoutArea'], 0)
            self.assertEqual(self.folder.base()['loadoutArea'], 0)
            self.identity('--loadout-area', 'default')
            self.assertNotIn('loadoutArea', self.saved())
            self.assertEqual(self.saved()['mapIdentity']['title'], 'Pier')
            self.identity('--variant')
            self.assertEqual(self.folder.base(), self.doc)

    def test_options_omissions_noop_and_revert(self):
        with self.stand.serving():
            result = self.identity('--independent', '--title', 'Pier 7', '--include-minimods', '--borrow-picture')
            self.assertEqual(result['data']['keptInBase'], ['mapIdentity'])
            doc = self.saved()
            self.assertEqual(doc['mapIdentity'], dict(mode='independent', title='Pier 7', includeMiniMods=True, borrowPicture=True))
            self.assertEqual({c['part'] for c in patch_ops.diff(self.doc, doc)['changes']}, {'mapIdentity'})
            self.assertEqual(self.folder.base(), dict(self.doc, mapIdentity=doc['mapIdentity']))
            self.assertEqual(self.identity('--independent')['revision'], doc['revision'])
            self.assertEqual(self.saved(), doc)
            self.identity('--independent', '--no-borrow-picture')
            retained = dict(mode='independent', title='Pier 7', includeMiniMods=True)
            self.assertEqual(self.saved()['mapIdentity'], retained)
            self.assertEqual(self.folder.base()['mapIdentity'], retained)
            self.identity('--independent', '--clear-title')
            self.assertEqual(self.saved()['mapIdentity'], dict(mode='independent', includeMiniMods=True))
            self.identity('--independent', '--no-include-minimods')
            self.assertEqual(self.saved()['mapIdentity'], dict(mode='independent'))
            self.identity('--variant')
            self.assertNotIn('mapIdentity', self.saved())
            self.assertEqual(self.folder.base(), self.doc)

    def test_fetched_working_copy_leaves_base_unchanged(self):
        self.folder.write_record(editor='http://127.0.0.1:8795')
        with self.stand.serving():
            result = self.identity('--independent')
        self.assertEqual(result['data']['owner'], 'user')
        self.assertEqual(self.folder.base(), self.doc)
        self.assertEqual(self.saved()['mapIdentity'], dict(mode='independent'))

    def test_incompatible_mission_is_visible_in_preview_and_a_saveable_draft(self):
        self.records[0] = self.records[0].replace('eMission_Abduction', 'eMission_MPDeathmatch')
        plan = self.identity('--independent', '--preview', code=1)['data']['identity']
        self.assertFalse(plan['ok'])
        self.assertTrue(plan['errors'])
        with self.stand.serving():
            result = self.identity('--independent')
        self.assertIn('identity-blocked', [f['code'] for f in result['findings']])
        self.assertEqual(self.saved()['mapIdentity'], dict(mode='independent'))

    def test_a_conflicting_display_in_the_install_is_in_the_preview(self):
        proposed = self.identity('--independent', '--preview')['data']['identity']['rows'][0]['display']
        other = record('Other').replace('Other (Quay) |0', proposed.swapcase())
        self.maps.write_bytes(other.encode('ascii'))
        blocked = self.identity('--independent', '--preview', code=1)['data']['identity']
        self.assertTrue(any('already uses' in e for e in blocked['errors']), blocked)
        self.assertEqual(self.saved(), self.doc)

    def test_draft_revision_conflict_and_old_schema_cannot_write(self):
        with mock.patch.object(map_ownership, 'draft', return_value={'savedAt': 'then', 'baseRevision': 1}):
            self.assertEqual(self.identity('--independent', code=3)['data']['code'], 'draft')
        with self.stand.serving(), mock.patch.object(self.stand.client, 'save_project',
                                                     side_effect=editor_client.EditorError(409, 'changed')) as save:
            self.assertEqual(self.identity('--independent', code=3)['data']['code'], 'project-moved')
            self.assertEqual(save.call_args.kwargs['require'], dict(drafts='none'))
        self.assertEqual(self.saved(), self.doc)
        old = dict(self.doc, schemaVersion=20)
        path = self.stand.projects.path(old['id'])
        data = json.dumps(old).encode()
        path.write_bytes(data)
        self.identity('--independent', '--preview')
        self.assertEqual(self.identity('--independent', code=4)['next'], 'mapmaker upgrade plaza')
        with self.stand.serving():
            result = self.command('variant', 'plaza', 'unused-key', code=4)
            self.assertEqual(result['data']['code'], 'older-schema')
            self.assertFalse((self.ws.maps / 'unused-key').exists())
        self.assertEqual(path.read_bytes(), data)

    def test_interrupted_settings_finish_updates_base_without_resaving(self):
        with self.stand.serving():
            with mock.patch.object(map_settings, 'keep_in_base', side_effect=OSError('interrupted')):
                partial = self.identity('--independent', '--title', 'A Pier', code=1)
            self.assertEqual(partial['data']['partial']['notDone'], ['base'])
            self.assertEqual(self.folder.base(), self.doc)
            doc = self.saved()
            self.identity('--independent', '--title', 'A Pier')
            self.assertEqual(self.saved(), doc)
            self.assertEqual(self.folder.base()['mapIdentity'], doc['mapIdentity'])

    def test_offered_output_and_mission_record_changes_are_checked_on_both_ends(self):
        from command_results import Result, Stop
        sent = dict(self.doc, output=dict(shipAs='Named', patch='patch_named'), mapIdentity=dict(mode='independent'))
        planned = identity_settings.preview(self.ws, sent)
        other = mock.Mock()
        other.post.return_value = copy.deepcopy(planned)
        found = identity_settings.transfer_preview(self.ws, other, sent, Result('publish'))
        self.assertEqual(found['family'], 'Named')
        other.post.return_value['rows'][0]['family'] = 'Another'
        with self.assertRaises(Stop) as problem:
            identity_settings.transfer_preview(self.ws, other, sent, Result('publish'))
        self.assertEqual(problem.exception.code, 'identity-mismatch')
