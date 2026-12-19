"""Piece flags' policy (tools/viewer/piece_flags.py): each class's roles from its settings, the write planner with a
prop's pathing gate and its companion writes, normalizing a request, and the parity cases the page's twin
(web/piece_flags.js, piece_flags_test.mjs) is held to.

  python -B tools/viewer/tests/test_piece_flags.py --write-cases    write piece_flag_cases.json again
"""
import json
from pathlib import Path
import random
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import piece_flags as pf  # noqa: E402

CASES = HERE / 'piece_flag_cases.json'
CLASSES = ('XComLevelActor', 'XComDestructibleActor', 'XComCollectible', 'XComInteractiveLevelActor',
           'XComFracLevelActor', 'XComLadder', 'StaticMeshActor', 'KAsset', 'XComLevelVolume')
REQUESTS = ([{r: v} for r in pf.ROLES for v in (True, False)]
            + [dict(walking=False, cover=False, sight=False, floor=False), dict(walking=True, cover=True, sight=True),
               dict(cover=True, mouse=False), dict(walking=True, sight=False), dict(floor=True, walking=False),
               dict(cover=False, sight=True), {'ethereal': True}, dict(walking=1)])


def default_raw(cls):
    family = pf.family_of(cls)
    return {k: pf.CLASS_DEFAULTS.get(cls, {}).get(k, False) for k in pf.FAMILY_PROPS.get(family, ())}


CODES = {'on': 'o', 'off': 'x', 'partial': 'p', 'closed': 'c', 'unknown': 'u', 'n/a': '-'}


def code(states):
    """Five states as five letters (o on, x off, p partial, c closed, u unknown, - n/a), in ROLES order."""
    return ''.join(CODES[states[r]] for r in pf.ROLES)


def made_cases():
    """Pieces made from numbers on donors of each class (piece_flags.made): [cls, record, kind, [class, record]], a made
    shape's with its numbers after."""
    rng = random.Random(19112026)
    out = []
    for cls in CLASSES:
        family = pf.family_of(cls)
        props = pf.FAMILY_PROPS.get(family, ())
        for _ in range(3):
            raw = {k: [rng.choice((True, False)), rng.choice(('actor', 'archetype', 'class', 'assumed'))] for k in props}
            record = dict(family=family, raw=raw, roles={}, collides=rng.choice((True, False)), bodySetup=rng.choice((True, False, None)))
            for kind in ('fracWall', 'fracSlab', 'ground'):
                out.append([cls, record, kind, list(pf.made(cls, record, kind))])
            # (a made shape of each role, a structure and a ground shape with no collision, and see-through skins: its
            # role's flags written first, a see-through skin's over them)
            for shell in (dict(role='structure'), dict(role='ground'), dict(collision=dict(mode='none')),
                          dict(role='ground', collision=dict(mode='none')), dict(role='ground', collision=dict(mode='land')),
                          dict(skins=[dict(), dict(seeThrough='glass')]), dict(skins=[dict(seeThrough='field')]),
                          dict(role='ground', skins=[dict(seeThrough='glass'), dict(seeThrough='field')])):
                out.append([cls, record, 'shell', list(pf.made(cls, record, 'shell', shell)), shell])
            # (a placed model: a structure's flags, scenery's with no collision, its asset's flags over them; the
            # asset library plan, 6.6)
            for model in (dict(collision=dict(mode='hulls')), dict(collision=dict(mode='none')),
                          dict(collision=dict(mode='hulls'), flags=dict(floor=True, cover=False)),
                          dict(collision=dict(mode='boxes'), flags=dict(walking=False, sight=False, mouse=False)),
                          # (one that breaks into a wreck is a floor, F-776; leaving nothing, or colliding with
                          # nothing, it is not; its asset's flags over it)
                          dict(collision=dict(mode='hulls'), breaks=dict(hitPoints=5, wreck=dict(asset='w', revision=1))),
                          dict(collision=dict(mode='hulls'), breaks=dict(hitPoints=5)),
                          dict(collision=dict(mode='none'), breaks=dict(hitPoints=5, wreck=dict(asset='w', revision=1))),
                          dict(collision=dict(mode='boxes'), breaks=dict(hitPoints=5, wreck=dict(asset='w', revision=1)),
                               flags=dict(floor=False))):
                out.append([cls, record, 'model', list(pf.made(cls, record, 'model', model)), model])
    return out


def scenery_cases():
    """The Build's floor for low scenery (low_scenery, scenery_floor, F-100) on each class, with the roles and the
    normalized request planned on what it leaves: [cls, raw, collides, box, request, [low, raw, collides, state, roles,
    normalized]] (raw, collides, state and the rest only where low)."""
    rng = random.Random(30112026)
    out = []
    boxes = [None, [0, 48, 0, 60, 19, 50.6], [0, 96, 0, 96, 0, 32.0], [0, 96, 0, 96, 0, 32.5], [0, 960, 0, 960, 16, 16]]
    requests = [{}, dict(floor=False), dict(floor=True), dict(walking=False, cover=False, sight=False, mouse=False),
                dict(walking=False, cover=False, sight=False, floor=False), dict(cover=False)]
    for cls in CLASSES:
        props = pf.FAMILY_PROPS.get(pf.family_of(cls), ())
        for raw in [default_raw(cls), dict(default_raw(cls), bPathColliding=False),
                    {k: rng.choice((True, False)) for k in props}]:
            for collides in (False, True, None):
                for box in boxes:
                    for request in requests:
                        low = pf.low_scenery(cls, collides, box)
                        want = [low]
                        if low:
                            base, now, state = pf.scenery_floor(raw, request)
                            facts = dict(collides=now, bodySetup=True, sceneryFloor=state)
                            p = pf.plan(cls, base, request)
                            want += [base, now, state, pf.roles(cls, dict(base, **dict(p['writes'])), facts),
                                     pf.normalize(cls, base, request, (), now) if not p['conflicts'] else None]
                        out.append([cls, raw, collides, box, request, want])
    return out


def make_cases():
    """Deterministic cases: each class's defaults and a handful of mixed settings (a few unknown), every request,
    grouped by settings: [cls, raw, assumed, collides, facts, roles, [[request, plan, normalized or None]]]; the made
    pieces' (made_cases); and the Build's floor for low scenery (scenery_cases)."""
    rng = random.Random(16112026)
    groups = []
    for cls in CLASSES:
        family = pf.family_of(cls)
        props = pf.FAMILY_PROPS.get(family, ())
        raws = [default_raw(cls)]
        if family in pf.GATED:
            raws.append(dict(default_raw(cls), bIgnoreForPathing=True))
            raws.append(dict(default_raw(cls), bIgnoreForPathing=True, bPathColliding=True))
            raws.append(dict(default_raw(cls), bIgnoreForPathing=True, bAlwaysConsiderForCover=False, bIgnoreForCover=True))
        for _ in range(3 if props else 1):
            raws.append({k: rng.choice((True, False, True, False, None) if rng.random() < 0.2 else (True, False)) for k in props})
        for raw in raws:
            assumed = [k for k in props if rng.random() < 0.08]
            facts = dict(collides=rng.choice((True, True, False)), bodySetup=rng.choice((True, False, None)), assumed=assumed,
                         low=rng.choice((False, False, True, None)))
            plans = []
            for request in REQUESTS:
                p = pf.plan(cls, raw, request, assumed)
                plain = all(isinstance(v, bool) for v in request.values()) and all(k in pf.ROLES for k in request)
                plans.append([request, [code(p['before']), code(p['after']), [list(w) for w in p['writes']],
                                        p['companions'], p['effects'], sorted(p['unsupported']), sorted(p['conflicts']),
                                        sorted(p['unmet']), p['tiles']],
                              pf.normalize(cls, raw, request, assumed, facts['collides']) if plain else None])
            groups.append([cls, raw, assumed, facts['collides'], facts, pf.roles(cls, raw, facts), plans])
    return dict(contract=pf.contract(), groups=groups, made=made_cases(), scenery=scenery_cases())


class Roles(unittest.TestCase):
    def test_class_defaults(self):
        on = dict(walking='on', cover='on', sight='on', floor='on', mouse='on')
        self.assertEqual(pf.states('XComLevelActor', default_raw('XComLevelActor')), on)
        self.assertEqual(pf.states('XComDestructibleActor', default_raw('XComDestructibleActor')), dict(on, floor='off'))
        self.assertEqual(pf.states('XComFracLevelActor', default_raw('XComFracLevelActor')), dict(on, floor='off'))
        ladder = pf.states('XComLadder', default_raw('XComLadder'))
        self.assertEqual((ladder['cover'], ladder['floor'], ladder['walking']), ('n/a', 'off', 'on'))
        door = pf.states('XComInteractiveLevelActor', default_raw('XComInteractiveLevelActor'))
        self.assertEqual(door['mouse'], 'n/a')
        plain = pf.states('StaticMeshActor', default_raw('StaticMeshActor'))
        self.assertEqual(plain, dict(walking='n/a', cover='n/a', sight='n/a', floor='off', mouse='n/a'))
        self.assertEqual(set(pf.states('XComLevelVolume', {}).values()), {'n/a'})

    def test_gate_makes_walking_partial_and_sight_follow_the_floor(self):
        raw = dict(default_raw('XComDestructibleActor'), bIgnoreForPathing=True)
        s = pf.states('XComDestructibleActor', raw)
        self.assertEqual((s['walking'], s['cover'], s['sight']), ('partial', 'off', 'off'))
        s = pf.states('XComDestructibleActor', dict(raw, bPathColliding=True))
        self.assertEqual((s['sight'], s['floor']), ('partial', 'on'))

    def test_floor_needs_step_up(self):
        raw = dict(default_raw('XComLevelActor'), bCanStepUpOn=False)
        r = pf.roles('XComLevelActor', raw)
        self.assertEqual((r['floor']['state'], r['floor']['value']), ('closed', False))
        self.assertIn('stops-floor', r['floor']['limits'])

    def test_floor_off_on_a_piece_that_closes_its_tile_is_kept_and_written(self):
        # (F-363: the pier maps' barge hook; Floor off was dropped as the state it showed already)
        raw = dict(default_raw('XComLevelActor'), bCanStepUpOn=False, bIgnoreForCover=True)
        request = dict(walking=False, cover=False, sight=False, floor=False, mouse=True)
        kept = pf.normalize('XComLevelActor', raw, request)
        self.assertEqual(kept, dict(walking=False, sight=False, floor=False))
        p = pf.plan('XComLevelActor', raw, kept)
        self.assertIn(('bPathColliding', False), p['writes'])
        self.assertEqual((p['before']['floor'], p['after']['floor'], p['tiles']), ('closed', 'off', True))
        on = pf.plan('XComLevelActor', raw, dict(floor=True))
        self.assertEqual((on['writes'], on['after']['floor']), ([('bCanStepUpOn', True)], 'on'))
        # a fracturing piece's class has both off: plain off, nothing to keep
        self.assertEqual(pf.states('XComFracLevelActor', default_raw('XComFracLevelActor'))['floor'], 'off')

    def test_interactive_prop_never_gives_cover(self):
        r = pf.roles('XComDestructibleActor', dict(default_raw('XComDestructibleActor'), bInteractive=True))
        self.assertEqual(r['cover']['state'], 'n/a')

    def test_unknown_input(self):
        raw = dict(default_raw('XComLevelActor'), bIgnoreForCover=None)
        self.assertEqual(pf.states('XComLevelActor', raw)['cover'], 'unknown')

    def test_limits(self):
        r = pf.roles('XComLevelActor', default_raw('XComLevelActor'), dict(collides=False, assumed=['bIgnoreForCover']))
        self.assertEqual(r['mouse']['limits'], ['no-collision'])
        self.assertEqual(r['cover']['limits'], ['no-collision', 'assumed'])
        r = pf.roles('XComLevelActor', default_raw('XComLevelActor'), dict(collides=True, bodySetup=False))
        self.assertEqual(r['walking']['limits'], ['no-body-setup'])
        self.assertNotIn('limits', r['floor'])
        self.assertNotIn('limits', r['mouse'])
        # a low piece's walking (EXP-62's hedge), only while walking is on and the piece collides
        r = pf.roles('XComDestructibleActor', default_raw('XComDestructibleActor'), dict(collides=True, low=True))
        self.assertEqual(r['walking']['limits'], ['low'])
        self.assertEqual(r['cover']['limits'], ['height-test'])
        r = pf.roles('XComDestructibleActor', dict(default_raw('XComDestructibleActor'), bAlwaysConsiderForCover=False),
                     dict(collides=True, low=True))
        self.assertNotIn('limits', r['walking'])
        # a piece that collides with nothing still fills its tiles by walking (KB-43): its walking keeps the occupancy's
        # limits, the other roles take no effect
        r = pf.roles('XComDestructibleActor', default_raw('XComDestructibleActor'), dict(collides=False, low=True))
        self.assertEqual(r['walking']['limits'], ['no-collision-walking', 'low'])
        self.assertEqual(r['sight']['limits'], ['no-collision'])
        r = pf.roles('XComLevelActor', default_raw('XComLevelActor'), dict(collides=False, bodySetup=False))
        self.assertEqual(r['walking']['limits'], ['no-body-setup'])
        # a ladder's walking is no occupancy of its own: no effect without collision
        r = pf.roles('XComLadder', default_raw('XComLadder'), dict(collides=False))
        self.assertEqual(r['walking']['limits'], ['ladder-occupancy', 'no-collision'])


class Plan(unittest.TestCase):
    def test_each_role_alone(self):
        raw = default_raw('XComLevelActor')
        for role, prop, value in (('walking', 'bAlwaysConsiderForCover', False), ('cover', 'bIgnoreForCover', True),
                                  ('sight', 'bBlockUnitVisibility', False), ('floor', 'bPathColliding', False),
                                  ('mouse', 'bIgnoreFor3DCursorCollision', True)):
            p = pf.plan('XComLevelActor', raw, {role: False})
            self.assertEqual(p['writes'], [(prop, value)], role)
            self.assertEqual([r for r in pf.ROLES if p['after'][r] != p['before'][r]], [role])
            self.assertEqual(p['tiles'], role != 'mouse')

    def test_no_op_writes_nothing(self):
        p = pf.plan('XComLevelActor', default_raw('XComLevelActor'), dict(walking=True, mouse=True))
        self.assertEqual((p['writes'], p['tiles']), ([], False))

    def test_assumed_value_is_written(self):
        p = pf.plan('XComLevelActor', default_raw('XComLevelActor'), dict(cover=True), assumed=['bIgnoreForCover'])
        self.assertEqual(p['writes'], [('bIgnoreForCover', False)])
        self.assertFalse(p['tiles'])

    def test_floor_on_sets_step_up(self):
        raw = dict(default_raw('XComFracLevelActor'))
        p = pf.plan('XComFracLevelActor', raw, dict(floor=True))
        self.assertEqual(p['writes'], [('bPathColliding', True), ('bCanStepUpOn', True)])
        p = pf.plan('XComFracLevelActor', dict(raw, bPathColliding=True, bCanStepUpOn=True), dict(floor=False))
        self.assertEqual(p['writes'], [('bPathColliding', False)])

    def test_opening_the_gate_keeps_cover_and_sight_off(self):
        # walking off, cover and sight off only because of the gate: asking walking on opens it, and cover and sight
        # are written off so they stay as they were
        raw = dict(default_raw('XComDestructibleActor'), bIgnoreForPathing=True, bAlwaysConsiderForCover=False)
        p = pf.plan('XComDestructibleActor', raw, dict(walking=True))
        self.assertEqual(p['conflicts'], {})
        self.assertEqual(dict(p['writes']), dict(bAlwaysConsiderForCover=True, bIgnoreForCover=True,
                                                 bBlockUnitVisibility=False, bIgnoreForPathing=False))
        self.assertEqual(sorted(p['companions']), ['cover', 'sight'])
        self.assertEqual(p['after'], dict(p['before'], walking='on'))

    def test_inherited_gate_is_cleared_too(self):
        raw = dict(default_raw('XComDestructibleActor'), bIgnoreForPathing=True, bAlwaysConsiderForCover=False)
        p = pf.plan('XComDestructibleActor', raw, dict(cover=True))
        self.assertIn(('bIgnoreForPathing', False), p['writes'])
        self.assertEqual(p['after']['cover'], 'on')
        self.assertEqual(p['after']['sight'], 'off')

    def test_half_on_walking_needs_an_answer(self):
        raw = dict(default_raw('XComDestructibleActor'), bIgnoreForPathing=True)
        p = pf.plan('XComDestructibleActor', raw, dict(cover=True))
        self.assertEqual(sorted(p['conflicts']), ['walking'])
        self.assertEqual(p['writes'], [])
        p = pf.plan('XComDestructibleActor', raw, dict(cover=True, walking=True))
        self.assertEqual(p['conflicts'], {})
        self.assertEqual((p['after']['walking'], p['after']['cover'], p['after']['sight']), ('on', 'on', 'off'))
        # walking off alone needs no gate
        p = pf.plan('XComDestructibleActor', raw, dict(walking=False))
        self.assertEqual(p['writes'], [('bAlwaysConsiderForCover', False)])

    def test_gated_floor_sight_follows(self):
        raw = dict(default_raw('XComDestructibleActor'), bIgnoreForPathing=True, bPathColliding=True)
        p = pf.plan('XComDestructibleActor', raw, dict(floor=False))
        self.assertEqual((p['after']['sight'], p['effects'], p['conflicts']), ('off', ['sight'], {}))

    def test_unsupported(self):
        p = pf.plan('StaticMeshActor', default_raw('StaticMeshActor'), dict(cover=False, floor=True))
        self.assertEqual(sorted(p['unsupported']), ['cover'])
        self.assertEqual(p['writes'], [('bPathColliding', True)])
        p = pf.plan('XComInteractiveLevelActor', default_raw('XComInteractiveLevelActor'), dict(mouse=False))
        self.assertEqual(sorted(p['unsupported']), ['mouse'])
        self.assertEqual(sorted(pf.plan('XComLevelActor', {}, {'walking': 1})['unsupported']), ['walking'])

    def test_normalize(self):
        raw = default_raw('XComLevelActor')
        self.assertEqual(pf.normalize('XComLevelActor', raw, dict(walking=True, cover=False)), dict(cover=False))
        self.assertEqual(pf.normalize('XComLevelActor', raw, dict(walking=True), ['bAlwaysConsiderForCover']),
                         dict(walking=True))
        off = dict(raw, bPathColliding=False)
        self.assertEqual(pf.normalize('XComLevelActor', off, dict(floor=False), collides=False), dict(floor=False))
        self.assertEqual(pf.normalize('XComLevelActor', off, dict(floor=False), collides=True), {})


def cooked():
    """The configured install's CookedPCConsole, or the folder XCOM_COOKED names; None without either."""
    sys.path.insert(0, str(HERE.parents[1] / 'lab'))
    import labpaths
    try:
        return labpaths.lwr_cooked()
    except (OSError, ValueError):
        return None


COOKED = cooked()
BAR = COOKED / 'URB_Bar.upk' if COOKED else None


@unittest.skipUnless(BAR and BAR.is_file(), 'URB_Bar.upk not found at %s' % BAR if BAR else
                     'the game install is not configured (python tools/viewer/viewer.py settings, or XCOM_COOKED)')
class Install(unittest.TestCase):
    """Read from the configured install: the class defaults in its script packages are CLASS_DEFAULTS, and URB_Bar's
    TVs are set as the survey found them (research/native/piece-flags.md, section 5)."""

    def test_script_packages_hold_the_table(self):
        packages = pf.ScriptDefaults.of(COOKED)
        self.assertIsNotNone(packages)
        for cls, table in pf.CLASS_DEFAULTS.items():
            package = 'Engine' if cls in ('StaticMeshActor', 'KAsset') else 'XComGame'
            chain = pf._script_chain(packages, '%s.Default__%s' % (package, cls))
            self.assertTrue(chain, cls)
            got = {}
            for sp, si in chain:
                for prop in table:
                    if prop not in got:
                        found, value = pf._own(sp, si, prop)
                        if found:
                            got[prop] = value
            self.assertEqual({k: got.get(k, False) for k in table}, table, cls)

    def test_the_bars_tvs(self):
        from package import Package
        p = Package(BAR)
        found = {}
        for i, path in enumerate(p.paths, 1):
            if not (path.startswith('TheWorld.PersistentLevel.') and path.count('.') == 2):
                continue
            meshes = [p.name(p.effective(c, 'StaticMesh', 0)).split('.')[-1] for c in p.children.get(i, [])
                      if p.cls(c) == 'StaticMeshComponent' and (p.effective(c, 'StaticMesh', 0) or 0) > 0]
            if meshes and meshes[0] in ('TV_BarRow', 'StoreTV_B_Off', 'StoreTV_B'):
                r = pf.resolve(p, i)
                s = pf.states(r['cls'], r['raw'])
                found.setdefault(meshes[0], set()).add((s['walking'], s['cover'], s['sight'], s['mouse']))
        self.assertEqual(found, {'TV_BarRow': {('off', 'off', 'off', 'off')}, 'StoreTV_B_Off': {('off', 'off', 'on', 'on')},
                                 'StoreTV_B': {('on', 'off', 'on', 'on')}})


    def test_the_export_carries_them(self):
        import tempfile
        from package import Package
        from export import Exporter, EXPORT_VERSION
        self.assertGreaterEqual(EXPORT_VERSION, 27)
        p = Package(BAR)
        with tempfile.TemporaryDirectory() as folder:
            e = Exporter(p, Path(folder))
            volume = next(i for i, path in enumerate(p.paths, 1) if p.cls(i) == 'XComLevelVolume')
            self.assertIsNone(e.piece_flags(volume))
            props = [i for i, path in enumerate(p.paths, 1) if path.startswith('TheWorld.PersistentLevel.XComDestructibleActor_')
                     and path.count('.') == 2]
            record = e.piece_flags(props[0])
            self.assertEqual(record['family'], 'prop')
            self.assertEqual(set(record['raw']), set(pf.FAMILY_PROPS['prop']))
            self.assertTrue(all(source in ('actor', 'archetype', 'class', 'assumed') for _, source in record['raw'].values()))
            self.assertEqual(set(record['roles']), set(pf.ROLES))
            mesh = next(i for i, _ in enumerate(p.paths, 1) if p.cls(i) == 'StaticMesh')
            self.assertEqual(set(e.mesh_collision(mesh)), {'bodySetup', 'simpleLine', 'simpleBox'})
            # a piece of another map's (the library's export: an added piece, a made wall's or ground's donor) carries
            # them too; a streamed or inherited package's doesn't (19 November 2026: the library's had none)
            self.assertEqual(Exporter(p, Path(folder), namespace='lib-URB_Bar').piece_flags(props[0]), record)
            for namespace in ('stream-URB_Bar', 'inherited-URB_Bar'):
                self.assertIsNone(Exporter(p, Path(folder), namespace=namespace).piece_flags(props[0]), namespace)

    def test_the_export_says_which_pieces_the_game_keeps_whole(self):
        # (export 36, F-139) the bar's roof and upper floor keep their fragments (bPreventChunkRemoval); its corner
        # column does not
        import tempfile
        from package import Package
        from export import Exporter, EXPORT_VERSION
        self.assertGreaterEqual(EXPORT_VERSION, 36)
        p = Package(BAR)
        with tempfile.TemporaryDirectory() as folder:
            e = Exporter(p, Path(folder))
            for name, keeps in (('XComFracLevelActor_3', True), ('XComFracLevelActor_7', True), ('XComFracLevelActor_5', None)):
                actor = p.by_name['TheWorld.PersistentLevel.' + name]
                record = e.component(actor, p.own(actor, 'FracturedStaticMeshComponent'))
                self.assertEqual(record.get('keepsPieces'), keeps, name)


class MadePieces(unittest.TestCase):
    """A wall, floor or ground made from numbers: its flags planned on what the Build makes of its donor
    (19 November 2026: the flags were greyed on made pieces)."""

    def record(self, cls, **own):
        family = pf.family_of(cls)
        raw = {k: [own.get(k, pf.CLASS_DEFAULTS[cls].get(k, False)), 'actor' if k in own else 'class'] for k in pf.FAMILY_PROPS[family]}
        return dict(family=family, raw=raw, roles={}, collides=False, bodySetup=False)

    def test_a_ground_shape_on_a_static_mesh_actor_is_a_level_piece_that_collides(self):
        cls, record = pf.made('StaticMeshActor', self.record('StaticMeshActor', bPathColliding=True, bCanStepUpOn=False), 'ground')
        self.assertEqual((cls, record['family'], record['collides'], record['bodySetup']), ('XComLevelActor', 'level', True, True))
        # its own bPathColliding kept; bCanStepUpOn saved off is written on; the rest are the level piece's defaults
        self.assertEqual(record['raw']['bPathColliding'], [True, 'actor'])
        _, unsaved = pf.made('StaticMeshActor', self.record('StaticMeshActor', bPathColliding=False), 'ground')
        self.assertEqual((unsaved['raw']['bPathColliding'], unsaved['raw']['bCanStepUpOn']), ([False, 'actor'], [True, 'table']))
        _, plain = pf.made('StaticMeshActor', self.record('StaticMeshActor'), 'ground')
        self.assertEqual(plain['raw']['bPathColliding'], [True, 'table'])      # (a static mesh actor's default is off)
        self.assertEqual(record['raw']['bCanStepUpOn'], [True, 'build'])
        self.assertEqual(record['raw']['bAlwaysConsiderForCover'], [True, 'table'])
        self.assertEqual(record['raw']['bIgnoreForCover'], [False, 'table'])
        self.assertEqual(record['roles'], dict(walking='on', cover='on', sight='on', floor='on', mouse='on'))
        p = pf.plan(cls, pf.raw_of(record)[0], dict(walking=False, cover=False))
        self.assertEqual((p['unsupported'], p['writes']), ({}, [('bAlwaysConsiderForCover', False), ('bIgnoreForCover', True)]))

    def test_a_ground_shape_on_a_level_piece_has_the_builds_writes(self):
        cls, record = pf.made('XComLevelActor', self.record('XComLevelActor', bPathColliding=False, bIgnoreForCover=True,
                                                            bIsValidDestination=False, bAlwaysConsiderForCover=False), 'ground')
        self.assertEqual(cls, 'XComLevelActor')
        self.assertEqual({k: record['raw'][k] for k in ('bPathColliding', 'bIgnoreForCover', 'bIsValidDestination', 'bAlwaysConsiderForCover')},
                         dict(bPathColliding=[True, 'build'], bIgnoreForCover=[False, 'build'], bIsValidDestination=[True, 'build'],
                              bAlwaysConsiderForCover=[False, 'actor']))
        # a value from the class, not saved by the donor, is not written by the Build (written only where saved)
        _, record = pf.made('XComOpacityFadeLevelActor', self.record('XComOpacityFadeLevelActor'), 'ground')
        self.assertEqual(record['raw']['bPathColliding'], [True, 'class'])

    def test_a_wall_or_floor_keeps_its_donors_settings_with_collision_of_its_own(self):
        donor = self.record('XComFracLevelActor', bCanStepUpOn=True)
        for kind in ('fracWall', 'fracSlab'):
            cls, record = pf.made('XComFracLevelActor', donor, kind)
            self.assertEqual((cls, record['raw'], record['collides'], record['bodySetup']), ('XComFracLevelActor', donor['raw'], False, True))

    def test_the_rule_is_the_builds(self):
        sys.path.insert(0, str(HERE.parents[1] / 'bake'))
        import frac_walls
        import native_copy
        self.assertEqual(pf.MADE_GROUND['retyped'], frac_walls.RETYPED)
        self.assertEqual(pf.MADE_GROUND['always'], {native_copy.GROUND_ON[1]: dict(value=True, classes=list(native_copy.SCENERY_CLASSES))})
        saved = {k: v == b'\x01' for k, v in native_copy.GROUND_SAVED}
        self.assertEqual(pf.MADE_GROUND['saved'], {k: v for k, v in saved.items() if k in pf.PROPS})

    def test_the_contract_carries_it(self):
        c = pf.contract()
        self.assertEqual((c['madeGround'], c['classDefaults']), (pf.MADE_GROUND, pf.CLASS_DEFAULTS))
        self.assertEqual(c['madeShell'], pf.MADE_SHELL)
        self.assertEqual(c['modelWreck'], pf.MODEL_WRECK)

    def test_a_model_that_breaks_into_a_wreck_is_a_floor(self):
        # (F-776, KB-140: the actor keeps its flags when its mesh is swapped, so a swapped wreck's top is a floor only
        # where the whole model's actor saves bPathColliding, as the game's props that leave a wreck to stand on do)
        wreck = dict(hitPoints=5, wreck=dict(asset='crate-wreck', revision=1))
        structure = pf.MADE_SHELL['structure']
        self.assertEqual(pf.model_roles(dict(collision=dict(mode='hulls'), breaks=wreck)), dict(structure, floor=True))
        # (leaving nothing, staying whole, colliding with nothing: as before)
        self.assertEqual(pf.model_roles(dict(collision=dict(mode='hulls'), breaks=dict(hitPoints=5))), structure)
        self.assertEqual(pf.model_roles(dict(collision=dict(mode='hulls'))), structure)
        self.assertEqual(pf.model_roles(dict(collision=dict(mode='none'), breaks=wreck)), pf.MADE_SHELL['scenery'])
        # (the asset's own flags over it)
        self.assertFalse(pf.model_roles(dict(collision=dict(mode='hulls'), breaks=wreck, flags=dict(floor=False)))['floor'])

    def test_a_see_through_skin_turns_its_records_flags_off(self):
        # (made shells plan, 6.4: glass is seen through; a field seen and walked through, as the game's energy fields)
        skin = dict(look=dict(mesh='m', material='x'))
        self.assertEqual(pf.shell_roles(dict(skins=[skin])),
                         dict(walking=True, cover=True, sight=True, floor=False, mouse=True))
        self.assertEqual(pf.shell_roles(dict(skins=[skin, dict(skin, seeThrough='glass')])),
                         dict(walking=True, cover=True, sight=False, floor=False, mouse=True))
        self.assertEqual(pf.shell_roles(dict(skins=[dict(skin, seeThrough='field')])),
                         dict(walking=False, cover=False, sight=False, floor=False, mouse=False))
        # the copy's own flags still go over them (the Build: dict(shell_roles(...), **flags))
        self.assertEqual(dict(pf.shell_roles(dict(skins=[dict(skin, seeThrough='field')])), mouse=True)['mouse'], True)

    def test_a_shape_with_no_collision_is_scenery_whatever_its_role(self):
        # (review finding 6: the ground role took a made ground's flags and collision over collision mode 'none')
        for role in ('structure', 'ground'):
            shell = dict(role=role, collision=dict(mode='none'))
            self.assertEqual(pf.shell_roles(shell), pf.MADE_SHELL['scenery'], role)
            self.assertFalse(pf.shell_collides(shell))
            _, record = pf.made('XComLevelActor', self.record('XComLevelActor'), 'shell', shell)
            self.assertIs(record['collides'], False, role)
            self.assertEqual({k: record['roles'][k] for k in ('walking', 'cover', 'sight', 'floor')},
                             dict(walking='off', cover='off', sight='off', floor='off'))
        for shell in (dict(), dict(role='ground'), dict(collision=dict(mode='solid')), dict(role='ground', collision=dict(mode='land'))):
            self.assertIs(pf.made('XComLevelActor', self.record('XComLevelActor'), 'shell', shell)[1]['collides'], True, shell)

    def test_a_ground_shapes_flags_are_planned_on_what_its_ground_collision_wrote(self):
        # (review finding 7) the donor saves bPathColliding off; the Build's ground_collision writes it on for the ground
        # role, so an explicit Floor off must write it off again: planned on the written value, as a ground shape's are
        donor = self.record('XComLevelActor', bPathColliding=False, bIgnoreForCover=True, bIsValidDestination=False)
        own = [{k: v[i] for k, v in donor['raw'].items()} for i in (0, 1)]
        shell = dict(role='ground')
        cls, raw, source = pf.made_settings('XComLevelActor', *own, 'shell', shell)
        self.assertEqual({k: (raw[k], source[k]) for k in ('bPathColliding', 'bIgnoreForCover', 'bIsValidDestination')},
                         dict(bPathColliding=(True, 'build'), bIgnoreForCover=(False, 'build'), bIsValidDestination=(True, 'build')))
        request = dict(pf.shell_roles(shell), floor=False)
        self.assertEqual(pf.plan(cls, raw, request)['writes'], [('bPathColliding', False)])
        # the same as a ground shape's; a structure, or a ground shape with no collision, keeps its donor's settings
        self.assertEqual(pf.made_settings('XComLevelActor', *own, 'ground'), (cls, raw, source))
        for other in (dict(), dict(role='ground', collision=dict(mode='none'))):
            self.assertEqual(pf.made_settings('XComLevelActor', *own, 'shell', other)[1]['bPathColliding'], False, other)


class SceneryFloor(unittest.TestCase):
    """The Build's floor for low scenery (F-100) as the flags read it: the reported body (Act1_IntroLevel's
    XComLevelActor_439, GermChryssalidVicGore, 31.6 high, collision off) moved into a grid grown over it was stood on
    with its Floor shown off, its walking, cover, sight and mouse turned off."""
    RAW = dict(default_raw('XComLevelActor'), bPathColliding=False)
    BODY = [-2300, -2252, 608, 668, 19, 50.6]

    def test_which_pieces(self):
        self.assertTrue(pf.low_scenery('XComLevelActor', False, self.BODY))
        self.assertTrue(pf.low_scenery('XComLevelActor', False, [0, 96, 0, 96, 0, pf.SCENERY_LOW]))
        self.assertFalse(pf.low_scenery('XComLevelActor', False, [0, 96, 0, 96, 0, pf.SCENERY_LOW + 0.5]))
        self.assertFalse(pf.low_scenery('XComLevelActor', True, self.BODY))      # it collides already
        self.assertFalse(pf.low_scenery('XComLevelActor', None, self.BODY))      # not known
        self.assertFalse(pf.low_scenery('XComDestructibleActor', False, self.BODY))
        self.assertFalse(pf.low_scenery('XComLevelActor', False, None))

    def test_floor_shows_on_until_turned_off(self):
        request = dict(walking=False, cover=False, sight=False, mouse=False)
        base, collides, state = pf.scenery_floor(self.RAW, request)
        self.assertEqual((base['bPathColliding'], collides, state), (True, True, 'on'))
        p = pf.plan('XComLevelActor', base, request)
        self.assertEqual(p['after']['floor'], 'on')
        r = pf.roles('XComLevelActor', dict(base, **dict(p['writes'])), dict(collides=True, sceneryFloor=state))
        self.assertEqual(r['floor']['limits'], ['scenery-floor'])
        self.assertNotIn('limits', r['cover'])          # it collides in the game: its settings take effect
        # Floor off: kept in the request, and the piece keeps no collision
        off = dict(request, floor=False)
        base, collides, state = pf.scenery_floor(self.RAW, off)
        self.assertEqual((base, collides, state), (self.RAW, False, 'off'))
        self.assertEqual(pf.normalize('XComLevelActor', base, off, (), collides), off)
        r = pf.roles('XComLevelActor', base, dict(collides=False, sceneryFloor=state))
        self.assertEqual(r['floor']['limits'], ['scenery-floor-off'])
        self.assertEqual(r['cover']['limits'], ['no-collision'])
        # Floor on again: the request lets it go, the Build's floor being the piece's own
        base, collides, state = pf.scenery_floor(self.RAW, dict(floor=True))
        self.assertEqual(pf.normalize('XComLevelActor', base, dict(floor=True), (), collides), {})


class Parity(unittest.TestCase):
    def test_cases_are_current(self):
        """piece_flag_cases.json is what this module gives now (write it again with --write-cases)."""
        self.assertEqual(json.loads(CASES.read_text(encoding='utf-8')), json.loads(json.dumps(make_cases())))

    def test_contract_classes_cover_compiler_classes(self):
        sys.path.insert(0, str(HERE.parents[1] / 'editor'))
        import compiler
        for cls in compiler.CLASS_FAMILY:
            self.assertIn(cls, pf.CLASSES, cls)


class VanBuilding(unittest.TestCase):
    def test_the_rules_the_page_shares(self):
        """van_building and van_building_fate over van_building_cases.json, which the page's floors.js vanOwnBuilding
        and vanBuildingFate read too (map_buildings_test.mjs): whose a building is, more than half of what it lists
        among a van's parts; what becomes of it, following the van's cab (S22)."""
        cases = json.loads((HERE / 'van_building_cases.json').read_text(encoding='utf-8'))
        for c in cases['own']:
            with self.subTest(c['why']):
                self.assertEqual(pf.van_building(set(c['listed']), set(c['parts'])), c['own'])
        for c in cases['fate']:
            with self.subTest(c['why']):
                self.assertEqual(pf.van_building_fate(c['core'], set(c['deleted']), set(c['moved'])), c['fate'])


if __name__ == '__main__':
    if '--write-cases' in sys.argv:
        CASES.write_text(json.dumps(make_cases(), indent=None, separators=(',', ':')) + '\n', encoding='utf-8', newline='\n')
        print('wrote', CASES)
    else:
        unittest.main()
