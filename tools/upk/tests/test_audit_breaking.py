"""The pure parts of the breaking props audit (tools/upk/audit_breaking.py): the groups a user would call an effect
or a sound by, and the value texts of a tally."""
import sys
import unittest
from pathlib import Path

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
import audit_breaking  # noqa: E402


class Groups(unittest.TestCase):
    def test_the_install_s_common_names_fall_in_their_groups(self):
        cases = {
            'FX_Vehicle_Destruction.P_Car_Explosion': 'explosion',
            'FX_Destruction_Archetypes.Cover_Destruction_Specific.Gas_Pump_96x192': 'explosion',
            'FX_Fire_Dynamic.P_Fire_DamagedVehicle': 'fire and smoke',
            'FX_Environmental_XPack.P_Sparks_Burst': 'sparks and electrical',
            'FX_Destructible_Templates.Machine_Human': 'sparks and electrical',
            'FX_Destructible_Templates.Glass': 'glass',
            'FX_Destructible_Templates.Wood': 'splinters and wood',
            'FX_Destructible_Templates.Masonry': 'dust and debris',
            'SoundAmbience.StoneRubbleMediumCue': 'dust and debris',
            'SoundAmbience.BulletBurstImpactsFoliageCue': 'foliage',
            'SoundFX.ElectricalSparkCue': 'sparks and electrical',
            'SoundAmbience.CarExplosionCue': 'explosion',
            'SomePackage.P_Unheard_Of': 'other',
        }
        for path, group in cases.items():
            with self.subTest(path=path):
                self.assertEqual(audit_breaking.group_of(path), group)

    def test_only_the_last_part_of_a_path_is_read(self):
        # (a package named for fire holds a glass effect: the effect's own name decides)
        self.assertEqual(audit_breaking.group_of('FX_Fire_Pack.P_Glass_Shards'), 'glass')


class Values(unittest.TestCase):
    def test_value_texts(self):
        self.assertEqual(audit_breaking.value_text(dict(value=True)), 'True')
        self.assertEqual(audit_breaking.value_text(dict(value=165.0)), '165')
        self.assertEqual(audit_breaking.value_text(dict(value=0.123456)), '0.123')
        self.assertEqual(audit_breaking.value_text(dict(value=[120.0, 0.0, -0.5])), '[120, 0, -0.5]')
        self.assertEqual(audit_breaking.value_text(dict(value=b'abcd')), '<4 bytes>')
        self.assertEqual(audit_breaking.value_text(dict(value='OVERRIDE_Keep')), 'OVERRIDE_Keep')


if __name__ == '__main__':
    unittest.main()
