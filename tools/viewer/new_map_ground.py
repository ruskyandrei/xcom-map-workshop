"""One ordinary, editable patch on a freshly created map. Older projects own their
original planes and any paint on them. Restoring a source never edits a project.
"""
import paths

PATCH_ID = 'starter-ground'


def initialize(doc, scene):
    """Replace just the verified stock planes. A local template needs no library scan."""
    paths.use('bake')
    import starter_surface as surface

    dims = doc['blankBase']['grid']
    planes = surface.original_planes(scene, dims)
    template = planes[0, 0]
    target = lambda piece: dict(package=doc['source']['map'], level='base', actor=piece['actor'])
    doc['overrides'] = [dict(target=target(piece), deleted=True) for piece in planes.values()]
    shape = dict(shape='patch', free=1, plain=True, x0=0, y0=0, x1=dims[0] * surface.TILE,
                 y1=dims[1] * surface.TILE, z0=-6, z1=0)
    doc['added'] = [{'id': PATCH_ID, 'actor': template['actor'] + '_copy1',
                     'from': target(template), 'components': [template['component']],
                     'location': [*surface.ORIGIN, 0], 'rotation': [0, 0, 0],
                     'generated': dict(kind='ground', version=5, ground=shape)}]
    doc['nextSerial'] = 2


def find(doc):
    """The first patch keeps its identity through a Look change. Copies get new IDs."""
    if doc.get('blankBase'):
        return next((r for r in (doc.get('added') or []) if isinstance(r, dict) and r.get('id') == PATCH_ID), None)


def stage_for(doc, stage):
    """Changing the grid must neither stretch the patch nor lay stock planes beside it."""
    if isinstance(stage, dict) and isinstance(doc.get('blankBase'), dict) and find(doc):
        grid, own = stage.get('grid'), doc['blankBase'].get('grid')
        if (isinstance(grid, list) and isinstance(own, list) and min(len(grid), len(own)) >= 2
                and all(type(n) is int for n in grid[:2] + own[:2])
                and (grid[0] > own[0] or grid[1] > own[1])):
            return dict(stage, ground=False)
    return stage
