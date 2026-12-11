"""What a map's missions stream into it (export 13), and textures from compiled shaders: on the LWR install's
URB_PoliceStation, which has three missions, an LWR patch, a mission stream and a material with no texture
parameter."""
from pathlib import Path
import sys
import tempfile
import unittest

sys.path.insert(0, str(Path(__file__).resolve().parents[1]))
sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'lab'))
import export  # noqa: E402
from package import Package  # noqa: E402
import labpaths  # noqa: E402

# XCOM_POLICE_UPK, else the LWR install's (the lwr setting) or the one in the folder XCOM_COOKED names; without it the
# tests skip
POLICE, NO_POLICE = labpaths.test_file('XCOM_POLICE_UPK', labpaths.lwr_cooked('URB_PoliceStation.upk'),
                                       'URB_PoliceStation.upk')


@unittest.skipUnless(POLICE and POLICE.exists(), NO_POLICE)
class Streams(unittest.TestCase):
    @classmethod
    def setUpClass(cls):
        cls.p = Package(POLICE)

    def test_the_missions_and_what_each_streams(self):
        records = export.map_records(POLICE)
        self.assertEqual([r['label'] for r in records], ['Abduction', 'Terror', 'Data recovery'])
        # export 37: each mission's kind (a council mission's is Special/<council type>)
        self.assertEqual([r['kind'] for r in records], ['Abduction', 'TerrorSite', 'CaptureAndHold'])
        self.assertEqual(records[2]['group'], 'exalt')
        # landing intros are left out; the LWR patch is in every record, the data recovery's own stream in one
        self.assertEqual(records[0]['streams'], ['patch_policestation', 'patch_hide_randomized_objects'])
        self.assertEqual(records[2]['streams'], ['URB_PoliceStation_CNH', 'patch_policestation'])
        self.assertTrue(all(not s.startswith('CIN_') for r in records for s in r['streams']))
        self.assertEqual(export.stream_package(POLICE, 'patch_policestation').name, 'patch_policestation.upk')
        self.assertIsNone(export.stream_package(POLICE, 'patch_nowhere'))
        # a package outside an install has no records
        with tempfile.TemporaryDirectory() as d:
            self.assertEqual(export.map_records(Path(d) / 'URB_PoliceStation.upk'), [])

    def test_the_dropship_intros_flight_places_for_the_map(self):
        # export 57 (the Skyranger place plan, S2 and S9): the intro's places for the map, each with the flight it plays
        intro = export.intro_places(POLICE)
        self.assertEqual(intro['stream'], 'CIN_DropshipIntros')
        self.assertTrue(intro['places'])
        for a in intro['places']:
            self.assertEqual(sorted(a), ['action', 'event', 'flight', 'group', 'location', 'rotation'])
            self.assertTrue(a['flight'] in ('01', '02', '03', '04', '05', '06', '07', '08') or a['flight'].startswith('CIN_'), a)
        # the case is found whatever its case (the intro names CsmallScout_Farm), and a map it has none for has none
        farm = export.intro_places(POLICE, 'CSmallScout_Farm')
        self.assertEqual(sorted(a['group'] for a in farm['places']), [0, 1, 2])
        self.assertEqual([a['flight'] for a in sorted(farm['places'], key=lambda a: a['group'])], ['02', '06', '08'])
        self.assertIsNone(export.intro_places(POLICE, 'No_Such_Map'))
        with tempfile.TemporaryDirectory() as d:
            self.assertIsNone(export.intro_places(Path(d) / 'URB_PoliceStation.upk'))

    def test_a_streamed_package_becomes_a_layer_of_fixed_pieces(self):
        seen = []
        with tempfile.TemporaryDirectory() as d:
            result = dict(meshes={}, materials={}, textures={}, diagnostics=[])
            streams = export.stream_layers(self.p, result, Path(d), [dict(streams=['patch_policestation', 'patch_gone'])],
                                           progress=lambda what, done, total: seen.append((what, done, total)))
        patch = streams['patch_policestation']
        self.assertEqual((patch['kind'], patch['package'], patch['error']), ('lwr', 'patch_policestation.upk', None))
        # LWR's cover blocks: placed hidden in game
        self.assertEqual((len(patch['objects']), patch['hiddenComponents'], patch['rebuildVolumes']), (6, 6, 5))
        # export 41 (KB-22): each rebuild volume as the battle reads it, the same as the Build's reading
        # (tools/bake/native_copy.py volume_sphere: the two agree on all 409 of the install's patch levels' volumes)
        spheres = patch['rebuildSpheres']
        self.assertEqual(len(spheres), 5)
        self.assertTrue(all(s['actor'].startswith('TheWorld.PersistentLevel.XComRebuildWorldDataVolume') and s['radius'] > 0
                            and len(s['centre']) == 3 for s in spheres), spheres)
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'bake'))
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'upk'))
        import audit_lighting
        import native_copy
        q = audit_lighting.Package(export.stream_package(POLICE, 'patch_policestation'))
        for s in spheres:
            centre, radius = native_copy.volume_sphere(q, q.by_name[s['actor']])
            self.assertAlmostEqual(s['radius'], radius, places=2)
            for k in range(3): self.assertAlmostEqual(s['centre'][k], centre[k], places=2)
        for o in patch['objects']:
            self.assertEqual((o['layer'], o['stream'], o['floors'], o['sceneryRole']), ('stream', 'patch_policestation', [], None))
            self.assertTrue(o['id'].startswith('stream-patch_policestation-'))
            self.assertIn(o['mesh'], result['meshes'])
        self.assertEqual(streams['patch_gone']['error'], 'not in the install')
        self.assertEqual(seen[-1], ('reading patch_policestation', 6, 6))

    def test_a_patch_levels_script_and_what_its_choosers_take_by(self):
        # export 59 (the patch levels plan, Part B): each stream's file's digest, a patch level's script taken apart,
        # the export's classes its by-class choosers take, each rebuild volume's brush box inside its cube
        import patch_script
        with tempfile.TemporaryDirectory() as d:
            result = dict(meshes={}, materials={}, textures={}, diagnostics=[],
                          objects=[dict(actorClass='XComDestructibleActor'), dict(actorClass='XComLevelActor')])
            streams = export.stream_layers(self.p, result, Path(d), [dict(streams=['URB_PoliceStation_CNH',
                                                                                   'patch_policestation'])])
        patch, mission = streams['patch_policestation'], streams['URB_PoliceStation_CNH']
        for entry, name in ((patch, 'patch_policestation'), (mission, 'URB_PoliceStation_CNH')):
            self.assertEqual(entry['sha256'], export.sha256(export.stream_package(POLICE, name)))
        self.assertNotIn('script', mission)
        script = patch['script']
        self.assertEqual(script, patch_script.read(Package(export.stream_package(POLICE, 'patch_policestation')),
                                                   patch_script.load_actions()))
        self.assertEqual((script['whole'], [c['action'] for c in script['changes']]),
                         (False, ['AddDestructibleActorEvent']))
        # its choosers take destructibles by class: the map's and the data recovery's capture point and arrays (which
        # descend from them), not the pieces they descend from (XComLevelActor)
        self.assertEqual(patch['classParents'], {'XComDestructibleActor': ['XComCapturePointActor', 'XComDestructibleActor',
                                                                           'XComRadarArrayActor']})
        for s in patch['rebuildSpheres']:
            for k in range(3):
                self.assertLessEqual(s['box']['min'][k], s['box']['max'][k])
                self.assertLessEqual(s['centre'][k] - s['radius'], s['box']['min'][k] + 0.01)
                self.assertGreaterEqual(s['centre'][k] + s['radius'], s['box']['max'][k] - 0.01)
        self.assertEqual(sorted(s['actor'].rsplit('.', 1)[-1] for s in patch['rebuildSpheres']
                                if s['actor'].rsplit('.', 1)[-1] in script['changes'][0]['areas']),
                         script['changes'][0]['areas'])

    def test_a_mission_streams_objects_with_what_lists_them_and_their_groups(self):
        # export 24 (mission types plan, C1): Police Station's data recovery stream
        with tempfile.TemporaryDirectory() as d:
            result = dict(meshes={}, materials={}, textures={}, diagnostics=[])
            streams = export.stream_layers(self.p, result, Path(d), [dict(streams=['URB_PoliceStation_CNH', 'patch_policestation'])])
        self.assertNotIn('missionObjects', streams['patch_policestation'])         # an LWR patch is no mission's
        objects = streams['URB_PoliceStation_CNH']['missionObjects']
        count = lambda kind: sum(o['kind'] == kind for o in objects)  # noqa: E731
        self.assertEqual([count(k) for k in ('dropIn', 'pod', 'landing', 'soldier', 'operative', 'radar', 'wave')],
                         [24, 2, 1, 6, 1, 4, 1])
        # every drop-in point is in a wave group; two capture points, each a volume and the actor it captures
        self.assertTrue(all(any('XComWaveSystem_0' in r for r in o['referencedBy']) for o in objects if o['kind'] == 'dropIn'))
        groups = {}
        for o in objects:
            if o['group']: groups.setdefault(o['group'], []).append(o['role'])
        self.assertEqual(sorted(groups), ['capture:XComCapturePointVolume_0', 'capture:XComCapturePointVolume_1', 'evac'])
        # (its rebuild volumes stand elsewhere; its camera and reveal point goes with it since export 54: F-335)
        self.assertEqual([sorted(groups[g]) for g in sorted(groups)][:2], [['camera', 'captured', 'volume']] * 2)
        volume = next(o for o in objects if o['actorClass'] == 'XComCapturePointVolume')
        self.assertLess(volume['box']['min'][0], volume['box']['max'][0])
        # export 54 (the EXALT missions plan, section 5): the evac the script's variables hold (no trigger volume on a
        # data recovery), each hold area's turns and order, the arrays' events (all the same on a data recovery)
        self.assertEqual(sorted(groups['evac']), ['icon', 'marker', 'point'])
        holds = {o['actor'].rsplit('.', 1)[-1]: {k: v['value'] for k, v in o['values'].items()}
                 for o in objects if o['actorClass'] == 'XComCapturePointVolume'}
        self.assertEqual(holds, {'XComCapturePointVolume_0': dict(turnsToCapture=2, sequence=1, enteredEvent='DataRelayViolated'),
                                 'XComCapturePointVolume_1': dict(turnsToCapture=3, sequence=0, enteredEvent='TransmitterViolated')})
        self.assertEqual({o['values']['hackedEvent']['value'] for o in objects if o['kind'] == 'radar'}, {'RadarArrayUsed'})
        self.assertEqual({o['array'] for o in objects if o['kind'] == 'radar'}, {None})
        # its wave sets: by turns (three waves, stopped by the transmitter's capture), then after the transmitter
        sets = streams['URB_PoliceStation_CNH']['waveSets']
        self.assertEqual([(s['event'], s['disable'], [w['turn'] for w in s['waves']], s['points']) for s in sets],
                         [(None, 'TransmitterCaptured', [2, 4, 6], 24), ('TransmitterCaptured', 'DataRelayCaptured', [0, 2], 8)])
        # and its own landing, read as a map's (a frame, its volume, the start and six soldier points)
        landings = streams['URB_PoliceStation_CNH']['landings']
        self.assertEqual(len(landings), 1)
        self.assertEqual(sorted(a['role'] for a in landings[0]['actors'])[:3], ['frame', 'playerStart', 'point'])

    def test_the_bomb_and_its_power_nodes_group_as_long_wars_mutator_finds_them(self):
        stream = POLICE.parent / 'URB_Slaughterhouse_Stream.upk'
        if not stream.exists(): self.skipTest('URB_Slaughterhouse_Stream not available')
        import mission_metadata
        objects = mission_metadata.mission_objects(Package(stream))
        groups = {}
        for o in objects:
            if o['group']: groups.setdefault(o['group'], []).append(o['role'])
        # export 33: the PointInSpace beside it too, as FindBomb collects it (F-124)
        self.assertEqual(sorted(groups['bomb']), ['bomb', 'button', 'effect', 'effect', 'effect', 'effect', 'effect',
                                                  'point', 'rebuild', 'visible', 'waypoint'])
        nodes = [g for g in groups if g.startswith('node:')]
        self.assertEqual(len(nodes), 8)
        self.assertTrue(all(sorted(groups[g]) == ['button', 'effect', 'effect', 'node', 'rebuild'] for g in nodes))

    def test_a_material_without_a_texture_parameter_takes_its_compiled_shaders(self):
        parent = self.p.by_name['StreetSet.Materials.Asphalt_Patch']
        self.assertEqual([self.p.name(t) for t in export.compiled_textures(self.p, parent)],
                         ['StreetSet.Textures.Asphalt_Patch_DIFF', 'StreetSet.Textures.Asphalt_Patch_MASK'])
        with tempfile.TemporaryDirectory() as d:
            exporter = export.Exporter(self.p, Path(d))
            info = exporter.materials[exporter.material(self.p.by_name['StreetSet.Materials.Asphalt_Patch_G'])]
            # its PatchSet (0, 0, 1, 1) picks the mask's blue channel for the cut-out
            self.assertTrue(info['diffuse'].endswith('-RGB') and info['opacity'].endswith('-B'))
            source = lambda key: exporter.textures[exporter.textures[key]['derivedFrom']]['name']  # noqa: E731
            self.assertEqual((source(info['diffuse']), source(info['opacity'])),
                             ('StreetSet.Textures.Asphalt_Patch_DIFF', 'StreetSet.Textures.Asphalt_Patch_MASK'))
            self.assertIn("colour from the compiled shader's Asphalt_Patch_DIFF, cut out by Asphalt_Patch_MASK's B channel",
                          ' '.join(d['message'] for d in exporter.diagnostics if d['source'] == info['name']))
            self.assertEqual(info['render']['opacitySource'], 'packed-alpha')
            # Firaxis's own misspelt parameter (PROP_Objects_Old's "Diffsue_Map"), known by its texture's name
            pipes = next(i for n, i in self.p.by_name.items() if n.endswith('.PipeParts_A')
                         and self.p.cls(i) == 'MaterialInstanceConstant')
            info = exporter.materials[exporter.material(pipes)]
            self.assertEqual(info['render']['diffuseParameter'], 'Diffsue_Map')
            self.assertIsNotNone(info['diffuse'])


class Actors:
    """Made-up actors read through chooser_fields' calls (by_name, exports' arch, name, effective): {path: {arch:
    the path of its archetype, or a property's value}}."""

    def __init__(self, actors):
        self.paths = list(actors)
        self.by_name = {p: i for i, p in enumerate(self.paths, 1)}
        self.props = [dict(actors[p]) for p in self.paths]
        for props in self.props:
            props['arch'] = self.by_name.get(props.get('arch'), 0)

    @property
    def exports(self):
        return [dict(arch=props['arch']) for props in self.props]

    def name(self, i):
        return self.paths[i - 1]

    def effective(self, i, key, default=None):
        while i > 0:
            if self.props[i - 1].get(key) is not None:
                return self.props[i - 1][key]
            i = self.props[i - 1]['arch']
        return default


class PatchFields(unittest.TestCase):
    """Export 59's fields for a patch level's choosers, on made-up actors and a made-up class tree."""

    def test_what_a_chooser_takes_an_actor_by_is_on_every_record(self):
        L = 'TheWorld.PersistentLevel.'
        p = Actors({'Props.ARC_Fence': dict(Tag='XComLevelActor', Layer='Fences'),
                    L + 'XComDestructibleActor_0': dict(arch='Props.ARC_Fence'),
                    L + 'XComDestructibleActor_1': dict(arch='Props.ARC_Fence', Tag='xcomdestructibleactor'),
                    L + 'PointLight_0': dict(Layer='Lights, Street'),
                    L + 'PointLight_1': dict(Tag='Lamp'),
                    L + 'Emitter_0': dict(arch='Props.ARC_Fence'),
                    L + 'PlayerStart_0': dict(Layer='Start')})
        piece = lambda actor: dict(actor=L + actor, actorClass='XComDestructibleActor', archetype='Props.ARC_Fence',  # noqa: E731
                                   editorLayers=['Fences'])
        records = [piece('XComDestructibleActor_0'), piece('XComDestructibleActor_1'),
                   dict(actor=L + 'PointLight_0', actorClass='PointLight'),
                   dict(actor=L + 'PointLight_1', actorClass='PointLight'),
                   dict(actor=L + 'Emitter_0', actorClass='Emitter'),
                   dict(actor=L + 'PlayerStart_0', actorClass='PlayerStart', archetype=None, tag=None),
                   dict(actor=L + 'Elsewhere_0', actorClass='Note')]
        export.chooser_fields(p, records)
        # a piece's tag from its archetype; one that is its class's name (in any case) is not written
        self.assertEqual(records[0], dict(piece('XComDestructibleActor_0'), tag='XComLevelActor'))
        self.assertEqual(records[1], piece('XComDestructibleActor_1'))
        # a light's layers, as a piece's; its own tag; no archetype where it has none
        self.assertEqual(records[2], dict(actor=L + 'PointLight_0', actorClass='PointLight',
                                          editorLayers=['Lights', 'Street']))
        self.assertEqual(records[3], dict(actor=L + 'PointLight_1', actorClass='PointLight', tag='Lamp'))
        # an effect's archetype by its path, and what it takes from it
        self.assertEqual(records[4], dict(actor=L + 'Emitter_0', actorClass='Emitter', archetype='Props.ARC_Fence',
                                          tag='XComLevelActor', editorLayers=['Fences']))
        # a spawn point keeps its own reading of its tag and archetype, and gains its layers
        self.assertEqual(records[5], dict(actor=L + 'PlayerStart_0', actorClass='PlayerStart', archetype=None,
                                          tag=None, editorLayers=['Start']))
        self.assertEqual(records[6], dict(actor=L + 'Elsewhere_0', actorClass='Note'))

    def test_a_class_takes_the_export_classes_that_descend_from_it(self):
        sys.path.insert(0, str(Path(__file__).resolve().parents[2] / 'upk'))
        import schema
        supers = {'Core.Object': None, 'Engine.Actor': 'Core.Object', 'Engine.StaticMeshActor': 'Engine.Actor',
                  'XComGame.XComLevelActor': 'Engine.StaticMeshActor',
                  'XComGame.XComDestructibleActor': 'XComGame.XComLevelActor', 'Engine.Light': 'Engine.Actor',
                  'Engine.PointLight': 'Engine.Light'}
        structs = {path: dict(kind='Class', super=up, props={}, order=[]) for path, up in supers.items()}
        structs['Engine.Actor.TraceHitInfo'] = dict(kind='ScriptStruct', super=None, props={}, order=[])
        tree = schema.Schema(dict(structs=structs, raw=[]))
        classes = {'XComDestructibleActor', 'XComLevelActor', 'PointLight', 'Emitter'}
        self.assertEqual(export.parents_of(['XComLevelActor', 'Actor', 'light', 'Emitter', 'TraceHitInfo'], classes,
                                           tree),
                         {'XComLevelActor': ['XComDestructibleActor', 'XComLevelActor'],
                          # (Emitter's class is not in this tree: it is only itself)
                          'Actor': ['PointLight', 'XComDestructibleActor', 'XComLevelActor'],
                          'light': ['PointLight'], 'Emitter': ['Emitter'], 'TraceHitInfo': []})
        # with no class tree read, each class takes only itself
        self.assertEqual(export.parents_of(['XComLevelActor', 'Actor'], classes, None),
                         {'XComLevelActor': ['XComLevelActor'], 'Actor': []})


if __name__ == '__main__':
    unittest.main()
