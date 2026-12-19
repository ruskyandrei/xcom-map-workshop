"""Game materials named on made pieces' zones in the map maker (the asset library plan, 22.3 and 22.5): check project's
materials part (judged as the Build judges them: project_checks.check_materials), needs' rows (project_needs
material_requirements and judge_material), what a build's answer says of them (map_runs.named_report), and the
generators' shared helper (piece_sources.zoned)."""
import unittest

import mapmaking_fixtures  # noqa: F401  (puts tools/ and the suite's folders on the path)
from command_results import Result
import map_runs
import piece_sources
import project_checks
import project_needs as pn

BRICK, CHUNK, NOWHERE = 'Brick.Materials.Brick_Brown', 'FX_Destruction.Generic_Chunk', 'Nobody.Holds.This'
WALL = dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0, tall='repeat',
                                                  openings=[], seed=2))


def entry(path, usage=('bUsedWithStaticLighting',)):
    return dict(path=path, name=path.split('.')[-1], cls='MaterialInstanceConstant', root='Test.Root', chain=[path, 'Test.Root'],
                rootHeld=True, holders=[dict(package='TestMap', bytes=1000, objects=3)], differing=[], usage=list(usage),
                blend='BLEND_Opaque', twoSided=False, lighting='MLM_Phong', permutation='none', paint=None, twin=None,
                restrictions=[], shader=dict(match='exact', factories={'FLocalVertexFactory': 3}),
                uses=dict(plain=2, fracturing=1, debris=0, instanced=0),
                support=dict(plain=dict(status='measured', reason='drawn so'), fracturing=dict(status='measured', reason='drawn so')),
                tiling=dict(kind='tiles', why=''), repeat=dict(u=192.0, v=192.0, spread=[1, 1], uses=3, source='uses'))


TABLE = dict(version=1, indexed=True, stale=False, install='lwr', notes=[], twins={},
             entries={BRICK: entry(BRICK), CHUNK: entry(CHUNK, usage=()), NOWHERE: None})


def project(*walls):
    return dict(id='p', source=dict(map='URB_Bar', sha256='a' * 64),
                added=[dict(actor='TheWorld.PersistentLevel.XComFracLevelActor_%d' % k, generated=g) for k, g in enumerate(walls, 1)])


def named(**zones):
    return piece_sources.zoned(WALL, zones)


class CheckProject(unittest.TestCase):
    def test_a_material_the_build_leaves_off_is_warned_with_its_reason(self):
        result = Result('check project', 'x')
        doc = project(named(A=BRICK), named(A=CHUNK, trim=NOWHERE), named(inside=BRICK))
        counts = project_checks.check_materials(result, doc, {}, lambda: TABLE)
        codes = [f['code'] for f in result.findings]
        self.assertEqual(sorted(c for c in codes if c != 'zone-shared'),
                         ['material-missing', 'material-refused', 'zone-not-offered'])
        refused = next(f for f in result.findings if f['code'] == 'material-refused')
        self.assertIn('XComFracLevelActor_2', refused['message'])
        self.assertIn("face 1's surface names %s" % CHUNK, refused['message'])
        self.assertIn('bUsedWithStaticLighting', refused['message'])
        self.assertEqual(refused['next'], 'mapmaker looks material --on wall <words>')
        self.assertEqual(result.count('error'), 0)          # (warned, never failing the check)
        self.assertEqual(counts, dict(pieces=3, named=1, leftOff=3))

    def test_no_index_is_said_once_a_piece_with_what_makes_it(self):
        result = Result('check project', 'x')
        table = dict(indexed=False, entries={}, twins={}, notes=[dict(code='materials-not-scanned', words='Cache everything makes it')])
        project_checks.check_materials(result, project(named(A=BRICK)), {}, lambda: table)
        [f] = result.findings
        self.assertEqual((f['code'], f['next']), ('materials-not-scanned', 'mapmaker looks material --scan'))

    def test_a_project_naming_none_reads_nothing(self):
        result = Result('check project', 'x')
        self.assertEqual(project_checks.check_materials(result, project(WALL), {}, lambda: self.fail('read')),
                         dict(pieces=0, named=0, leftOff=0))


class Faces(unittest.TestCase):
    def test_a_face_naming_a_material_shows_it_and_one_showing_another_side_its_base(self):
        # (a face's entry {base?, surface?, band?}: the faces part read it as {look, side} and stopped, KeyError)
        rec = dict(actor='TheWorld.PersistentLevel.XComFracLevelActor_1', location=[0, 0, 0], rotation=[0, 0, 0],
                   generated=named(A=BRICK, **{'B.band': CHUNK}))
        rec['generated']['wall']['sides']['B']['base'] = 'A'
        wall = project_checks.Wall(rec, lambda mesh, side, w: ('own %s' % side,))
        self.assertEqual(wall.faces['B'][1], 'A')
        self.assertEqual(wall.mats, {'A': (BRICK,), 'B': (CHUNK,)})
        plain = project_checks.Wall(dict(rec, generated=WALL), lambda mesh, side, w: ('own %s' % side,))
        self.assertEqual(plain.mats, {'A': ('own A',), 'B': ('own B',)})


class Needs(unittest.TestCase):
    def test_each_material_is_a_row_judged_by_the_index(self):
        doc = project(named(A=BRICK, trim=BRICK), named(B=NOWHERE))
        rows = [r for r in pn.requirements(doc) if r['role'] == 'material']
        self.assertEqual([(r['id'], r['records'], r['zones']) for r in rows],
                         [(BRICK, 1, ['A.surface', 'trim']), (NOWHERE, 1, ['B.surface'])])
        brick, nowhere = (pn.judge_material(r, TABLE) for r in rows)
        self.assertEqual((brick['state'], brick['have']), (pn.PRESENT, 'TestMap'))
        self.assertEqual(nowhere['state'], pn.UNAVAILABLE)
        self.assertIn('keep their look', nowhere['blocked'])
        missing = pn.judge_material(rows[0], dict(indexed=False, notes=[dict(words='not scanned')]))
        self.assertEqual((missing['state'], missing['next']), (pn.MISSING, 'mapmaker looks material --scan'))


class BuildAnswer(unittest.TestCase):
    def test_what_a_build_brought_is_said(self):
        result = Result('build', 'x')
        manifest = dict(namedMaterials=dict(materials=[dict(path=BRICK, how='holder', package='TestMap', sha256='e' * 64,
                                                            zones=[dict(actor='W', zone='A.surface')])],
                                            maps=[dict(package='TestMap')], objects=4, bytes=2048,
                                            leftOff=[dict(path=NOWHERE, code='no-holder', words='no map holds it')]))
        map_runs.named_report(result, manifest)
        self.assertEqual(result.data['namedMaterials']['materials'][0]['zones'], 1)
        self.assertEqual([f['code'] for f in result.findings], ['named-materials', 'material-left-off'])
        self.assertIn('4 object(s) and 2.0 KB brought from 1 map(s)', result.findings[0]['message'])
        map_runs.named_report(result, {})
        self.assertEqual(len(result.findings), 2)


class PatchFaces(unittest.TestCase):
    def test_a_face_keeps_its_zones_when_what_it_shows_changes(self):
        import patch_ops
        doc = project(named(A=BRICK, B=BRICK))
        out = patch_ops.faces(doc, walls=['XComFracLevelActor_1'], b='A')
        sides = out.doc['added'][0]['generated']['wall']['sides']
        self.assertEqual(sides['B'], {'base': 'A', 'surface': {'material': {'game': BRICK}}})
        self.assertEqual(sides['A'], {'surface': {'material': {'game': BRICK}}})
        self.assertIn('face B shows side A', out.done[0])
        back = patch_ops.faces(out.doc, walls=['XComFracLevelActor_1'], b='B').doc['added'][0]['generated']['wall']['sides']
        self.assertEqual(back['B'], {'surface': {'material': {'game': BRICK}}})


class Zoned(unittest.TestCase):
    def test_the_generators_helper(self):
        g = piece_sources.zoned(WALL, {'A': BRICK, 'B.band': {'game': BRICK, 'mapping': dict(mode='fit', u=1, v=1)}, 'trim': None})
        self.assertEqual(set(g['wall']['sides']), {'A', 'B'})
        self.assertIs(piece_sources.zoned(WALL, None), WALL)
        with self.assertRaisesRegex(ValueError, 'wall: its top: a wall has no zone top'):
            piece_sources.zoned(WALL, {'top': BRICK}, 'wall')
        with self.assertRaisesRegex(ValueError, 'materials is {zone: material path}'):
            piece_sources.zoned(WALL, [BRICK])


if __name__ == '__main__':
    unittest.main()
