"""What a transfer cut short does next (transfer_decisions.py), on made-up records and observations: no file, no
server. Each row of the decision table, and the cases next to it that must decide otherwise."""
import unittest

import mapmaking_fixtures  # noqa: F401  (puts the map maker's folders on the path)
import transfer_decisions as td

PID = '00000000-0000-4000-8000-0000000000aa'
P1, P2 = 'a' * 64, 'b' * 64


def doc(revision, **more):
    out = dict(id=PID, name='Yard', revision=revision, savedAt='2026-12-14T10:00:00Z', created='2026-12-14T09:00:00Z',
               added=[dict(id='c1', location=[96, 192, 0])], missions=[dict(record=0)])
    out.update(more)
    return out


def bare(document):
    return {k: v for k, v in document.items() if k not in ('revision', 'savedAt', 'created')}


FIRST = bare(doc(1))
FINAL = dict(FIRST, picture=dict(sha256=P1))


def publish(phase='prepared', revision=None, picture=P1):
    return dict(kind='publish', id=PID, expected=0, phase=phase, revision=revision, first=FIRST if picture else None,
                final=FINAL if picture else FIRST, before=None, picture=picture, pictureBefore=None)


def put(phase='prepared', picture=None, before_picture=P2):
    before = doc(4, picture=dict(sha256=before_picture))
    final = dict(bare(before), added=[dict(id='c1', location=[96, 288, 0])])
    if picture: final['picture'] = dict(sha256=picture)
    return dict(kind='put', id=PID, expected=4, phase=phase, revision=None, first=None, final=final, before=before,
                picture=picture, pictureBefore=before_picture)


def seen(project, drafts=0, kept=False, current=None, store='same'):
    return dict(store=store, project=project, drafts=drafts, kept=kept, current=current)


class Publish(unittest.TestCase):
    def test_absent_before_anything_verified_is_the_same_create(self):
        d = td.decide_project(publish(), seen(None))
        self.assertEqual((d.action, d.start, d.revision, d.writes), ('create', 'first', 0, True))

    def test_absent_after_a_verified_save_is_never_made_anew(self):
        for phase in ('first-saved', 'picture-kept'):
            d = td.decide_project(publish(phase, 1), seen(None))
            self.assertEqual((d.action, d.code, d.status, d.writes), ('stop', 'gone', 'conflict', False))

    def test_the_exact_first_save_on_its_revision_is_finished_by_its_picture(self):
        d = td.decide_project(publish(), seen(doc(1)))                   # answer lost: made at revision 1
        self.assertEqual((d.action, d.start, d.revision), ('resume', 'picture', 1))
        d = td.decide_project(publish('first-saved', 1), seen(doc(1), kept=True, current=P1))
        self.assertEqual((d.action, d.start, d.revision), ('resume', 'final', 1))

    def test_the_exact_final_save_with_its_picture_is_finalized_without_a_write(self):
        d = td.decide_project(publish('picture-kept', 1), seen(dict(doc(2), picture=dict(sha256=P1)), kept=True, current=P1))
        self.assertEqual((d.action, d.revision, d.writes), ('finalize', 2, False))
        # the final document without its picture kept is no finished transfer
        d = td.decide_project(publish('picture-kept', 1), seen(dict(doc(2), picture=dict(sha256=P1)), kept=False))
        self.assertEqual((d.action, d.code), ('stop', 'moved'))

    def test_a_newer_or_other_save_a_draft_or_another_picture_stops(self):
        users = doc(2, added=[dict(id='c1', location=[109.37, 189.5, 0])], missions=[dict(record=0), dict(kind='TerrorSite')])
        cases = ((seen(users), 'moved'),                                  # the user's save since
                 (seen(doc(2)), 'moved'),                                 # the same content saved again: another revision
                 (seen(doc(1), drafts=1), 'draft'),
                 (seen(doc(1), current=P2), 'picture-choice'),           # a picture chosen in a page, not saved
                 (seen(doc(1), store='other'), 'other-editor'))
        for observed, code in cases:
            with self.subTest(code=code, observed=observed.get('store')):
                d = td.decide_project(publish('first-saved', 1), observed)
                self.assertEqual((d.action, d.code, d.writes), ('stop', code, False))

    def test_no_answer_or_an_unreadable_project_sends_nothing(self):
        for observed, code in ((dict(store='none'), 'no-editor'), (seen('unreadable'), 'unreadable')):
            d = td.decide_project(publish(), observed)
            self.assertEqual((d.action, d.code, d.status), ('stop', code, 'unavailable'))

    def test_a_publish_without_a_picture(self):
        self.assertEqual(td.decide_project(publish(picture=None), seen(None)).action, 'create')
        self.assertEqual(td.decide_project(publish(picture=None), seen(doc(1))).action, 'finalize')
        self.assertEqual(td.decide_project(publish(picture=None), seen(doc(1, name='Renamed'))).code, 'moved')


class Put(unittest.TestCase):
    def test_the_baseline_unchanged_is_sent_again_on_its_revision(self):
        t = put()
        d = td.decide_project(t, seen(t['before'], current=P2))
        self.assertEqual((d.action, d.start, d.revision), ('resume', 'final', 4))
        t = put(picture=P1)
        self.assertEqual(td.decide_project(t, seen(t['before'], current=P2)).start, 'picture')
        self.assertEqual(td.decide_project(t, seen(t['before'], kept=True, current=P1)).start, 'final')

    def test_the_update_made_is_finalized(self):
        t = put()
        d = td.decide_project(t, seen(dict(t['final'], revision=5)))
        self.assertEqual((d.action, d.revision), ('finalize', 5))

    def test_anything_else_stops(self):
        t = put()
        cases = ((seen(None), 'gone'), (seen(dict(t['before'], revision=5)), 'moved'),
                 (seen(dict(t['before'], name='Other'), current=P2), 'moved'), (seen(t['before'], current=P1), 'picture-choice'),
                 (seen(t['before'], drafts=2), 'draft'))
        for observed, code in cases:
            with self.subTest(code=code):
                self.assertEqual(td.decide_project(t, observed).code, code)


class Content(unittest.TestCase):
    def test_the_servers_keys_alone_are_set_aside(self):
        self.assertTrue(td.same_project(doc(1), doc(7, savedAt='x', created='y')))
        self.assertFalse(td.same_project(doc(1), doc(1, view=dict(camera=[1, 2, 3]))))     # an unknown key counts
        self.assertFalse(td.same_project(doc(1), None))


if __name__ == '__main__':
    unittest.main()
