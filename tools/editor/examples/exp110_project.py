"""EXP-110's project: made walls whose faces show sides of other looks (the wall faces from any look plan: a free-form
wall's `sides` naming {look, side}), on URB_Bar.

Every wall is a copy of URB_Bar's other inside wall (Bar Int Wall A, XComDecoFracLevelActor_16: side A pub panelling
under dark red brick, side B white tiles with black diamonds under black tiles), its own look; a free-form request
(fracWall 5) four tiles long, its faces and heights its look's (faces -8 to 8, bottom -16.041, top 384), yaw 0 (face A
toward +y, north), one seed:
- W1 from (-1920, -960), the car park: face B (-y) the ice cream shop's inside wall's side A (Melt Tut Int A: sandstone
  tiles; its donor in EWI_MeldTutorial, so its materials are brought into the map);
- W2 from (-1344, -960), the car park: face B the Bar's own inside wall's side A (Bar Int Wall B: pub panelling under
  brick of another trim set; its materials in the map already);
- W3 from (0, 576), inside the Bar's ground floor (its building XComBuildingVolume_0, floor 0 from x -480 to 768 and
  y 0 to 1248): face A (+y) the commercial kit's outside crown wall's side A (Wall Ext CROWN 384A: an outside wall's
  brick), face B as the look's own (the tiles).
The car park's cars, vans and wheel stops are deleted (each assembly whole), as in EXP-90. The squad lands east of all
of it (the map's landing: soldiers at x 528 to 912, y -1488 to -1200).
Game tiles count from the map's corner (-2785, -1921, -1): tile centres at x -2737 + 96 i, y -1873 + 96 j.

Usage: exp110_project.py --store <projects folder> --builds <builds folder> [--build] [--quick]

The project is saved in the store given (a test server's scratch store). The game and the cache are the settings';
URB_Bar must have been opened in the editor."""
import argparse
import json
from pathlib import Path
import sys

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent))
sys.path.insert(0, str(HERE.parents[1] / 'viewer'))
import build  # noqa: E402
import compiler  # noqa: E402
from exp90_projects import lot_deletes  # noqa: E402
import outputnames  # noqa: E402
import projects  # noqa: E402
import settings as settings_module  # noqa: E402

MAP, PL = 'URB_Bar', 'TheWorld.PersistentLevel.'
DONOR = 'XComDecoFracLevelActor_16'
LOOK = dict(mesh='URB_Bar_FRAC.Meshes.URB_BarIntWallA_FRACTURED', measure=1)
ICE = dict(mesh='BLDG_IceCreamShop.Meshes.BLDG_MeltTutIntA_FRACTURED', measure=1)
BAR_B = dict(mesh='URB_Bar_FRAC.Meshes.URB_BarIntWallB_FRACTURED', measure=1)
CROWN = dict(mesh='ComKit_Meshes.Walls_ExtCROWN.Wall_ExtCROWN_384A_FRACTURED', measure=1)
PROJECT = ('00000000-0000-4000-8000-0000000e9110', 'EXP-110 wall faces')
LOT, BAR_FLOOR = 0.0, 16.0


def wall(sides):
    """A free-form wall in the look, four tiles long, its faces and heights its look's; `sides` as given."""
    return dict(kind='fracWall', version=5, wall=dict(free=1, x0=0.0, x1=384.0, y0=-8.0, y1=8.0, z0=-16.041, z1=384.0,
                                                      tall='repeat', openings=[], seed=1110, look=dict(LOOK), sides=sides))


PIECES = (
    # (label, location, generated)
    ('W1', [-1920.0, -960.0, LOT], wall(dict(B=dict(look=dict(ICE), side='A')))),
    ('W2', [-1344.0, -960.0, LOT], wall(dict(B=dict(look=dict(BAR_B), side='A')))),
    ('W3', [0.0, 576.0, BAR_FLOOR], wall(dict(A=dict(look=dict(CROWN), side='A')))),
)


def added(scene):
    by_actor = {o['actor']: o for o in scene['objects'] if o.get('layer') == 'base'}
    return [dict(id='00000000-0000-4000-8000-0000000e91%02d' % (k + 11), actor=PL + '%s_copy%d' % (DONOR, k + 11),
                 **{'from': dict(package=MAP, level='base', actor=PL + DONOR)}, components=[by_actor[PL + DONOR]['component']],
                 location=location, rotation=[0, 0, 0], prefab=None, partner=None, label=label, generated=generated)
            for k, (label, location, generated) in enumerate(PIECES)]


def main():
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('--store', type=Path, required=True, help='the projects folder to save it in (a scratch one)')
    a.add_argument('--builds', type=Path, required=True, help='the builds folder to build it into (a scratch one)')
    a.add_argument('--build', action='store_true')
    a.add_argument('--quick', action='store_true', help='with --build: without baking')
    args = a.parse_args()
    s = settings_module.load_settings()
    game = settings_module.resolve_game(s['game'])[0]
    if game is None:
        raise SystemExit('set the game install first')
    base = build.lwr_file(game, 'CookedPCConsole', MAP + '.upk')
    sha = build.sha256(base)
    export, scene = compiler.find_export(s['cache'], dict(source=dict(map=MAP, sha256=sha, exporterVersion=build.EXPORT_MINIMUM)),
                                         minimum=build.EXPORT_MINIMUM)
    print('base map %s (SHA-256 %s), export %s' % (base.name, sha[:12], export.parent.name))
    store = projects.ProjectStore(args.store)
    project_id, name = PROJECT
    try:
        current = store.load(project_id)
    except projects.ProjectError:
        current = None
    if current and outputnames.valid_output(current.get('output')):
        output = current['output']
    else:
        claims = outputnames.Claims(store.root, str(args.builds), [game])
        output = outputnames.allocate(name, claims.taken, outputnames.base_streams(game, MAP))
        output.pop('reason', None)
    pieces = added(scene)
    deletes = lot_deletes(scene)
    print('deleted from the car park: %d pieces of its cars, vans and wheel stops' % len(deletes))
    doc = dict(schema='xcom-map-workshop/project', schemaVersion=projects.SCHEMA_VERSION, id=project_id, name=name, mode='edit',
               source=dict(map=MAP, package=MAP + '.upk', sha256=sha, exporterVersion=scene['exporterVersion']),
               output=output, overrides=deletes, added=pieces, groups=[], buildings=[],
               nextSerial=len(pieces) + 1, view=dict(camera=[-1150, 900, -2100], target=[-1150, 0, -960]))
    if current and current.get('created'):
        doc['created'] = current['created']
    spec, report = compiler.compile_project(doc, scene, (), compiler.Library(s['cache'], game), ())
    print('compile ok' if report['ok'] else 'COMPILE ERRORS', [(e['code'], e['message'][:240]) for e in report['errors']])
    print('left out', [(e['code'], e['message'][:240]) for e in report['leftOut']])
    print('notes', json.dumps([(n['code'], n['message'][:300]) for n in report.get('notes') or [] if n['code'] == 'face-look'], indent=1))
    _, native = compiler.native_split(compiler.stream_only(spec))
    for c in native['copies']:
        g = c.get('generated') or {}
        if g.get('kind') == 'fracWall':
            print('  %-40s at %-26s sides %s donors %s' % (c['label'], [round(v, 4) for v in c['location']],
                                                         json.dumps(g['wall'].get('sides')), json.dumps(c.get('faceDonors'))))
    if not report['ok'] or report['leftOut']:
        raise SystemExit(1)
    saved = store.save(project_id, doc, current['revision'] if current else 0)
    print('saved %s as revision %d (%s): builds as %s' % (name, saved['revision'], saved['file'], output['shipAs']))
    if not args.build:
        return
    try:
        m = build.Build(build.BuildInputs(store.path(project_id), s['cache'], args.builds, game, s['udk'],
                                          quick=args.quick)).run()
    except build.BuildError as error:
        raise SystemExit('build failed: %s' % error)
    print(json.dumps({k: m.get(k) for k in ('buildId', 'variant', 'quick', 'seconds', 'packageFolder', 'folder')}))


if __name__ == '__main__':
    main()
