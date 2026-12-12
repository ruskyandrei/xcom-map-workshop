"""The page's cleanup cases read by the Build, and real clones read back after a tag edit."""
import json
from pathlib import Path
import sys
import tempfile
from types import SimpleNamespace
import unittest

TOOLS = Path(__file__).resolve().parents[2]
sys.path[:0] = [str(TOOLS / d) for d in ('bake', 'viewer', 'upk', 'lab')]
import exalt_cleanup as cleanup  # noqa: E402
import labpaths  # noqa: E402
import native_copy  # noqa: E402
import package_grow  # noqa: E402
from package import Package  # noqa: E402
import projects  # noqa: E402

BAR, NO_BAR = labpaths.install_map('URB_Bar')
TAGS = ['FogPod', 'deleteme']


class Cleanup(unittest.TestCase):
    def test_shared_cases(self):
        cases = json.loads((TOOLS / 'viewer/tests/exalt_cleanup_cases.json').read_bytes())
        for case_set in cases['sets']:
            tags = case_set['tags']
            # (as targets reads a placed actor: one that saves no tag has its class's name)
            rows = [dict(index=i, name=cleanup.PL + name, tag=tag or cls, location=loc,
                         editable=cls in cleanup.PIECES or cls == 'Emitter',
                         pod=cls == 'XComLevelActor' and tag == 'FogPod',
                         vapour=cls == 'Emitter' and (template or '').split('.')[-1] in cleanup.VAPOUR)
                    for i, (name, cls, tag, template, loc) in enumerate(case_set['rows'])]
            for choice, expected in case_set['cases']:
                with self.subTest(set=case_set['streams'], choice=choice):
                    self.assertTrue(projects.valid_cleanup(choice))
                    changes = cleanup.choices(rows, dict(choice or {'mode': 'game'}, tags=tags))
                    self.assertEqual([i for i, r in enumerate(rows) if changes.get(i, r['tag']) in tags], expected)
                    self.assertEqual([i for i in case_set['untouched'] if i in changes], [])
        for bad in cases['bad']:
            self.assertFalse(projects.valid_cleanup(bad))

    @unittest.skipUnless(BAR and BAR.exists(), NO_BAR)
    def test_moved_pod_cloned_vapour_and_explicit_exceptions(self):
        p, g = Package(BAR), package_grow.Grower(str(BAR))
        def clone(name, pos):
            return native_copy.clone_actor(g, p, p.by_name[cleanup.PL + name], pos, [0, 0, 0])
        pos = [25000, 15000, 20]
        far = [26000, 15000, 20]
        pod, vapour, keep = clone('XComLevelActor_10', pos), clone('Emitter_15', pos), clone('XComLevelActor_15', far)
        st = SimpleNamespace(p=p, g=g, retag={'actors': []}, effect_record=[],
                             gone=lambda: {p.by_name[cleanup.PL + 'XComLevelActor_10']},
                             made=[dict(info=pod, actor='XComLevelActor_10', label='move:XComLevelActor_10', location=pos),
                                   dict(info=keep, actor='XComLevelActor_15', label='Pod_copy1', location=far)],
                             lane_effects=[dict(how='copied', export=vapour['actor'], actor='Mist_copy2', source='Emitter_15',
                                                location=pos)])
        # (and choices naming actors the map no longer has: a deleted copy's, an original of another export's)
        stale = {cleanup.PL + 'Pod_copy9': 'remove', cleanup.PL + 'XComLevelActor_99999': 'keep'}
        config = dict(tags=TAGS, mode='game', skip=[], actors={cleanup.PL + 'Pod_copy1': 'keep',
                                                                cleanup.PL + 'XComLevelActor_37': 'remove', **stale})
        report = cleanup.apply(st, config)
        self.assertEqual([r for r in report if r['actor'] in stale], [])
        native_copy.add_to_level(g, p, [c['actor'] for c in (pod, vapour, keep)])
        with tempfile.TemporaryDirectory() as d:
            out = Path(d) / BAR.name
            g.write(str(out))
            q = Package(out)
            cleanup.verify(q, report)
            for obj, tag in ((pod, 'FogPod'), (vapour, 'FogPod'), (keep, 'MapWorkshopKept')):
                self.assertEqual(q.effective(obj['actor'], 'Tag'), tag)
            self.assertEqual(q.effective(p.by_name[cleanup.PL + 'XComLevelActor_37'], 'Tag'), 'FogPod')
            self.assertEqual(q.effective(p.by_name[cleanup.PL + 'XComLevelActor_15'], 'Tag'), 'FogPod')
