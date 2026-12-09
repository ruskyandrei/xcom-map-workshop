"""EXP-135's project (findings register F-365): URB_PoliceStation's data recovery with its first hold area stretched in
place, built with the stretch on the capture volume's brush component, to see in the game that the border it draws
runs on the box and that the area still counts the units on the stretched part.

URB_PoliceStation's data recovery streams URB_PoliceStation_CNH. Its first hold area in the order is hold area 1, the
transmitter's (XComCapturePointVolume_1, round the encoder XComCapturePointActor_0 on the police station's raised floor
at 80): 7 tiles along x by 6 along y. This project gives that volume a box of WIDE by NARROW tiles (along x if one fits,
else along y) round the encoder, every tile with floor at the encoder's floor height, the most of its tiles outside
the old box, its height kept; nothing else. Before F-365 the Build stretched the volume by its DrawScale3D, and the game
drew the border at the stretch times the box and off its middle: the plan says where that border would have run.

Usage: exp135_project.py <out> [--compile] [--store] [--projects <folder> --builds <folder>] (exalt_runs.py says what
each does)."""
import math

from exalt_runs import Run, short, stream_target

MAP, LEVEL = 'URB_PoliceStation', 'URB_PoliceStation_CNH'
PROJECT_ID, SHIP = '00000000-0000-4000-8000-000000000135', 'URB_PoliceS_X135'
GROUP, VOLUME, ENCODER = 'capture:XComCapturePointVolume_1', 'XComCapturePointVolume_1', 'XComCapturePointActor_0'
SIZES = ((9, 4), (4, 9), (8, 4), (4, 8), (9, 3), (3, 9))
# the volume's brush as the level saves it (its bounds' middle and half size, in its own space: native_copy.brush_bounds
# of the LWR v3 copy's URB_PoliceStation_CNH), for the border the old way drew
BRUSH_ORIGIN, BRUSH_EXTENT = (-16.0, 448.0, -34.0), (336.0, 288.0, 90.0)

run = Run()
sha, export, scene = run.scene(MAP)
grid = scene['tileGrid']
(ox, oy), size = grid['origin'][:2], (grid.get('size') or [96, 96, 64])[0]
level = scene['streams'][LEVEL]
by = {short(o['actor']): o for o in level['missionObjects']}
volume, encoder = by[VOLUME], by[ENCODER]
col = lambda p: (math.floor((p[0] - ox) / size), math.floor((p[1] - oy) / size))  # noqa: E731
centre = lambda t: [round(ox + (t[0] + 0.5) * size), round(oy + (t[1] + 0.5) * size)]  # noqa: E731
old = [volume['box']['min'][0], volume['box']['min'][1], volume['box']['min'][2],
       volume['box']['max'][0], volume['box']['max'][1], volume['box']['max'][2]]
inside = lambda t, b: b[0] <= ox + (t[0] + 0.5) * size <= b[3] and b[1] <= oy + (t[1] + 0.5) * size <= b[4]  # noqa: E731

heights = {}
for f in scene['tactical']['floorTiles']:
    heights.setdefault(col(f['location']), []).append(f['location'][2])
floor_z = encoder['location'][2]
floored = lambda t: any(abs(z - floor_z) <= 6 for z in heights.get(t, ()))  # noqa: E731
# (the encoder's mesh fills the tile beside its corner origin: F-364)
e = col([encoder['location'][0] + 48, encoder['location'][1] + 48])
fit = None
for w, h in SIZES:
    for x0 in range(e[0] - w + 1, e[0] + 1):
        for y0 in range(e[1] - h + 1, e[1] + 1):
            cols = [(x, y) for x in range(x0, x0 + w) for y in range(y0, y0 + h)]
            if not all(floored(t) for t in cols):
                continue
            score = (SIZES.index((w, h)), -sum(not inside(t, old) for t in cols))
            if fit is None or score < fit[0]:
                fit = (score, x0, y0, w, h, cols)
    if fit:
        break
if fit is None:
    raise SystemExit('no block of the sizes asked for with floor at %g round the encoder' % floor_z)
_, x0, y0, w, h, cols = fit
box = [ox + x0 * size, oy + y0 * size, round(old[2]), ox + (x0 + w) * size, oy + (y0 + h) * size, round(old[5])]


def border(b, on_actor):
    """The border the game draws round box `b` ([x0, y0, x1, y1] across): the box less 16 on each side when the
    stretch is on the brush component; with it on the actor's DrawScale3D (before F-365), the border effect (a
    component of the actor) takes the stretch again, about the actor's place."""
    mid = [(b[0] + b[3]) / 2, (b[1] + b[4]) / 2]
    half = [(b[3] - b[0]) / 2, (b[4] - b[1]) / 2]
    scale = [half[k] / BRUSH_EXTENT[k] for k in range(2)]
    loc = [mid[k] - scale[k] * BRUSH_ORIGIN[k] for k in range(2)]
    s = scale if on_actor else [1.0, 1.0]
    at = [loc[k] + s[k] * (mid[k] - loc[k]) for k in range(2)]
    return [round(at[0] - s[0] * (half[0] - 16)), round(at[1] - s[1] * (half[1] - 16)),
            round(at[0] + s[0] * (half[0] - 16)), round(at[1] + s[1] * (half[1] - 16))]


overrides = [dict(target=stream_target(LEVEL, VOLUME), box=box)]
doc = run.document(PROJECT_ID, 'EXP-135 stretched hold area', MAP, sha, scene, SHIP, missions=[dict(record=2)],
                   overrides=overrides,
                   view=dict(camera=[encoder['location'][0] + 1400, 1700, encoder['location'][1] - 800],
                             target=[encoder['location'][0], 0, encoder['location'][1]]))
near = sorted(t for t in heights if floored(t) and (inside(t, box) or inside(t, old)))
plan = dict(map=MAP, mission='data recovery (record 2)', export=str(export),
            holdArea=dict(volume=VOLUME, group=GROUP, encoder=encoder['location'], floorHeight=floor_z,
                          boxOld=old, boxNew=box, tilesNew=[w, h],
                          borderNow=border(box, False), borderBefore=border(box, True),
                          onlyNew=[centre(t) for t in near if inside(t, box) and not inside(t, old)],
                          onlyOld=[centre(t) for t in near if inside(t, old) and not inside(t, box)],
                          both=[centre(t) for t in near if inside(t, old) and inside(t, box)]))
print(box, plan['holdArea']['borderNow'], plan['holdArea']['borderBefore'])
run.finish('EXP-135', doc, scene, plan)
