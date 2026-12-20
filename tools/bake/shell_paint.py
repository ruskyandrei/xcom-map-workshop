"""Editable colour on individual top charts of ground-role shells.

A chart is a scripted part's top on its particular skin, independent of tessellation
and of the number of mesh cuts occupied by that part. Positions use shell-local XY.
"""
import numpy as np

import made_mesh
import made_shell_rough as rough
import paint_field
import paint_strokes


def targets(generated):
    """Eligible bindings, before inspecting the rough triangles for projection folds."""
    import made_shell
    if not (isinstance(generated, dict) and generated.get('kind') == 'shell'
            and type(generated.get('version')) is int and generated['version'] == 1):
        raise ValueError('Paint needs a version 1 ground shell.')
    shell = generated.get('shell')
    if not isinstance(shell, dict) or shell.get('role') != 'ground':
        raise ValueError('Only ground-role shells have paintable tops.')
    if 'surfacePaint' in shell:
        raise ValueError('Save shell paint beside generated.')
    made_shell.check(shell)
    out = {}
    for index, part in enumerate(shell['parts']):
        if part['kind'] not in ('plate', 'surface') or 'top' not in part.get('faces', ['top']):
            continue
        slot = int(part.get('skin', 0))
        skin = shell['skins'][slot]
        look = skin['look']
        if (skin.get('seeThrough') or look['mesh'] != paint_strokes.MESH or look.get('slot', 0) != 0
                or look['material'] not in paint_strokes.MATERIALS):
            continue
        chart = 'part:%d:skin:%d:top' % (index, slot)
        out[chart] = dict(chart=chart, part=index, skin=slot, material=look['material'], kind=part['kind'])
    return out


def validate(paint, generated, totals=None):
    """Validate the binding of every saved chart and charge their strokes to the document budget."""
    if not (isinstance(paint, dict) and paint.keys() == {'version', 'surfaces'}
            and type(paint['version']) is int and paint['version'] == 1
            and isinstance(paint['surfaces'], list) and paint['surfaces']):
        raise ValueError('Ground shell paint needs version 1 with one or more painted top charts.')
    remaining = targets(generated)
    if totals is None:
        totals = [0, 0, 0, 0]
    for s in paint['surfaces']:
        if not (isinstance(s, dict) and s.keys() == {'chart', 'zone', 'origin', 'palette', 'detail', 'strokes'}
                and s['zone'] == 'top' and s['origin'] == [0, 0] and all(type(v) in (int, float) for v in s['origin'])
                and s['detail'] == 'standard' and isinstance(s['chart'], str)):
            raise ValueError('Use a top chart with origin [0, 0] and standard detail.')
        target = remaining.pop(s['chart'], None)
        if not target:
            raise ValueError('Unknown, repeated or unsupported ground shell chart %r.' % s['chart'])
        material = target['material']
        leaves = s['palette'] == paint_strokes.palette(material, True)
        if ((not leaves and s['palette'] != paint_strokes.palette(material))
                or type(s['palette']['recipe']['version']) is not int):
            raise ValueError('Use the matching native palette for %s.' % material)
        paint_strokes.read_surface(s, totals, leaves=leaves)


def _id(poly):
    chart = poly['chart']
    if len(chart) == 3 and chart[0] in ('plate', 'surface') and chart[2] == 'top':
        return 'part:%d:skin:%d:top' % (chart[1], poly['slot'])
    return None


def _groups(faces):
    groups = {}
    for poly in faces.polys:
        groups.setdefault(_id(poly), []).append(poly)
    return groups


def _check_top(polys):
    if not polys:
        raise ValueError('The selected skin has no top geometry.')
    if any(p['normal'][2] <= 1e-6 for p in polys):
        raise ValueError('The selected top folds or stands vertically in shell-local XY.')


def _triangles(polys):
    """Maintain the original mesh diagonal. A centre fan is needed only on a collinear or thin polygon."""
    for p in polys:
        points = p['points']
        if len(points) == 3 or made_mesh.collinear_corner(points) or made_mesh.sliver_fan(points):
            yield from rough._triangulated([p], interpolate=True)
            continue
        for i in range(1, len(points)-1):
            tri = dict(p)
            for k in ('points', 'normals', 'uv0', 'cuv', 'colours'):
                if k in p:
                    tri[k] = [p[k][j] for j in (0, i, i+1)]
            yield from rough._triangulated([tri], interpolate=True)


def _refined(polys, surface, budget):
    """Freeze the slope and edge colours. Refine by interpolation only, without another roughness pass."""
    _check_top(polys)
    strokes = surface['strokes']
    brushes = [min(s['size']) for s in strokes if 'paths' in s and s['strength']]
    tris = list(_triangles(polys))
    if brushes:
        tris = rough.refine(tris, min(48, min(brushes)/4), interpolate=True)
    if len(tris) > budget:
        raise ValueError('This paint would exceed the shell triangle limit. Use a wider brush or a smaller part.')
    xy = np.asarray([c['p'][:2] for tri in tris for c in tri['c']])
    colours = np.asarray([tuple(c['c']) for tri in tris for c in tri['c']], dtype=np.float64)
    sweeps = [paint_field.Sweep(s) for s in strokes]
    paint_field.preflight(sweeps, xy)
    controls = paint_field.channels(strokes, xy, (colours[:, 2], colours[:, 1]),
                                    leaves=len(surface['palette']['layers']) == 3, sweeps=sweeps)
    colours[:, (2, 1)] = controls
    native = np.floor(colours + .5).astype(np.uint8)
    for i, tri in enumerate(tris):
        corners = tri['c']
        p = dict(tri['poly'], points=[c['p'] for c in corners], uv0=[c['uv'] for c in corners],
                 cuv=[c['cuv'] for c in corners], colours=[bytes(v) for v in native[3*i:3*i+3]])
        if 'normals' in p:
            p['normals'] = [c['n'] for c in corners]
        yield p


def apply(faces, paint, limit):
    """Paint each chart independently over the whole shape before it is shared out among meshes."""
    groups = _groups(faces)
    surfaces = {s['chart']: s for s in paint['surfaces']}
    if surfaces.keys() - groups.keys():
        raise ValueError('The selected shell top no longer exists.')
    others = sum(len(p['points'])-2 for p in faces.polys if _id(p) not in surfaces)
    replacements = {}
    for chart, s in surfaces.items():
        replacements[chart] = list(_refined(groups[chart], s, limit-others))
        others += len(replacements[chart])
    # Preserve source cut order, including side faces which belong to the same lightmap cut.
    out = []
    for poly in faces.polys:
        key = _id(poly)
        if key in replacements:
            out.extend(replacements.pop(key))
        elif key not in surfaces:
            out.append(poly)
    faces.polys = out


def charts(generated, triangles=False):
    """Discover local charts by part. Never merge stacked parts or include a side which shares their skin."""
    import made_shell
    available = targets(generated)
    if not available:
        return []
    groups = _groups(made_shell._made(made_shell._whole(generated['shell']))[0])
    out = []
    for chart, row in available.items():
        polys = groups.get(chart, [])
        try:
            _check_top(polys)
        except ValueError:
            continue
        points = np.asarray([point for p in polys for point in p['points']])
        low, high = points.min(axis=0).tolist(), points.max(axis=0).tolist()
        row.update(bounds=low[:2]+high[:2], z=[low[2], high[2]])
        if triangles:
            row['triangles'] = [[v for c in tri['c'] for v in c['p']] for tri in _triangles(polys)]
        out.append(row)
    return out


def forecast(paint, generated):
    """Measure the actual splits, including the fan vertices added by the native writer."""
    import made_shell
    shell = made_shell._whole(generated['shell'])
    if paint is not None:
        shell['surfacePaint'] = paint
    faces, parts = made_shell._meshes(shell)
    vertices = triangles = 0
    for p in faces.polys:
        points = p['points']
        centre = made_mesh.collinear_corner(points) or made_mesh.sliver_fan(points)
        vertices += len(points) + centre
        triangles += len(points)-2 + 2*centre
    return dict(vertices=vertices, triangles=triangles, pieces=len(parts))


def sample(paint, generated, chart, x, y):
    """Interpolate the actual draw colours, distinguishing a hole from the top below it."""
    import made_shell
    shell = made_shell._whole(generated['shell'])
    if paint is not None:
        shell['surfacePaint'] = paint
    polys = _groups(made_shell._made(shell)[0]).get(chart, ())
    for t in _triangles(polys):
        corners = t['c']
        (a, b), (c, d), (e, f) = (q['p'][:2] for q in corners)
        det = (c-a)*(f-b) - (e-a)*(d-b)
        if abs(det) < 1e-12:
            continue
        u = ((x-a)*(f-b) - (e-a)*(y-b))/det
        v = ((c-a)*(y-b) - (x-a)*(d-b))/det
        if min(u, v, 1-u-v) >= -1e-8:
            rg = np.asarray([[q['c'][2], q['c'][1]] for q in corners])
            red, green = np.array([1-u-v, u, v]) @ rg
            return dict(red=int(red+.5), green=int(green+.5))
    raise ValueError('The sample is outside this shell top or in an opening.')
