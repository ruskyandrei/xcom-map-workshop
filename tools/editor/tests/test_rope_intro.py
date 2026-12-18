"""The fast-rope cinematic chosen for a campaign map with dropship missions."""
from pathlib import Path
import sys
import tempfile
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import build  # noqa: E402
import rope_intro  # noqa: E402


def record(stream):
    return ('Maps=(Name="URB_Bar", MissionType=eMission_Abduction, DisplayName="URB_Bar (Bar) |0", '
            'StreamingMaps[0]=(MapName="%s"))' % stream)


class RopeIntro(unittest.TestCase):
    def setUp(self):
        tmp = tempfile.TemporaryDirectory()
        self.addCleanup(tmp.cleanup)
        root = Path(tmp.name)
        self.b = b = build.Build(build.BuildInputs(root / 'p.json', root, root, root, None, echo=lambda text: None))
        b.work, b.variant, b.map = root, 'RopeCheck', 'URB_Bar'
        b.native, b.install_base = {}, root / 'map.upk'
        (root / 'logs').mkdir()
        self.records = [record(rope_intro.DROPSHIP)]
        b.maps_lines = lambda: self.records
        b.doc = dict(skyranger=dict(rope=True, shown=True, flight='08'))
        b.skyranger = dict(flight='rope', shown=False, rope=dict(location=[-300.5, 640.25, 192.0], yaw=32768))

    def test_rope_intro_names_and_an_unrelated_mission_level(self):
        b = self.b
        self.assertEqual(b.intro_names(), ['CIN_FastropeIntros_RopeCheck'])
        self.records.append(record(rope_intro.FASTROPE))
        self.assertEqual(b.intro_names(), ['CIN_FastropeIntros_Rope_RopeCheck', 'CIN_FastropeIntros_RopeCheck'])
        self.assertEqual(build.intro_kind(b.intro_names()[0], b.variant), rope_intro.FASTROPE)
        for sky in [None, dict(flight='08'), dict(rope=True, shown='invalid'), b.skyranger]:
            b.doc['skyranger'] = sky
            self.assertEqual(b.intro_names()[0], 'CIN_DropshipIntros_RopeCheck')

    def test_rope_intro_refuses_a_missing_frame(self):
        self.b.skyranger.pop('rope')
        with self.assertRaisesRegex(build.BuildError, 'Fast-rope needs a landing'):
            self.b.intro_copies(self.b.work, self.records)

    def test_rope_intro_reports_a_damaged_donor_before_writing_the_chain(self):
        bad = self.b.work / 'bad.upk'
        bad.write_bytes(b'')
        self.b.skyranger['chain'] = [dict(zone='north')]
        self.b.stream_file = lambda stream: bad
        with self.assertRaisesRegex(build.BuildError, 'Cannot read the fast-rope rig'):
            self.b.intro_copies(self.b.work, self.records)

    def make_intro(self):
        sys.path.insert(0, str(HERE.parents[1] / 'lab'))
        import labpaths
        src, why = labpaths.test_file('XCOM_FASTROPE_UPK', labpaths.lwr_cooked('CIN_FastropeIntros.upk'),
                                      'CIN_FastropeIntros.upk')
        if not src or not src.is_file():
            self.skipTest(why)
        b = self.b
        b.stream_file = lambda stream: {rope_intro.FASTROPE: src}[stream]
        return b.intro_copies(b.work, self.records)

    def test_rope_intro_routes_evac_volumes_to_their_own_squad_frames(self):
        import intro_chain
        import intro_copy
        b = self.b
        b.skyranger['chain'] = [
            dict(zone='east', box=[1, 2, 3, 4, 5, 6], location=[330.25, -71.5, 0], yaw=16384),
            dict(zone='north', box=[91, 92, 13, 14, 25, 26], location=[-18.5, 64, 192], yaw=0)]
        name = self.make_intro()[rope_intro.DROPSHIP]
        path = b.work / (name + '.upk')
        targets = intro_chain.copy_chain(path, b.variant)
        self.assertEqual([z['box'] for z in targets], [z['box'] for z in b.skyranger['chain']])
        self.assertEqual([z['location'] for z in targets], [[362.25, -55.5, 0], [-2.5, 32, 192]])
        self.assertEqual([z['yaw'] for z in targets], [16384, 0])
        self.assertEqual({z['event'] for z in targets}, {'CIN_Play_FastropeIntro'})
        fallback, = intro_copy.anchors(intro_copy.lighting.Package(path), b.variant)
        self.assertEqual(fallback['location'], [-316.5, 672.25, 192.0])
        self.assertEqual(fallback['flight'], 'CIN_Play_FastropeIntro')
        self.assertEqual(len(b.stages[0]['chain'][0]['zones']), 2)

    def test_rope_intro_routes_a_native_rope_mission_without_renaming_it_twice(self):
        import intro_chain
        self.records[:] = [record(rope_intro.FASTROPE)]
        b = self.b
        b.skyranger['chain'] = [dict(zone='east', box=[1, 2, 3, 4, 5, 6], location=[330.25, -71.5, 0], yaw=16384)]
        copies = self.make_intro()
        name = 'CIN_FastropeIntros_RopeCheck'
        self.assertEqual(copies, {rope_intro.FASTROPE: name})
        self.assertEqual(b.intro_names(), [name])
        target, = intro_chain.copy_chain(b.work / (name + '.upk'), b.variant)
        self.assertEqual(target['location'], [362.25, -55.5, 0])
        self.assertEqual(target['event'], 'CIN_Play_FastropeIntro')

    def check_mission_rope(self):
        import intro_copy
        self.records[:] = [record(rope_intro.FASTROPE)]
        b = self.b
        b.map = rope_intro.DONOR
        b.landing_moves = lambda: self.fail('A map move must not move the mission landing')
        name = self.make_intro()[rope_intro.FASTROPE]
        anchor, = intro_copy.anchors(intro_copy.lighting.Package(b.work / (name + '.upk')), b.variant)
        self.assertEqual(anchor['location'], [2384, -28, 0])

    def test_rope_intro_keeps_a_mission_levels_own_fast_rope_case(self):
        self.b.native['levelLandings'] = {'MissionLevel': dict(zone=None, frame=None)}
        self.check_mission_rope()

    def test_rope_intro_keeps_a_mission_case_from_an_old_export(self):
        self.b.skyranger['keepFastRope'] = True
        self.check_mission_rope()

    def test_rope_intro_writes_the_variant_case_and_moves_the_rig_with_the_squad(self):
        import intro_copy
        b = self.b
        copies = self.make_intro()
        name = 'CIN_FastropeIntros_RopeCheck'
        self.assertEqual(copies, {rope_intro.DROPSHIP: name})
        intro = intro_copy.lighting.Package(b.work / (name + '.upk'))
        anchor, = intro_copy.anchors(intro, b.variant)
        self.assertEqual(anchor['flight'], 'CIN_Play_FastropeIntro')
        self.assertEqual(anchor['location'], [-316.5, 672.25, 192.0])
        self.assertEqual(anchor['rotation'][1], 32768)
        stage, = b.stages
        self.assertEqual(stage['donor'], rope_intro.DONOR)
        self.assertEqual({r['kind']: r['new'] for r in stage['levels']}, dict(unload=name, visibility=name))
        config = build.config_lines(self.records, [], [], b.map, b.variant, None, None, intros=copies)
        self.assertEqual(build.mapsini.slot_streams(config['maps'][0]), [name])
