"""Mission-point estimates through the installed compile command, using the workspace's saved scene."""
import uuid

import mapmaking_fixtures as fx
import spine_fixtures as sf


class PointChecks(fx.Computer):
    def test_scenery_over_a_pod(self):
        ws = self.workspace()
        stand = sf.Stand(self, ws, sf.Library())
        scene = sf.scene_data()
        x, y, z = sf.ORIGIN
        at = [x + 432, y + 432, z]
        donor = scene['objects'][1]
        donor.update(layer='base', sourcePackage=sf.MAP)
        pod = dict(actor=sf.P + 'XComAlienPod_0', actorClass='XComAlienPod', kind='pod',
                   location=[at[0], at[1], z + 17], rotation=[0, 0, 0])
        scene.update(lights=[], lightMetadata=dict(version=1, areaMatcher=1), diagnostics=[],
                     tactical=dict(floorTiles=[dict(tile=[4, 4, 0])]), spawns=[pod])
        _, base = sf.make_map(ws, store=stand.projects, scene=scene)
        store = stand.projects.store
        skin = dict(look=dict(mesh='Pkg.Donor', material='Pkg.Materials.Hull'), map=dict(mode='run', repeat=256))
        plate = dict(kind='plate', outline=[[-48, -48], [48, -48], [48, 48], [-48, 48]], z0=0, z1=80)
        shell = dict(skins=[skin], parts=[plate])
        rec = dict(id=str(uuid.uuid4()), actor=donor['actor'] + '_copy1', components=[donor['component']],
                   location=at, rotation=[0, 0, 0], generated=dict(kind='shell', version=1, shell=shell))
        rec['from'] = dict(package=sf.MAP, level='base', actor=donor['actor'])
        for mode in ('solid', 'none'):
            if mode == 'none':
                shell['collision'] = dict(mode='none')
            doc = dict(base, added=[rec])
            doc.pop('cleared')
            store.save(base['id'], doc, store.load(base['id'])['revision'])
            with stand.serving():
                code, answer, _ = sf.run_main('compile', 'yard', '--workspace', ws.root)
            self.assertEqual(code, 0, answer)
            self.assertEqual(answer['data']['counts']['leftOut'], 0, answer)
            self.assertEqual('spawn-pod-places' in [f['code'] for f in answer['findings']], mode == 'solid', answer)
