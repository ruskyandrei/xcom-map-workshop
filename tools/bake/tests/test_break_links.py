"""End-to-end placement identities and shutdown actions. Read the actual built level when installed."""
from pathlib import Path
import sys
import tempfile
import unittest

TOOLS = Path(__file__).resolve().parents[2]
sys.path.insert(0, str(TOOLS))
import paths  # noqa: E402
paths.use('bake', 'lab', 'viewer', 'upk')
import break_actions  # noqa: E402
import break_links  # noqa: E402
import labpaths  # noqa: E402
import native_copy  # noqa: E402
import native_lights  # noqa: E402
import transplant  # noqa: E402
from package import Package  # noqa: E402


PL = native_copy.PL
BAR, NO_BAR = labpaths.install_map('URB_Bar')
RIVER, NO_RIVER = labpaths.install_map('LSmallScout_River')


def targets(q, name):
    return [(e['kind'], q.name(e['target']).split('.')[-1] if e['kind'] != 'remote' else e['target'])
            for e in break_actions.read(q, q.by_name[PL + name]) if e['enabled'] and e['target']]


def copy(name, label, at, **extra):
    return dict(actor=name, label=label, location=at, **extra)


def companion(name, label, at, **extra):
    return dict(source=name, name=label, id=label, location=at, rotation=[0, 0, 0], **extra)


class Match(unittest.TestCase):
    def test_no_guess_between_placements(self):
        a = dict(actor='one', location=[1, 0, 0])
        b = dict(actor='two', location=[1, 0, 0])
        self.assertIsNone(break_links._match('owner', [1, 0, 0], [a, b], {}))
        self.assertIsNone(break_links._match('owner', [1, 0, 0], [a], {'one': 1, 'owner': 2}))
        self.assertIs(break_links._match('owner', [1, 0, 0], [a], {'lamp': 1, 'owner': 1}), a)
        self.assertIs(break_links._match('owner', [40, 0, 0], [a, b], {'one': 1, 'owner': 1}), a)


@unittest.skipUnless(BAR and BAR.is_file(), NO_BAR)
class PackageSwitches(unittest.TestCase):
    def build(self, edit, base=BAR):
        folder = Path(self.enterContext(tempfile.TemporaryDirectory()))
        src, staged, _ = transplant.stage_edit(base, folder, edit)
        st = native_copy.edit_state(src, folder, 'Switches', staged, tiles=False)
        rec = native_copy.build(st)['nativeCopies']
        q = Package(folder / 'Switches.upk')
        self.names = {c['label']: c['copy'].split('.')[-1] for c in rec['copies']}
        for lane in ['effects', 'sounds']:
            self.names.update({x['actor']: x['copy'] for x in rec.get(lane, []) if x['how'] == 'copied'})
        self.report = rec['breakEffects']
        self.carried = rec.get('carriedEffects', [])
        return q

    def test_explicit_grouped_emitter_replaces_automatic_carry_for_just_one_copy(self):
        prop = 'XComDestructibleActor_316'
        q = self.build(dict(copies=[copy(prop, 'a', [400, 300, 16]), copy(prop, 'b', [900, 300, 16])],
                            carriedEffects={prop: ['Emitter_10']},
                            effects=dict(copies=[companion('Emitter_10', 'glow', [440, 300, 32])]),
                            effectCopyGroups=[['a', 'glow']],
                            breakEffects=[dict(parent='a', kind='effect', target='glow')]))
        self.assertEqual(targets(q, self.names['a']), [('effect', self.names['glow'])])
        self.assertEqual(len(self.carried), 1)
        self.assertEqual(self.carried[0]['effect'], 'Emitter_10')
        self.assertAlmostEqual(self.carried[0]['location'][0], 900, delta=2)

    def test_same_map_repeated_copies_move_and_missing_companion(self):
        prop = 'XComDestructibleActor_4'
        p = Package(BAR)
        at, rotation = native_copy.placed_pose(p, p.by_name[PL + prop])
        lamp = native_copy.placed_pose(p, p.by_name[PL + 'Emitter_17'])[0]
        turned, _ = native_copy.moved_pose(lamp, [0, 0, 0], (at, rotation), ([400, 300, 16], [0, 16384, 0]))
        q = self.build(dict(copies=[copy(prop, 'a', [400, 300, 16], rotation=[0, 16384, 0]),
                                    copy(prop, 'b', [30, 0, 16]), copy(prop, 'alone', [-900, 0, 16]),
                                    copy(prop, 'move:' + prop, [450, 760, 16])],
                            hides=[dict(name=prop, label='move:' + prop)],
                            effects=dict(copies=[companion('Emitter_17', 'blinkB', [90, 100, 22]),
                                                 companion('Emitter_17', 'blinkA', turned)]),
                            effectCopyGroups=[['b', 'blinkB']]))
        self.assertEqual(targets(q, self.names['a']), [('effect', self.names['blinkA'])])
        self.assertEqual(targets(q, self.names['b']), [('effect', self.names['blinkB'])])
        self.assertEqual(targets(q, self.names['alone']), [])
        self.assertEqual(targets(q, self.names['move:' + prop]), [('effect', 'Emitter_17')])
        self.assertEqual(targets(q, prop), [('effect', 'Emitter_17')])

    @unittest.skipUnless(RIVER and RIVER.is_file(), NO_RIVER)
    def test_cross_map_repeated_prefab_and_new_sound(self):
        donor = dict(package=RIVER.stem)
        prop = 'XComDestructibleActor_74'
        # Deliberately reverse the targets. Resolve against the staged source and each group's labels.
        q = self.build(dict(copies=[copy(prop, k, [n, 0, 16], donor=donor) for k, n in [('a', 200), ('b', 900)]],
                            effects=dict(copies=[companion('Emitter_1', k, [n, 0, 50], donor=donor)
                                                  for k, n in [('holoB', 870), ('holoA', 180)]]),
                            sounds=dict(copies=[companion('AmbientSoundSimple_3', 'motor', [200, 0, 55])]),
                            effectCopyGroups=[['a', 'holoA', 'motor'], ['b', 'holoB']],
                            breakEffects=[dict(parent='a', kind='effect', target='holoA'),
                                          dict(parent='a', kind='sound', target='motor')]))
        self.assertEqual(targets(q, self.names['a']), [('effect', self.names['holoA']), ('sound', self.names['motor'])])
        self.assertEqual(targets(q, self.names['b']), [('effect', self.names['holoB'])])
        self.assertIn(('sound', 'AmbientSoundSimple_3'), targets(q, 'XComDestructibleActor_14'))

    def test_copy_of_stock_headlight_uses_own_lamp_once_each(self):
        prop = 'XComDestructibleActor_14'
        p = Package(BAR)
        at, rotation = native_copy.placed_pose(p, p.by_name[PL + prop])
        _, values = native_lights.raw_values(p, p.by_name[PL + 'SpotLightToggleable_2'])
        loc, turn = values.pop('location'), values.pop('rotation')
        edit = dict(copies=[], lights=dict(adds=[]))
        for key, dx in [('left', -700), ('right', 500)]:
            edit['copies'].append(copy(prop, key, [at[0] + dx, *at[1:]], rotation=rotation))
            edit['lights']['adds'].append(dict(template=dict(kind='spot', version=1), name=key + 'Lamp',
                                              location=[loc[0] + dx, *loc[1:]], rotation=turn, light=values, guidSeed=key))
        q = self.build(edit)
        lamps = []
        for key in ['left', 'right']:
            (kind, lamp), = targets(q, self.names[key])
            self.assertEqual(kind, 'light')
            self.assertEqual(q.cls(q.by_name[PL + lamp]), 'SpotLightToggleable')
            lamps.append(lamp)
        self.assertEqual(len(set(lamps + ['SpotLightToggleable_2'])), 3)
        self.assertEqual(targets(q, prop), targets(p, prop))

    def test_inactive_copied_beam_and_sound_are_not_reconnected(self):
        off = dict(values=dict(startsOn=False))
        q = self.build(dict(copies=[copy('XComDestructibleActor_14', 'car', [100, 0, 16])],
                            effects=dict(copies=[companion('Emitter_24', 'beam', [140, 0, 30], **off)]),
                            sounds=dict(copies=[companion('AmbientSoundSimple_3', 'motor', [100, 0, 35], **off)]),
                            effectCopyGroups=[['car', 'beam', 'motor']]))
        self.assertEqual(break_actions.read(q, q.by_name[PL + self.names['car']], include_cleanup=True), [])

    @unittest.skipUnless(RIVER and RIVER.is_file(), NO_RIVER)
    def test_foreign_car_restores_its_live_headlight_beams_and_sound_without_group_actions(self):
        prop = 'XComDestructibleActor_14'
        p, donor = Package(BAR), dict(package=BAR.stem)
        at, rotation = native_copy.placed_pose(p, p.by_name[PL + prop])
        _, values = native_lights.raw_values(p, p.by_name[PL + 'SpotLightToggleable_2'])
        lamp = dict(template=dict(kind='spot', version=1), name='lamp', guidSeed='lamp',
                    location=values.pop('location'), rotation=values.pop('rotation'), light=values)
        beams = [companion('Emitter_' + i, 'beam' + i, at, donor=donor) for i in ('24', '46')]
        motor = companion('AmbientSoundSimple_3', 'motor', at, donor=donor)
        q = self.build(dict(copies=[copy(prop, 'car', at, rotation=rotation, donor=donor)],
                            effects=dict(copies=beams), sounds=dict(copies=[motor]), lights=dict(adds=[lamp]),
                            effectCopyGroups=[['car', 'beam24', 'beam46', 'motor', 'lamp']]), RIVER)
        links = targets(q, self.names['car'])
        headlight, = [name for kind, name in links if kind == 'light']
        self.assertEqual(q.cls(q.by_name[PL + headlight]), 'SpotLightToggleable')
        self.assertCountEqual([name for kind, name in links if kind != 'light'],
                              [self.names[key] for key in ('beam24', 'beam46', 'motor')])

    def test_unmoved_original_can_own_a_new_action_without_a_copy(self):
        prop = 'XComDestructibleActor_13'
        link = dict(parent=prop, kind='effect', target='Emitter_16')
        q = self.build(dict(copies=[], breakEffects=[link]))
        self.assertEqual(targets(q, prop), [('effect', 'Emitter_16')])
