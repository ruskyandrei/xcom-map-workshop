"""mapsini.py, the one reader and writer of a DefaultMaps.ini record's fields: a record read as the game reads it
(spaces allowed around '=', as a record written by hand may have them: KB-11), on a line of bytes or of text, and
written back in the kind it was given."""
from pathlib import Path
import sys
import unittest

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import mapsini  # noqa: E402
from viewer_fixtures import dep, record  # noqa: E402


class Fields(unittest.TestCase):
    def test_a_field_written_by_hand_with_spaces_around_its_equals_sign_is_read_and_set(self):
        line = (b'Maps=( MapFamily="URB_Bar",  Name = "URB_Bar",  DisplayName= "URB_Bar (Bar) |0", '
                b'MissionType =eMission_TerrorSite, bInRotation =  True, ShipType = 10, CouncilType=eFCMType_None )')
        self.assertEqual((mapsini.field(line, 'Name'), mapsini.field(line, 'DisplayName'), mapsini.field(line, 'MapFamily')),
                         ('URB_Bar', 'URB_Bar (Bar) |0', 'URB_Bar'))
        self.assertEqual((mapsini.unquoted(line, 'MissionType'), mapsini.unquoted(line, 'bInRotation'),
                          mapsini.unquoted(line, 'CouncilType')), ('eMission_TerrorSite', 'True', 'eFCMType_None'))
        # an unquoted value of digits (the installs' landed and crashed UFOs' ShipType=10)
        self.assertEqual(mapsini.unquoted(line, 'ShipType'), '10')
        new = mapsini.set_field(mapsini.set_field(line, 'Name', 'URB_Bar_Remix'), 'bInRotation', 'False', quoted=False)
        self.assertEqual((mapsini.field(new, 'Name'), mapsini.unquoted(new, 'bInRotation')), ('URB_Bar_Remix', 'False'))
        self.assertIn(b'Name="URB_Bar_Remix",', new)
        self.assertIn(b'bInRotation=False,', new)
        self.assertEqual(mapsini.set_field(line, 'ShipType', 'eShip_UFOSupply', quoted=False).count(b'ShipType=eShip_UFOSupply,'), 1)
        # a name that ends another field's is not the field (MapName, DisplayName)
        self.assertIsNone(mapsini.field(b'Maps=( DisplayName = "x", StreamingMaps[0]=( MapName = "y" ) )', 'Name'))
        with self.assertRaises(ValueError):
            mapsini.set_field(line, 'TimeOfDay', 'eMissionTime_Day', quoted=False)

    def test_a_line_of_text_is_read_and_written_as_its_bytes_are(self):
        line = record('bar')
        text = line.decode('latin-1') + ' \xa0'         # a Latin-1 no-break space: a letter of no field
        for name in ('MapFamily', 'Name', 'DisplayName'):
            self.assertEqual(mapsini.field(text, name), mapsini.field(line, name))
        for name in ('MissionType', 'bInRotation', 'CouncilType'):
            self.assertEqual(mapsini.unquoted(text, name), mapsini.unquoted(line, name))
        self.assertEqual(mapsini.slot_streams(text), mapsini.slot_streams(line))
        self.assertEqual(mapsini.stream_slots(text), mapsini.stream_slots(line))
        new, slot = mapsini.add_stream(line, 'patch_urb_bar_remix')
        self.assertIsInstance(new, bytes)
        self.assertEqual(mapsini.add_stream(line.decode('latin-1'), 'patch_urb_bar_remix'), (new.decode('latin-1'), slot))
        written = mapsini.set_field(line, 'DisplayName', 'URB_Bar_Remix (Caf\xe9) |0')
        self.assertIsInstance(written, bytes)
        self.assertIn(b'DisplayName="URB_Bar_Remix (Caf\xe9) |0"', written)
        self.assertEqual(mapsini.set_field(line.decode('latin-1'), 'DisplayName', 'URB_Bar_Remix (Caf\xe9) |0'),
                         written.decode('latin-1'))


class BareStreams(unittest.TestCase):
    def test_only_slots_inside_the_record_are_read_or_edited(self):
        body = 'Maps=(Name=Depot, DisplayName="Depot )", StreamingMaps[0]=(MapName=Level_A))'
        suffix = ', StreamingMaps[1]=(MapName="Outside"))'
        line = body + suffix
        self.assertEqual(mapsini.slot_streams(line), ['Level_A'])
        self.assertEqual(mapsini.stream_slots(line), [0])
        self.assertEqual(mapsini.renamed_maps(line, {'Outside': 'Other'}), line)
        self.assertEqual(mapsini.drop_streams(line, ['Outside']), (line, []))
        added, slot = mapsini.add_stream(line, 'Level_B')
        self.assertEqual((slot, mapsini.slot_streams(added)), (1, ['Level_A', 'Level_B']))
        self.assertTrue(added.endswith(suffix))

    def test_bare_and_quoted_names_keep_slots_and_transforms(self):
        line = ('Maps=(Name=Depot, MapFamily=Depot_Family, DisplayName="Depot MapName=Fake, test", '
                'StreamingMaps[0]=(MapName = CIN_Entry, Loc=(X=-42,Y=1,Z=0)), '
                'StreamingMaps[2]=(Rot=(Yaw=4096), MapName=Depot_Ext), '
                'StreamingMaps[1]=(MapName="Depot_Ext_Long"), StreamingMaps[5]=(MapName=Patch_Top))')
        for original in (line, line.encode('latin-1')):
            self.assertEqual(mapsini.field(original, 'Name'), 'Depot')
            self.assertEqual(mapsini.field(original, 'MapFamily'), 'Depot_Family')
            self.assertEqual(mapsini.slot_streams(original), ['CIN_Entry', 'Depot_Ext', 'Depot_Ext_Long', 'Patch_Top'])
            with self.assertRaisesRegex(ValueError, 'already'):
                mapsini.add_stream(original, 'depot_EXT')
            new = mapsini.renamed_maps(original, {'depot_ext': 'New_Ext', 'Fake': 'Wrong', 'New_Ext': 'Wrong'})
            expected = line.replace('MapName=Depot_Ext)', 'MapName="New_Ext")')
            self.assertEqual(new, expected if isinstance(original, str) else expected.encode('latin-1'))
            left, gone = mapsini.drop_streams(original, ['cin_entry', 'patch_top'])
            self.assertEqual(gone, ['CIN_Entry', 'Patch_Top'])
            self.assertEqual(mapsini.stream_slots(left), [1, 0])
            self.assertEqual(mapsini.slot_streams(left), ['Depot_Ext', 'Depot_Ext_Long'])
            self.assertIn('Yaw=4096', str(left))
            self.assertEqual(mapsini.slot_streams(mapsini.drop_patches(original)[0]),
                             ['CIN_Entry', 'Depot_Ext', 'Depot_Ext_Long'])

    def test_research_outpost_play_rotation_and_lab(self):
        import installs
        from viewer_fixtures import SLOT
        source = record('researchoutpost_ewi')
        base, variant = 'URB_ResearchOutpost_EWI', 'OutpostTest'
        copies = {'CIN_FastropeIntros': 'CIN_FastropeIntros_Test', 'URB_ResearchOutpost_CovExt': 'Extraction_Test'}
        expected = [*copies.values(), 'patch_researchoutpost']
        lines = [mapsini.set_field(record('liquorstore'), 'DisplayName', SLOT), source]
        _, play = installs.plan_record(lines, base, variant, replace=copies)
        _, _, lab = dep.plan_maps(lines, base, variant, slot_name=SLOT, replace=copies)
        manifest = dict(variant=variant, source=dict(map=base), replaceStreams=copies)
        rotation = installs.rotation_plan(lines, manifest, mode='replace', pack=True)
        for line in (play[-1], lab, rotation['block'][-1]):
            self.assertEqual(mapsini.field(line, 'Name'), variant)
            self.assertEqual(mapsini.slot_streams(line), expected)
        with self.assertRaisesRegex(ValueError, 'streams none'):
            installs.plan_record(lines, base, variant, replace={'Other': 'Unused'})


class PatchLevels(unittest.TestCase):
    """drop_patches: a cleared map's record streams none of Long War's patch levels (KNOWN-BUGS.md KB-23)."""

    def test_the_bars_patches_go_and_its_intro_stays_in_its_slot(self):
        line = record('bar')
        self.assertEqual(mapsini.slot_streams(line), ['CIN_DropshipIntros', 'patch_bar', 'patch_hide_randomized_objects'])
        new, dropped = mapsini.drop_patches(line)
        self.assertIsInstance(new, bytes)
        self.assertEqual(dropped, ['patch_bar', 'patch_hide_randomized_objects'])
        self.assertEqual((mapsini.slot_streams(new), mapsini.stream_slots(new)), (['CIN_DropshipIntros'], [0]))
        # nothing else of the record changes, and it still reads (the closing parenthesis kept)
        self.assertEqual(new.split(b'StreamingMaps')[0], line.split(b'StreamingMaps')[0])
        self.assertTrue(new.rstrip().endswith(b')'))
        self.assertEqual(new.count(b'('), new.count(b')'))
        self.assertEqual(mapsini.field(new, 'Name'), 'URB_Bar')
        # the edit patch then goes in the slot patch_bar had
        self.assertEqual(mapsini.add_stream(new, 'patch_urb_bar_remix')[1], 1)
        # a line of text likewise
        self.assertEqual(mapsini.drop_patches(line.decode('latin-1')), (new.decode('latin-1'), dropped))

    def test_a_stream_behind_a_taken_slot_moves_up_and_a_record_without_patches_is_left(self):
        entry = lambda k, name: f'StreamingMaps[{k}]=( MapName="{name}", Loc=( X=0, Y=0, Z=0 ), Rot=( Pitch=0, Yaw=0, Roll=0 ) )'  # noqa: E731
        line = ('Maps=( Name="Map", DisplayName="Map |0", ' + ', '.join(
            [entry(0, 'Patch_Map'), entry(1, 'URB_Map_CNH'), entry(2, 'CIN_Intro'), entry(5, 'patch_hide_randomized_objects')]) + ' )')
        new, dropped = mapsini.drop_patches(line)
        self.assertEqual(dropped, ['Patch_Map', 'patch_hide_randomized_objects'])       # (any case)
        # no gap is left before a stream: a travel loads only the slots before the first one (T-08)
        self.assertEqual(list(zip(mapsini.stream_slots(new), mapsini.slot_streams(new))), [(0, 'URB_Map_CNH'), (1, 'CIN_Intro')])
        self.assertTrue(new.startswith('Maps=( Name="Map", DisplayName="Map |0", StreamingMaps[0]=( MapName="URB_Map_CNH"'))
        plain = 'Maps=( Name="Map", ' + entry(0, 'CIN_Intro') + ' )'
        self.assertEqual(mapsini.drop_patches(plain), (plain, []))
        self.assertEqual(mapsini.drop_patches('Maps=( Name="Map" )'), ('Maps=( Name="Map" )', []))


class StreamsByName(unittest.TestCase):
    """drop_streams: the streams named taken out of a record (an added kind's record leaving out a level of its
    template that only speaks: the fixes batch plan, C1), the slots left with no gap."""

    def test_exalt_hqs_raid_level_goes_from_slot_0_and_the_rest_close_up(self):
        # EXALT HQ's raid record streams its talk level in 0, the intro in 1, its patch in 2 and the shared patch in 5
        entry = lambda k, name: f'StreamingMaps[{k}]=( MapName="{name}", Loc=( X=0, Y=0, Z=0 ), Rot=( Pitch=0, Yaw=0, Roll=0 ) )'  # noqa: E731
        line = ('Maps=( MapFamily="EWI_ExaltHQAssault", Name="EWI_ExaltHQAssault", MissionType=eMission_ExaltRaid, ' + ', '.join(
            [entry(0, 'EWI_ExaltHQAssault_Stream'), entry(1, 'CIN_FastropeIntros'), entry(2, 'patch_exalthq'),
             entry(5, 'patch_hide_randomized_objects')]) + ' )').encode('latin-1')
        new, dropped = mapsini.drop_streams(line, ['ewi_exalthqassault_stream'])     # (any case)
        self.assertIsInstance(new, bytes)
        self.assertEqual(dropped, ['EWI_ExaltHQAssault_Stream'])
        self.assertEqual(list(zip(mapsini.stream_slots(new), mapsini.slot_streams(new))),
                         [(0, 'CIN_FastropeIntros'), (1, 'patch_exalthq'), (2, 'patch_hide_randomized_objects')])
        self.assertEqual(new.split(b'StreamingMaps')[0], line.split(b'StreamingMaps')[0])
        self.assertEqual(new.count(b'('), new.count(b')'))
        # a name the record doesn't stream leaves it as it is; a test of a name is what drop_patches gives
        self.assertEqual(mapsini.drop_streams(line, ['URB_Bar_CNH']), (line, []))
        self.assertEqual(mapsini.drop_streams(line, mapsini.is_patch), mapsini.drop_patches(line))
        both, gone = mapsini.drop_streams(line.decode('latin-1'), ['EWI_ExaltHQAssault_Stream', 'patch_exalthq'])
        self.assertEqual(gone, ['EWI_ExaltHQAssault_Stream', 'patch_exalthq'])
        self.assertEqual(list(zip(mapsini.stream_slots(both), mapsini.slot_streams(both))),
                         [(0, 'CIN_FastropeIntros'), (1, 'patch_hide_randomized_objects')])


class DropFor(unittest.TestCase):
    """drop_for: what a build's manifest says its records stream none of (the patch levels plan, Part D): every patch
    level with dropPatches, which wins, else the levels dropStreams names; an old build's manifest drops nothing."""

    def test_a_level_off_goes_by_name_and_the_rest_close_up(self):
        line = record('bar')
        new, gone = mapsini.drop_for(line, dict(dropStreams=['patch_bar']))
        self.assertEqual(gone, ['patch_bar'])
        self.assertEqual(list(zip(mapsini.stream_slots(new), mapsini.slot_streams(new))),
                         [(0, 'CIN_DropshipIntros'), (1, 'patch_hide_randomized_objects')])
        self.assertEqual(new.split(b'StreamingMaps')[0], line.split(b'StreamingMaps')[0])
        # dropPatches wins over dropStreams; with neither (a build from before them, or None) nothing goes
        self.assertEqual(mapsini.drop_for(line, dict(dropPatches=True, dropStreams=['patch_bar'])), mapsini.drop_patches(line))
        for old in (None, {}, dict(variant='URB_Bar_x'), dict(dropPatches=False, dropStreams=[])):
            self.assertEqual(mapsini.drop_for(line, old), (line, []), old)
        # a name the record doesn't stream: as it is; a line of text likewise
        self.assertEqual(mapsini.drop_for(line, dict(dropStreams=['patch_farm'])), (line, []))
        self.assertEqual(mapsini.drop_for(line.decode('latin-1'), dict(dropStreams=['PATCH_BAR'])),
                         (new.decode('latin-1'), gone))
        self.assertEqual(mapsini.drops_of(dict(variant='x', dropStreams=['patch_bar'], dropPatches=False)),
                         dict(dropStreams=['patch_bar']))


if __name__ == '__main__':
    unittest.main()
