"""Read the prop's final damage actions back from a fresh package. No game is launched."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'lab'))
import labpaths  # noqa: E402
import native_copy  # noqa: E402
import break_actions as actions  # noqa: E402
import native_lights  # noqa: E402
from package import Package  # noqa: E402
from package_grow import Grower  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')
RIVER, NO_RIVER = labpaths.install_map('LSmallScout_River')
PL = native_copy.PL
D = actions.DESTROYED


class BreakActions(unittest.TestCase):
    def written(self, g):
        path = Path(self.enterContext(tempfile.TemporaryDirectory())) / 'BreakActions.upk'
        g.write(path)
        return Package(path)

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_copy_keeps_other_events_and_owns_its_switches(self):
        p, g = Package(BAR), Grower(BAR)
        source = p.by_name[PL + 'XComDestructibleActor_14']
        before = actions.read(p, source)
        self.assertEqual([r['kind'] for r in before], ['light', 'effect', 'effect', 'sound'])
        clone = native_copy.clone_actor(g, p, source, [0, 0, 0], [0, 0, 0])
        actor = clone['actor']
        # A shared action (an inherited event, for example) must be private before being redirected.
        w = native_copy.Walker(p, g)
        start = native_lights.props_start(p, source)
        data = native_lights.set_property(w, g, g.export_data(actor), start, D, 'ArrayProperty', None, p.own(source, D))
        g.relocate(actor, data)
        emitter = p.by_name[PL + 'Emitter_11']
        light = p.by_name[PL + 'SpotLightToggleable_2']
        sound = p.by_name[PL + 'AmbientSoundSimple_1']
        rec = actions.apply(g, p, source, actor, {(D, 5): None, (D, 6): emitter, (D, 7): None, (D, 8): None},
                            [('light', light), ('light', light), ('effect', emitter), ('sound', sound), ('sound', sound)])
        q = self.written(g)
        actions.verify(q, rec)
        self.assertEqual(actions.read(q, source), before)
        self.assertEqual(q.structs(q.own(actor, D))[:5], p.structs(p.own(source, D))[:5])
        self.assertEqual([(a['kind'], a['target']) for a in actions.read(q, actor)],
                         [('effect', emitter), ('light', light), ('sound', sound)])
        self.assertTrue(q.own(rec['links'][-1]['action'], 'bStopOnly'))
        cleanup, = rec['soundCleanup']
        self.assertEqual(cleanup['target'], sound)
        self.assertEqual(q.own(cleanup['action'], 'TargetActor'), sound)
        self.assertEqual(q.cls(cleanup['action']), actions.DESTROY_ACTOR)
        self.assertIs(q.own(sound, 'bNoDelete'), False)
        self.assertIs(q.own(sound, 'bStatic'), False)
        self.assertEqual(q.structs(q.own(actor, 'DamagedEvents'))[2][('Turns', 0)]['value'],
                         p.structs(p.own(source, 'DamagedEvents'))[2][('Turns', 0)]['value'])
        with self.assertRaisesRegex(ValueError, 'break action'):
            actions.verify(q, dict(rec, links=[dict(rec['links'][0], target=sound)]))

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_simple_sound_cleanup_follows_the_copy_exactly_once_and_preserves_its_cue(self):
        p = Package(BAR)
        source = p.by_name[PL + 'XComDestructibleActor_14']
        sound = p.by_name[PL + 'AmbientSoundSimple_3']
        for x in (400, 800):
            g = Grower(p.path)
            actor = native_copy.clone_actor(g, p, source, [x, 0, 0], [0, 0, 0])['actor']
            target = native_copy.clone_actor(g, p, sound, [x, 0, 30], [0, 0, 0])['actor']
            rec = actions.apply(g, p, source, actor, {(D, 8): target}, [('sound', target)])
            q = self.written(g)
            actions.verify(q, rec)
            self.assertEqual(actions.read(q, source), actions.read(p, source))
            self.assertEqual(q.properties(sound)[0], p.properties(sound)[0])
            self.assertEqual(q.cls(target), 'AmbientSoundSimple')
            cue = q.own(q.own(target, 'AudioComponent'), 'SoundCue')
            self.assertEqual(q.own(target, 'SoundCueInstance'), cue)
            self.assertEqual(q.own(cue, 'FirstNode'), q.own(target, 'SoundNodeInstance'))
            self.assertNotEqual(cue, q.own(sound, 'SoundCueInstance'))
            rows = actions.read(q, actor, include_cleanup=True)
            self.assertEqual([(r['kind'], r['target']) for r in rows if 'sound' in r['kind'].lower()],
                             [('sound', target), ('removeSound', target)])
            p, source, sound = q, actor, target

    @unittest.skipUnless(RIVER and RIVER.exists(), NO_RIVER)
    def test_drop_named_event_retarget_copy_and_add_a_new_import(self):
        p, g = Package(RIVER), Grower(RIVER)
        source = p.by_name[PL + 'XComCollectible_14']
        copy = native_copy.clone_actor(g, p, source, [0, 0, 0], [0, 0, 0])
        emitter = p.by_name[PL + 'Emitter_1']
        light = p.by_name[PL + 'SpotLight_14']
        with self.assertRaisesRegex(ValueError, 'target'):
            actions.apply(g, p, source, copy['actor'], {}, [('sound', emitter)])
        sound = p.by_name[PL + 'AmbientSound_1']
        rec = actions.apply(g, p, source, copy['actor'], {(D, 4): emitter, (D, 5): None, (D, 6): None},
                            [('light', light), ('sound', sound)])
        self.assertNotIn('soundCleanup', rec)
        q = self.written(g)
        actions.verify(q, rec)
        self.assertEqual([(a['kind'], a['target']) for a in actions.read(q, copy['actor'])],
                         [('effect', emitter), ('light', light), ('sound', sound)])
        self.assertEqual(actions.read(q, source)[1]['target'], 'PowerCore0')
        self.assertEqual(actions.read(q, source), actions.read(p, source))
        self.assertEqual([q.cls(r[('Action', 0)]['value']) for r in q.structs(q.own(copy['actor'], D))[:4]],
                         [p.cls(r[('Action', 0)]['value']) for r in p.structs(p.own(source, D))[:4]])
