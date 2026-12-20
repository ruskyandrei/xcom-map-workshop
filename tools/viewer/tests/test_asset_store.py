"""The user's assets on disk (asset_store.py; the asset library plan, 3, 4.2 and 4.3): a model imported from a
self-contained .glb into a fresh library, kept whole when its source goes, a malformed file leaving nothing behind,
a conflicting save refused, a save cut short at each step of its swap settled before the next listing, the previous
revision kept whole, a deleted asset kept and restored, a newer schema's asset listed and left untouched, materials and
looks read and saved, and the content digest. Every model and picture is made by the test."""
import hashlib
import json
import os
from pathlib import Path
import shutil
import sys
import tempfile
import unittest
from unittest import mock

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
from viewer_fixtures import Glb, box_model, png_bytes, schema1_library  # noqa: E402
import asset_store  # noqa: E402
from asset_store import AssetStore  # noqa: E402
import publication  # noqa: E402
from projects import ProjectError  # noqa: E402


def files_of(root):
    root = Path(root)
    return {p.relative_to(root).as_posix(): p.read_bytes() for p in sorted(root.rglob('*')) if p.is_file()} if root.exists() else {}


class Stop(Exception):
    """A save stopped at one of its steps, as if the program ended there."""


class Library(unittest.TestCase):
    def setUp(self):
        self.temp = tempfile.TemporaryDirectory()
        self.addCleanup(self.temp.cleanup)
        self.root = Path(self.temp.name) / 'assets'
        self.store = AssetStore(self.root)

    def refused(self, status, code, call, *args, **kwargs):
        with self.assertRaises(ProjectError) as caught:
            call(*args, **kwargs)
        self.assertEqual((caught.exception.status, caught.exception.extra.get('code')), (status, code), caught.exception.message)
        return caught.exception

    def imported(self, data=None, name='Market stall', **more):
        source = Path(self.temp.name) / 'from the user' / 'market_stall.glb'
        source.parent.mkdir(exist_ok=True)
        source.write_bytes(data or box_model())
        return self.store.import_model(source, name=name, **more), source


class Importing(Library):
    def test_a_fresh_library_imports_a_glb_and_keeps_its_own_copy(self):
        answer, source = self.imported(tags=['market'], licence='CC-BY-4.0', credits='A maker')
        self.assertEqual((answer['id'], answer['revision']), ('market-stall', 1))
        record = self.store.load('model', 'market-stall')
        self.assertEqual(record['origin']['file'], 'market_stall.glb')
        self.assertEqual((record['size'], record['pivot'], record['collision'], record['light']),
                         (1, [0, 0, 0], {'mode': 'boxes', 'cell': 24}, {'density': 0.2}))
        self.assertEqual(record['slots'], [dict(name='Baked', source=0)])
        self.assertEqual((record['tags'], record['licence'], record['credits']), (['market'], 'CC-BY-4.0', 'A maker'))
        data = source.read_bytes()
        self.assertEqual(record['files'], {'model.glb': dict(role='model', bytes=len(data), sha256=hashlib.sha256(data).hexdigest())})
        # the original goes: nothing of the library refers to it
        source.unlink()
        source.parent.rmdir()
        self.assertEqual(self.store.read_file('model', 'market-stall', 'model.glb'), data)
        _, files, digest = self.store.capture('model', 'market-stall')
        self.assertEqual((files, digest), ({'model.glb': data}, answer['digest']))
        self.assertNotIn('from the user', json.dumps(record))
        self.assertEqual([r['id'] for r in self.store.list()], ['market-stall'])

    def test_a_second_import_of_one_name_gets_an_id_of_its_own(self):
        self.imported()
        second, _ = self.imported(name='Market Stall!')
        self.assertEqual(second['id'], 'market-stall-2')
        # an id given that is taken is said as taken, and nothing changes
        before = files_of(self.root / 'models')
        self.refused(409, 'taken', self.imported, asset_id='market-stall')
        self.assertEqual(files_of(self.root / 'models'), before)
        self.assertEqual(asset_store.slug('Con'), 'con-1')
        self.assertEqual(asset_store.slug('  ***  '), 'model')

    def test_a_preview_writes_nothing(self):
        source = Path(self.temp.name) / 'crate.glb'
        source.write_bytes(box_model())
        answer = self.store.import_model(source, preview=True)
        self.assertEqual((answer['id'], answer['preview'], answer['facts']['triangles']), ('crate', True, 12))
        self.assertFalse(self.root.exists())

    def test_a_malformed_file_leaves_no_partial_asset(self):
        good = box_model()
        for bad, code in ((good[:-8], 'container'), (b'not a model', 'container'),
                          (good.replace(b'"scene": 0', b'"scene": 7'), 'reference')):
            with self.subTest(code):
                error = self.refused(422, code, self.imported, bad)
                self.assertIn('the file', error.message)
                self.assertEqual([p for p in files_of(self.root) if not p.endswith('store.lock')], [])
        self.assertEqual(self.store.list(), [])

    def test_a_limit_is_said_with_both_numbers(self):
        g = Glb()
        g.picture(png_bytes(size=(4097, 2)), name='huge')
        g.scene([g.node(g.mesh([(0, 0, 0), (1, 0, 0), (0, 1, 0)]))])
        error = self.refused(422, 'limit-picture', self.imported, g.data())
        self.assertEqual((error.extra['limit'], error.extra['found']), (4096, 4097))
        self.assertEqual(files_of(self.root), {})

    def test_hostile_names_choose_no_path(self):
        self.imported()
        record = self.store.load('model', 'market-stall')
        for name in ('../escape.glb', 'model.GLB', 'sub/model.glb', 'model.exe'):
            with self.subTest(name):
                self.refused(422, None, self.store.save, 'model', 'market-stall', record, {name: b'x'}, expected=1)
        for asset_id in ('../escape', 'CON', 'con', 'a/b', ''):
            with self.subTest(asset_id):
                with self.assertRaises(ProjectError):
                    self.store.save('model', asset_id, record, {'model.glb': box_model()}, expected=0)
        self.assertEqual(sorted(p.name for p in self.root.iterdir()), ['.workshop', 'models'])
        self.assertEqual([p.name for p in (self.root / 'models').iterdir()], ['market-stall'])


class Saving(Library):
    def test_a_conflicting_save_is_refused_and_changes_nothing(self):
        self.imported()
        before = files_of(self.root / 'models')
        record = self.store.load('model', 'market-stall')
        error = self.refused(409, 'conflict', self.store.save, 'model', 'market-stall', dict(record, name='Mine'), expected=0)
        self.assertEqual(error.extra['revision'], 1)
        self.store.save('model', 'market-stall', dict(record, name='Theirs'), expected=1)
        self.refused(409, 'conflict', self.store.save, 'model', 'market-stall', dict(record, name='Mine'), expected=1)
        self.assertEqual(self.store.load('model', 'market-stall')['name'], 'Theirs')
        self.assertNotEqual(files_of(self.root / 'models'), before)

    def test_the_previous_revision_is_kept_whole(self):
        self.imported()
        first = files_of(self.root / 'models' / 'market-stall')
        record = self.store.load('model', 'market-stall')
        other = box_model(size=(3.0, 1.0, 1.0))
        self.store.save('model', 'market-stall', dict(record, size=2), {'model.glb': other}, expected=1)
        self.assertEqual(files_of(self.root / '.workshop' / 'previous' / 'model' / 'market-stall'), first)
        self.assertEqual(self.store.read_file('model', 'market-stall', 'model.glb'), other)
        self.store.save('model', 'market-stall', dict(self.store.load('model', 'market-stall'), name='Third'), expected=2)
        kept = files_of(self.root / '.workshop' / 'previous' / 'model' / 'market-stall')
        self.assertEqual(json.loads(kept['asset.json'])['revision'], 2)
        self.assertEqual(kept['model.glb'], other)

    def test_a_rename_keeps_the_file_and_the_content_digest(self):
        answer, _ = self.imported()
        record = self.store.load('model', 'market-stall')
        renamed = self.store.save('model', 'market-stall', dict(record, name='Stall', tags=['x']), expected=1)
        self.assertEqual(renamed['digest'], answer['digest'])
        resized = self.store.save('model', 'market-stall', dict(record, size=0.5), expected=2)
        self.assertNotEqual(resized['digest'], answer['digest'])
        # the same content in another library, at another revision: the same digest
        other = AssetStore(Path(self.temp.name) / 'elsewhere')
        source = Path(self.temp.name) / 'from the user' / 'market_stall.glb'
        twin = other.import_model(source, name='Somewhere else')
        self.assertEqual(twin['digest'], answer['digest'])
        _, files, digest = self.store.capture('model', 'market-stall')
        self.assertEqual(digest, resized['digest'])

    def test_a_models_slots_are_its_files(self):
        self.imported()
        record = self.store.load('model', 'market-stall')
        self.refused(422, None, self.store.save, 'model', 'market-stall', dict(record, slots=[dict(name='x', source=3)]), expected=1)
        self.refused(422, None, self.store.save, 'model', 'market-stall', dict(record, size=1000), expected=1)
        self.refused(422, None, self.store.save, 'model', 'market-stall', dict(record, unknown=1), expected=1)

    def test_a_slot_keeps_its_glow_and_a_library_material_and_resets_to_the_files_own(self):
        answer, _ = self.imported()
        record = self.store.load('model', 'market-stall')
        slot = record['slots'][0]
        glowing = self.store.save('model', 'market-stall', dict(record, slots=[dict(slot, glow=2.5)]), expected=1)
        self.assertNotEqual(glowing['digest'], answer['digest'])
        self.assertEqual(self.store.load('model', 'market-stall')['slots'][0]['glow'], 2.5)
        for bad in (dict(slot, glow=16.5), dict(slot, glow=-1), dict(slot, glow=True), dict(slot, material={'asset': 'Brick'}),
                    dict(slot, material={'asset': 'brick', 'revision': 0}), dict(slot, other=1)):
            with self.subTest(bad):
                self.refused(422, None, self.store.save, 'model', 'market-stall', dict(record, slots=[bad]), expected=2)
        # (a library material the assets do not hold, or at a later revision than theirs, is refused with the slot)
        error = self.refused(422, 'slot-material', self.store.save, 'model', 'market-stall',
                             dict(record, slots=[dict(slot, material=dict(asset='brick', revision=1))]), expected=2)
        self.assertEqual((error.extra['slot'], error.extra['material']), (1, 'brick'))
        self.store.save('material', 'brick', dict(name='Brick', tags=[], origin=dict(how='made'), licence=None,
                                                  credits=None, pictures={'colour': 'colour.png'}, repeat=[192, 192],
                                                  mapping='tile', surface='brick'),
                        {'colour.png': png_bytes()}, expected=0)
        self.refused(422, 'slot-material', self.store.save, 'model', 'market-stall',
                     dict(record, slots=[dict(slot, material=dict(asset='brick', revision=2))]), expected=2)
        self.store.save('model', 'market-stall', dict(record, slots=[dict(slot, material=dict(asset='brick', revision=1))]),
                        expected=2)
        game = dict(slot, material=dict(game='URB_Bar.ArcadeMachine.Materials.ArcadeMachine'))
        self.store.save('model', 'market-stall', dict(record, slots=[game]), expected=3)
        # (Reset: the file's own binding again, and the content digest the import's)
        reset = [asset_store.reset_slot(s) for s in self.store.load('model', 'market-stall')['slots']]
        self.assertEqual(reset, [dict(name='Baked', source=0)])
        again = self.store.save('model', 'market-stall', dict(record, slots=reset), expected=4)
        self.assertEqual(again['digest'], answer['digest'])

    def test_a_damaged_file_is_said_and_never_carried(self):
        self.imported()
        path = self.root / 'models' / 'market-stall' / 'model.glb'
        path.write_bytes(path.read_bytes()[:-4] + b'XXXX')
        self.refused(409, 'damaged', self.store.read_file, 'model', 'market-stall', 'model.glb')
        record = self.store.load('model', 'market-stall')
        self.refused(409, 'damaged', self.store.save, 'model', 'market-stall', dict(record, name='x'), expected=1)

    def test_a_tools_conditions_are_checked_in_the_lock(self):
        self.imported()
        record = self.store.load('model', 'market-stall')
        error = self.refused(409, None, self.store.save, 'model', 'market-stall', dict(record, name='x'), expected=1,
                             require=dict(revision=5))
        self.assertEqual(error.extra['failed'], ['revision'])
        answer = self.store.save('model', 'market-stall', dict(record, name='x'), expected=1, require=dict(revision=1, drafts='none'))
        self.assertEqual(answer['required'], dict(revision=1, drafts='none'))
        self.refused(400, None, self.store.save, 'model', 'market-stall', record, expected=2, require=dict(picture=None))
        self.refused(400, None, self.store.save, 'model', 'market-stall', record, expected=2, require=dict(digest='oops'))
        wrong = self.refused(409, 'conflict', self.store.save, 'model', 'market-stall', record, expected=2,
                             require=dict(digest='0' * 64))
        self.assertEqual(wrong.extra['failed'], ['digest'])
        require = dict(revision=2, drafts='none', digest=answer['digest'])
        made = self.store.save('model', 'market-stall', record, expected=2, require=require)
        self.assertEqual(made['required'], require)

    def test_another_program_holding_the_lock_makes_a_write_wait_then_say_so(self):
        self.imported()
        record = self.store.load('model', 'market-stall')
        holder = publication.FileLock(self.root / '.workshop' / 'store.lock')
        self.assertTrue(holder.acquire())
        try:
            with mock.patch.object(asset_store, 'LOCK_WAIT', 0.2):
                other = AssetStore(self.root)
                self.refused(409, 'busy', other.save, 'model', 'market-stall', dict(record, name='x'), expected=1)
        finally:
            holder.release()
        self.assertEqual(self.store.load('model', 'market-stall')['name'], 'Market stall')


class Interrupted(Library):
    """A save stopped after each step of its swap: the next listing settles it, the asset whole at the revision before
    or the new one, never between, and no staging folder left."""

    STEPS = (('journal', 1), ('old-aside', 1), ('new-in-place', 2), ('committed', 2), ('kept', 2))

    def test_each_step(self):
        for step, revision in self.STEPS:
            with self.subTest(step):
                root = Path(self.temp.name) / step
                store = AssetStore(root)
                source = Path(self.temp.name) / 'crate.glb'
                source.write_bytes(box_model())
                store.import_model(source, name='Crate')
                first = files_of(root / 'models' / 'crate')
                record = store.load('model', 'crate')
                other = box_model(size=(1.0, 1.0, 1.0))

                def stop(name, at=step):
                    if name == at:
                        raise Stop(name)
                with self.assertRaises(Stop):
                    store.save('model', 'crate', dict(record, name='Second'), {'model.glb': other}, expected=1, boundary=stop)
                # another program (a new editor) lists the library: the save is settled first
                again = AssetStore(root)
                rows = again.list()
                self.assertEqual([(r['id'], r['revision'], r['state']) for r in rows], [('crate', revision, 'ok')])
                now = files_of(root / 'models' / 'crate')
                if revision == 1:
                    self.assertEqual(now, first)
                else:
                    self.assertEqual(now['model.glb'], other)
                    self.assertEqual(files_of(root / '.workshop' / 'previous' / 'model' / 'crate'), first)
                self.assertEqual(list((root / '.workshop' / 'journal').iterdir()), [])
                self.assertEqual(list((root / '.workshop' / 'staging').iterdir()), [])
                self.assertEqual([p.name for p in (root / '.workshop' / 'previous' / 'model').iterdir()],
                                 ['crate'] if revision == 2 else [])
                self.assertEqual(again.recovered[0]['state'], 'committed' if revision == 2 else
                                 'kept' if step == 'journal' else 'restored')

    def test_a_journal_that_cant_be_read_blocks_writes_and_moves_nothing(self):
        source = Path(self.temp.name) / 'crate.glb'
        source.write_bytes(box_model())
        self.store.import_model(source, name='Crate')
        journal = self.root / '.workshop' / 'journal' / 'model-crate.json'
        journal.write_text('{"schema": "xcom-map-workshop/folder-swap", "schemaVersion": 1, "final": "../../elsewhere"}',
                           encoding='utf-8')
        before = files_of(self.root / 'models')
        self.assertEqual(self.store.recover()[0]['state'], 'blocked')
        record = self.store.load('model', 'crate')
        self.refused(409, 'swap', self.store.save, 'model', 'crate', dict(record, name='x'), expected=1)
        self.assertEqual(files_of(self.root / 'models'), before)


class Concurrent(Library):
    def test_two_saves_making_each_model_the_others_wreck_never_both_land(self):
        # (KB-181: two editors, each saving one model to break into the other, both checked before either writes)
        import threading
        import asset_breaks
        for aid in ('cart', 'barrow'):
            self.store.import_model(box_model(), name=aid.title(), asset_id=aid, file_name=aid + '.glb')
        real, checked = asset_breaks.references, threading.Barrier(2, timeout=1.5)

        def references(store, aid, record, also=None):
            notes = real(store, aid, record, also)
            try:
                checked.wait()          # (where the check is made outside the lock, both pass it here)
            except threading.BrokenBarrierError:
                pass
            return notes
        results = {}

        def save(aid, wreck):
            store = AssetStore(self.root)
            record = {k: v for k, v in store.load('model', aid).items() if k != 'files'}
            record['breaks'] = dict(hitPoints=20, wreck=dict(asset=wreck, revision=1))
            try:
                results[aid] = store.save('model', aid, record, expected=1)['revision']
            except ProjectError as error:
                results[aid] = error.extra.get('code')
        with mock.patch.object(asset_breaks, 'references', references):
            threads = [threading.Thread(target=save, args=pair) for pair in (('cart', 'barrow'), ('barrow', 'cart'))]
            for t in threads:
                t.start()
            for t in threads:
                t.join(60)
        self.assertEqual(sorted(map(str, results.values())), ['2', 'wreck-breaks'])
        for aid in ('cart', 'barrow'):
            self.assertIsNone(asset_breaks.wreck_refusal(self.store, aid, self.store.load('model', aid))[0])


class Deleting(Library):
    def test_a_deleted_asset_is_kept_and_put_back(self):
        self.imported()
        record = self.store.load('model', 'market-stall')
        self.store.save('model', 'market-stall', dict(record, name='Second'), expected=1)
        whole = files_of(self.root / 'models' / 'market-stall')
        answer = self.store.delete('model', 'market-stall')
        self.assertEqual(self.store.list(), [])
        listed = self.store.deleted()
        self.assertEqual([(d['id'], d['name'], d['revision']) for d in listed], [('market-stall', 'Second', 2)])
        self.assertTrue(answer['kept'].startswith('.workshop/deleted/model/'))
        # its id taken meanwhile: put back only once it is free
        self.imported(name='Market stall')
        self.refused(409, 'taken', self.store.restore, 'model', listed[0]['entry'])
        self.store.delete('model', 'market-stall')
        entry = [d for d in self.store.deleted() if d['revision'] == 2][0]['entry']
        self.assertEqual(self.store.restore('model', entry)['revision'], 2)
        self.assertEqual(files_of(self.root / 'models' / 'market-stall'), whole)
        self.assertTrue((self.root / '.workshop' / 'previous' / 'model' / 'market-stall' / 'asset.json').is_file())

    def test_an_asset_whose_id_is_previous_is_deleted_and_put_back_whole(self):
        # (KB-182: its folder and its previous revision once met at one name in the deleted entry)
        self.imported(asset_id='previous')
        record = self.store.load('model', 'previous')
        self.store.save('model', 'previous', dict(record, name='Second'), expected=1)
        whole, before = files_of(self.root / 'models' / 'previous'), files_of(self.store.previous('model', 'previous'))
        self.assertTrue(self.store.delete('model', 'previous')['ok'])
        self.assertEqual(self.store.list(), [])
        (listed,) = self.store.deleted()
        self.assertEqual((listed['id'], listed['name'], listed['revision']), ('previous', 'Second', 2))
        self.assertEqual(self.store.restore('model', listed['entry'])['revision'], 2)
        self.assertEqual(files_of(self.root / 'models' / 'previous'), whole)
        self.assertEqual(files_of(self.store.previous('model', 'previous')), before)
        # (a saved look of that id alike: its file and its previous revision's)
        look = dict(name='Look', tags=[], origin=dict(how='made'), licence=None, credits=None, piece='wall',
                    choices=dict(plain=True))
        self.store.save('look', 'previous', look, expected=0)
        self.store.save('look', 'previous', dict(look, name='Look 2'), expected=1)
        self.assertTrue(self.store.delete('look', 'previous')['ok'])
        (entry,) = [d['entry'] for d in self.store.deleted('look')]
        self.assertEqual(self.store.restore('look', entry)['revision'], 2)
        self.assertTrue(self.store.previous('look', 'previous').is_file())

    def test_a_delete_that_cant_finish_leaves_the_asset_as_it_was(self):
        self.imported()
        record = self.store.load('model', 'market-stall')
        self.store.save('model', 'market-stall', dict(record, name='Second'), expected=1)
        before = files_of(self.root)
        real, moves = publication.move_folder, []

        def move(source, target):
            moves.append(target)
            if len(moves) == 2:
                raise OSError('a file of it is held open elsewhere')
            return real(source, target)
        with mock.patch.object(publication, 'move_folder', move):
            self.refused(500, 'delete', self.store.delete, 'model', 'market-stall')
        self.assertEqual([r['id'] for r in self.store.list()], ['market-stall'])
        self.assertEqual(self.store.deleted(), [])
        self.assertEqual({k: v for k, v in files_of(self.root).items() if not k.endswith('store.lock')},
                         {k: v for k, v in before.items() if not k.endswith('store.lock')})

    def test_a_deleted_entry_of_the_earlier_layout_is_put_back_with_its_previous_revision(self):
        self.imported()
        record = self.store.load('model', 'market-stall')
        self.store.save('model', 'market-stall', dict(record, name='Second'), expected=1)
        before = files_of(self.store.previous('model', 'market-stall'))
        self.store.delete('model', 'market-stall')
        (entry,) = [d['entry'] for d in self.store.deleted()]
        folder = self.root / '.workshop' / 'deleted' / 'model' / entry
        (folder / asset_store.DELETED_PREVIOUS).rename(folder / 'previous')       # (as the editor wrote it before)
        self.store.restore('model', entry)
        self.assertEqual(files_of(self.store.previous('model', 'market-stall')), before)


class OtherEditors(Library):
    def test_every_schema_ever_written_is_read_as_it_is_and_never_rewritten(self):
        before = schema1_library(self.root)
        rows = self.store.list()
        self.assertEqual([(r['kind'], r['id'], r['state'], r['revision']) for r in rows],
                         [('model', 'crate', 'ok', 3), ('material', 'blue-tile', 'ok', 1), ('look', 'brick-low', 'ok', 2)])
        for kind, asset_id in (('model', 'crate'), ('material', 'blue-tile'), ('look', 'brick-low')):
            self.store.load(kind, asset_id)
            self.store.capture(kind, asset_id)
        after = {k: v for k, v in files_of(self.root).items() if not k.startswith('.workshop/')}
        self.assertEqual(after, before)

    def test_the_fields_l1c_added_to_schema_1_have_defaults_and_round_trip(self):
        # (schema 1, unreleased, gained fields in place: an older record lacks them and reads as it did, unchanged on
        # disk; a record with every one of them is kept as it is)
        before = schema1_library(self.root)
        record = self.store.load('model', 'crate')
        for field in ('detail',):
            self.assertNotIn(field, record)
        self.assertEqual(record['collision'], {'mode': 'hulls'})
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'bake'))
        import asset_model
        _, files, _ = self.store.capture('model', 'crate')
        geo = asset_model.geometry(record, files['model.glb'])
        self.assertEqual((geo['collision']['mode'], geo['detail']['level'], geo['materials'][0]['glow']), ('hulls', None, 1.0))
        self.assertEqual(files_of(self.root), before)
        full = dict(record, collision=dict(mode='boxes', cell=12), light=dict(density=0.3, charts='first'),
                    slots=[dict(record['slots'][0], glow=2.0)])
        self.store.save('model', 'crate', full, expected=3)
        again = self.store.load('model', 'crate')
        self.assertEqual((again['collision'], again['light'], again['slots']), (full['collision'], full['light'], full['slots']))
        for bad in (dict(full, light=dict(density=0.3, charts='lightmap-pack')), dict(full, collision=dict(mode='boxes', cell=30)),
                    dict(full, detail=dict(level=1))):
            with self.subTest(bad):
                self.refused(422, None if 'detail' not in bad else 'detail-level', self.store.save, 'model', 'crate', bad,
                             expected=4)

    def test_boxes_of_the_users_own_round_trip_and_the_store_refuses_any_it_cant_take(self):
        # (stage C1 grew schema 1 in place again: a record without boxes reads and digests as before; one with them is
        # kept as it is, its boxes kept whatever the mode, as its cell is)
        before = schema1_library(self.root)
        record = self.store.load('model', 'crate')
        _, files, digest = self.store.capture('model', 'crate')
        self.assertEqual(files_of(self.root), before)
        boxes = [dict(centre=[0, 0, 32], size=[40, 40, 64]), dict(centre=[30, 5.5, 16], size=[10.25, 4, 32], turn=-37.5)]
        own = dict(record, collision=dict(mode='own', boxes=boxes))
        self.store.save('model', 'crate', own, expected=3)
        again = self.store.load('model', 'crate')
        self.assertEqual(again['collision'], dict(mode='own', boxes=boxes))
        self.assertNotEqual(self.store.capture('model', 'crate')[2], digest)
        kept = dict(again, collision=dict(mode='hulls', boxes=boxes))
        self.store.save('model', 'crate', kept, expected=4)
        self.assertEqual(self.store.load('model', 'crate')['collision'], dict(mode='hulls', boxes=boxes))
        box = boxes[0]
        for bad in ([dict(box, size=[0, 40, 64])], [dict(box, centre=[0, 0])], [dict(box, turn=400)], [dict(box, colour=1)],
                    [dict(size=[1, 1, 1])], [dict(box, size=[1, 1, True])], 'boxes', [box] * (asset_store.OWN_BOXES + 1)):
            with self.subTest(bad if not isinstance(bad, list) or len(bad) < 3 else len(bad)):
                self.refused(422, None, self.store.save, 'model', 'crate', dict(again, collision=dict(mode='own', boxes=bad)),
                             expected=5)
        self.store.save('model', 'crate', dict(again, collision=dict(mode='own', boxes=[box] * asset_store.OWN_BOXES)),
                        expected=5)

    def test_an_asset_of_a_newer_schema_is_listed_as_such_and_left_untouched(self):
        schema1_library(self.root)
        path = self.root / 'models' / 'crate' / 'asset.json'
        newer = dict(json.loads(path.read_text(encoding='utf-8')), schemaVersion=2, somethingNew={'a': 1})
        path.write_text(json.dumps(newer, indent=1), encoding='utf-8', newline='\n')
        before = files_of(self.root / 'models')
        row = [r for r in self.store.list() if r['id'] == 'crate'][0]
        self.assertEqual((row['state'], row['schemaVersion'], row['name'], row['revision']), ('newer', 2, 'Crate', 3))
        self.refused(409, 'newer', self.store.load, 'model', 'crate')
        self.refused(409, 'newer', self.store.save, 'model', 'crate', dict(newer, schemaVersion=1), expected=3)
        self.refused(409, 'newer', self.store.delete, 'model', 'crate')
        self.assertEqual(files_of(self.root / 'models'), before)

    def test_what_cant_be_read_is_listed_with_why(self):
        (self.root / 'models' / 'Upper Case').mkdir(parents=True)
        (self.root / 'models' / 'broken').mkdir()
        (self.root / 'models' / 'broken' / 'asset.json').write_text('{', encoding='utf-8')
        (self.root / 'models' / 'stray.txt').write_text('not an asset', encoding='utf-8')
        rows = {r['id']: r for r in self.store.list()}
        self.assertEqual(sorted(rows), ['Upper Case', 'broken'])
        self.assertTrue(all(r['state'] == 'unreadable' and r['error'] for r in rows.values()))
        record = self.store.import_model(box_model(), preview=True)['record']
        self.refused(422, 'unreadable', self.store.save, 'model', 'broken', record, {'model.glb': box_model()}, expected=0)


class MaterialsAndLooks(Library):
    def test_a_material_round_trip(self):
        record = dict(name='Rust', tags=['metal'], origin=dict(how='made'), licence=None, credits=None,
                      pictures={'colour': 'colour.png', 'normal': 'normal.png'}, normal=dict(green='directx', by='given'),
                      repeat=[192, 192], mapping='tile', surface='metal', values={'shine': 0.5})
        pictures = {'colour.png': png_bytes((150, 60, 20)), 'normal.png': png_bytes((128, 128, 255))}
        answer = self.store.save('material', 'rust', record, pictures, expected=0)
        self.assertEqual(answer['revision'], 1)
        self.assertEqual([r['id'] for r in self.store.list('material')], ['rust'])
        self.assertEqual(self.store.read_file('material', 'rust', 'normal.png'), pictures['normal.png'])
        loaded = self.store.load('material', 'rust')
        again = self.store.save('material', 'rust', dict(loaded, values={'shine': 0.6}), expected=1)
        self.assertNotEqual(again['digest'], answer['digest'])
        self.assertEqual(self.store.read_file('material', 'rust', 'colour.png'), pictures['colour.png'])
        # a picture is what its name says, and every picture has its role
        self.refused(422, 'picture-kind', self.store.save, 'material', 'rust', loaded, {'colour.png': b'GIF89a' + bytes(20)},
                     expected=2)
        self.refused(422, None, self.store.save, 'material', 'rust',
                     dict(loaded, pictures={'colour': 'colour.png', 'gloss': 'gloss.png'}), expected=2)
        # a role taken out takes its picture with it; the revision before keeps it
        fewer = {k: v for k, v in loaded.items() if k != 'normal'}
        fewer = self.store.save('material', 'rust', dict(fewer, pictures={'colour': 'colour.png'}), expected=2)
        self.assertEqual(list(fewer['files']), ['colour.png'])
        self.assertFalse((self.root / 'materials' / 'rust' / 'normal.png').exists())
        self.assertTrue((self.root / '.workshop' / 'previous' / 'material' / 'rust' / 'normal.png').is_file())

    def test_a_saved_look_round_trip(self):
        choices = {'look': {'mesh': 'URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED', 'measure': 1},
                   'sides': {'A': {'surface': {'material': {'asset': 'rust', 'revision': 1}}}}, 'fragments': 'small'}
        record = dict(name='Brick', tags=[], origin=dict(how='made'), licence=None, credits=None, piece='wall',
                      choices=choices)
        answer = self.store.save('look', 'brick', record, expected=0)
        renamed = self.store.save('look', 'brick', dict(self.store.load('look', 'brick'), name='Brick 2', setting='Urban'),
                                  expected=1)
        self.assertEqual(self.store.list('look')[0]['name'], 'Brick 2')
        self.assertEqual(renamed['digest'], answer['digest'])          # (a rename and a setting are bookkeeping)
        previous = json.loads((self.root / '.workshop' / 'previous' / 'look' / 'brick.json').read_text(encoding='utf-8'))
        self.assertEqual((previous['revision'], previous['name']), (1, 'Brick'))
        # (a field of a wall's numbers this editor does not know, a later stage's, is kept as data)
        self.assertEqual(self.store.load('look', 'brick')['choices']['fragments'], 'small')
        bad = dict(record, choices=dict(choices, sides={'A': {'surface': {'material': {'asset': 'Rust', 'revision': 1}}}}))
        self.refused(422, None, self.store.save, 'look', 'brick', bad, expected=2)
        self.refused(422, None, self.store.save, 'look', 'brick', dict(record, piece='door'), expected=2)
        # (what each wall keeps of its own is never in a look)
        for left in ({'x1': 288}, {'openings': []}, {'seed': 7}, {'mappingOrigin': {'faces': [0, 0]}}):
            self.refused(422, None, self.store.save, 'look', 'brick', dict(record, choices=dict(choices, **left)), expected=2)
        self.refused(422, None, self.store.save, 'look', 'brick', dict(record, choices=dict(choices, look={'mesh': 'x'})),
                     expected=2)


if __name__ == '__main__':
    unittest.main()
