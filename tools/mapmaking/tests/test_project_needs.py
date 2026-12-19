"""What a project or prefab needs of the maps it is made of (project_needs.py), on records alone: the base map and the
donors its records name, the hashes its prefabs name, and each judged against what a workspace was seen to hold:
present, missing with the step that makes it, another file (a changed base map or donor) or unavailable, which is never
taken for an empty map."""
import unittest

import mapmaking_fixtures  # noqa: F401  (puts tools/ and the suite's folders on the path)
import project_needs as pn

BAR, DEPOT, IMP = 'a' * 64, 'b' * 64, 'c' * 64
EDITOR = '--editor http://127.0.0.1:8795'


def copy(package, actor='TheWorld.PersistentLevel.Crate_1'):
    return {'actor': actor + '_copy1', 'from': dict(package=package, level='base', actor=actor)}


def project(**more):
    doc = dict(id='p', source=dict(map='URB_Bar', sha256=BAR),
               added=[copy('URB_Bar'), copy('URB_Depot'), copy('urb_depot'), copy('Imp_Yard')],
               effects=dict(copies=[dict(source='Emitter_1', donor=dict(package='URB_Depot', sha256=DEPOT))]),
               sun=dict(dome=dict(map='URB_Sky', actor='SkyDome_1')))
    doc.update(more)
    return doc


class Requirements(unittest.TestCase):
    def test_material_only_maps(self):
        import paths
        paths.use('bake')
        from unittest.mock import patch
        skin = dict(look=dict(map='Imp_Skin', material='Pkg.Grass'))
        records = [dict(generated=dict(kind='shell', shell=dict(skins=[skin, skin]))),
                   dict(generated=dict(kind='fracWall', wall={}))]
        with patch('wall_faces.face_donors', side_effect=lambda g: [dict(map='Imp_Face')] if 'wall' in g else []):
            rows = pn.named_packages(dict(added=records))
        self.assertEqual(rows, {'imp_skin': ['Imp_Skin', 1], 'imp_face': ['Imp_Face', 1]})

    def test_a_walls_faces_and_trims_ask_for_their_looks_maps(self):
        # (stage M3b: a face naming a material keeps asking for the map of the look it shows, and a face's trims from
        # another look ask for that look's map; the record read as the Build reads it, made_materials.stripped)
        ice, bar = 'BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED', 'URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED'
        wall = dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.0, z1=384.0, tall='repeat', openings=[], seed=2,
                    sides=dict(A=dict(base=dict(look=dict(mesh=ice, measure=1), side='A'),
                                      surface=dict(material=dict(game='Brick.Materials.Brick_Brown'))),
                               B=dict(trims=dict(look=dict(mesh=bar, measure=1), side='B'))))
        rows = pn.named_packages(dict(added=[dict(generated=dict(kind='fracWall', version=5, wall=wall))]))
        self.assertEqual(rows, {'ewi_meldtutorial': ['EWI_MeldTutorial', 1], 'urb_bar': ['URB_Bar', 1]})

    def test_a_projects_base_and_donors(self):
        rows = pn.requirements(project())
        self.assertEqual([(r['package'], r['role'], r['records']) for r in rows],
                         [('URB_Bar', 'base', 1), ('Imp_Yard', 'donor', 1), ('URB_Depot', 'donor', 3), ('URB_Sky', 'donor', 1)])
        self.assertEqual((rows[0]['want'], rows[0]['wants']), (BAR, {BAR: ['the project']}))
        self.assertTrue(all(r['want'] is None for r in rows[1:]))     # a project names no donor's hash itself

    def test_the_prefabs_a_project_pasted_name_their_donors_hashes(self):
        dock = dict(id='f1', name='Dock', donors=[dict(package='URB_Depot', sha256=DEPOT), dict(package='URB_Bar', sha256='e' * 64),
                                                  dict(package='URB_Unused', sha256='f' * 64)])
        rows = {r['package']: r for r in pn.requirements(project(), prefabs=[dock])}
        self.assertEqual((rows['URB_Depot']['want'], rows['URB_Depot']['prefabs']), (DEPOT, ['Dock']))
        self.assertEqual(rows['URB_Bar']['wants'], {BAR: ['the project']})     # the base is the project's own file
        self.assertNotIn('URB_Unused', rows)                                    # a donor no record of the project names
        other = dict(id='f2', name='Shed', donors=[dict(package='URB_Depot', sha256='d' * 64)])
        twice = {r['package']: r for r in pn.requirements(project(), prefabs=[dock, other])}['URB_Depot']
        self.assertEqual((twice['want'], sorted(twice['wants'])), (None, sorted([DEPOT, 'd' * 64])))

    def test_a_prefabs_donors(self):
        prefab = dict(id='f', name='Dock', pieces=[copy('URB_Depot'), copy('URB_Pier')],
                      donors=[dict(package='URB_Depot', sha256=DEPOT), dict(package='URB_Pier')])
        rows = pn.requirements(prefab)
        self.assertEqual([(r['package'], r['role'], r['want'], r['records']) for r in rows],
                         [('URB_Depot', 'donor', DEPOT, 1), ('URB_Pier', 'donor', None, 1)])


class Judging(unittest.TestCase):
    def judge(self, row, **seen):
        return pn.judge(row, seen, EDITOR)

    def rows(self, **more):
        return {r['package']: r for r in pn.requirements(project(**more))}

    def test_unconverted_donor_does_not_suggest_another_prepare(self):
        row = self.judge(self.rows()['Imp_Yard'], local=IMP, unconverted=True)
        self.assertEqual(row['state'], pn.UNAVAILABLE)
        self.assertIsNone(row['next'])
        self.assertIn('Enemy Unknown', row['why'])

    def test_a_base_from_the_game(self):
        base = self.rows()['URB_Bar']
        self.assertEqual(self.judge(base, game=BAR, usable=[BAR], exports=[BAR])['state'], pn.PRESENT)
        missing = self.judge(base, game=BAR, usable=[], exports=[])
        self.assertEqual((missing['state'], missing['next'], missing['origin']), (pn.MISSING, 'mapmaker prepare URB_Bar', 'game'))
        self.assertIn('compile, build', missing['blocked'])
        # an export of an older exporter is prepared again
        old = self.judge(base, game=BAR, usable=[], exports=[BAR])
        self.assertEqual((old['state'], old['next']), (pn.MISSING, 'mapmaker prepare URB_Bar'))
        self.assertIn('older exporter', old['why'])
        # the game's file is another than the project's: nothing makes the project's here
        changed = self.judge(base, game='9' * 64, usable=[], exports=['9' * 64])
        self.assertEqual((changed['state'], changed['next'], changed['have']), (pn.CHANGED, None, '9' * 64))
        self.assertIn('the base map changed', changed['why'])
        # an export of the project's file kept from before the game's file changed: a build would read another file
        kept = self.judge(base, game='9' * 64, usable=[BAR], exports=[BAR])
        self.assertEqual((kept['state'], kept['next'], kept['have']), (pn.CHANGED, None, BAR))
        self.assertIn('from before it changed', kept['why'])

    def test_a_donor_from_the_game(self):
        depot = self.rows()['URB_Depot']
        self.assertEqual(self.judge(depot, game=DEPOT, library=DEPOT)['state'], pn.PRESENT)
        never = self.judge(depot, game=DEPOT, library='none')
        self.assertEqual((never['state'], never['next']), (pn.MISSING, 'mapmaker prepare'))
        self.assertIn('never read', never['why'])
        stale = self.judge(depot, game=DEPOT, library='9' * 64)          # read from an earlier file: read again
        self.assertEqual((stale['state'], stale['next']), (pn.CHANGED, 'mapmaker prepare'))
        self.assertIn('a changed donor', stale['why'])
        # the library read the file the project's pieces came from, and the game's file changed since
        moved = self.judge(depot, game='9' * 64, library=DEPOT)
        self.assertEqual(moved['state'], pn.CHANGED)

    def test_a_changed_donor_named_by_a_prefab(self):
        dock = dict(id='f1', name='Dock', donors=[dict(package='URB_Depot', sha256=DEPOT)])
        depot = {r['package']: r for r in pn.requirements(project(), [dock])}['URB_Depot']
        out = self.judge(depot, game='9' * 64, library='9' * 64)
        self.assertEqual((out['state'], out['next']), (pn.CHANGED, None))
        self.assertIn('a changed donor', out['why'])
        self.assertIn('prefab Dock', out['why'])

    def test_an_imported_map(self):
        imp = self.rows(source=dict(map='Imp_Yard', sha256=IMP))['Imp_Yard']
        there = dict(sha256=IMP, files=[dict(file='Imp_Yard.upk'), dict(file='map.json')], missing=[])
        out = self.judge(imp, editor=there, exports=[], usable=[])
        self.assertEqual((out['state'], out['origin'], out['files']), (pn.MISSING, 'imported', ['Imp_Yard.upk', 'map.json']))
        self.assertEqual(out['next'], 'mapmaker fetch-map Imp_Yard --sha256 %s %s, then mapmaker prepare Imp_Yard' % (IMP, EDITOR))
        # in the workspace's own imported maps: prepared from there
        out = self.judge(imp, local=IMP, editor=there, exports=[], usable=[])
        self.assertEqual((out['state'], out['next']), (pn.MISSING, 'mapmaker prepare Imp_Yard'))
        # the user's is another file now
        out = self.judge(imp, editor=dict(there, sha256='9' * 64), exports=[], usable=[])
        self.assertEqual((out['state'], out['next']), (pn.CHANGED, None))
        # a companion file its record names is gone: never copied in part
        out = self.judge(imp, editor=dict(there, missing=[dict(file='CIN_DropshipIntros_Imp_Yard.upk')]), exports=[], usable=[])
        self.assertEqual((out['state'], out['next']), (pn.UNAVAILABLE, None))
        self.assertIn('CIN_DropshipIntros_Imp_Yard.upk', out['provide'])

    def test_an_unavailable_map_is_never_present(self):
        imp = self.rows(source=dict(map='Imp_Yard', sha256=IMP))['Imp_Yard']
        for remote, words in (('none', 'nor the user\'s editor has'), ('unknown', 'could not say'), (None, 'was not asked')):
            out = self.judge(imp, editor=remote, exports=[], usable=[])
            self.assertEqual((out['state'], out['next'], out['have']), (pn.UNAVAILABLE, None, None), remote)
            self.assertIn(words, out['why'])
            self.assertIn('compile, build', out['blocked'])
        # a donor no one has and no one names a hash of
        sky = self.rows()['URB_Sky']
        self.assertEqual(self.judge(sky, editor='none', library='none')['state'], pn.UNAVAILABLE)

    def test_two_hashes_named(self):
        dock = dict(id='f1', name='Dock', donors=[dict(package='URB_Depot', sha256=DEPOT)])
        shed = dict(id='f2', name='Shed', donors=[dict(package='URB_Depot', sha256='d' * 64)])
        depot = {r['package']: r for r in pn.requirements(project(), [dock, shed])}['URB_Depot']
        out = self.judge(depot, game=DEPOT, library=DEPOT)
        self.assertEqual(out['state'], pn.CHANGED)
        self.assertIn('two files', out['why'])


if __name__ == '__main__':
    unittest.main()
