"""A baked Build's own light in the viewer's cache (game-likeness plan, stage B4).

A baked Build relights the map: the pieces it makes as new actors (a moved original's copy, an added piece) get
lightmaps of their own, and the map's pieces near its changes get new ones. Its manifest says which built actor each
project piece became (`builtActors`: the project's name for the piece to the built actor; a list for a made piece cut
into parts), which components it relit (`relitComponents`) and what the project was as built (`asBuilt`; build.py
built_actors). `export` reads those components' baked light from the built package with the export's own code
(export.Exporter.baked, stage B1: baked_light.py): every mesh component of each built actor named alone, and every
relit component. It writes the records and the atlases they name into the cache under the Build's ID:

  <cache>/builds/<buildId>/light.json         {format, buildId, pieces: {built component: its baked light, as export
                                              45 gives a piece's: lightmap, sunShadow or sunIrrelevant}, textures:
                                              {key: the texture's record, as the export's}, diagnostics,
                                              modelComponents?: {a placed model's part's built actor: its component}}
  <cache>/builds/<buildId>/texture-build-<n>.dds|.png      the atlases as stored (texture.export_texture)

A relit atlas is the map's own texture written again (lightmap_writer.py keeps its object and name), so its record
here carries the map's texture's name, and the page reads it in place of the map's (baked_light.js). The page asks
through GET /projects/<id>/build-light.json (viewer.py, builds.BuildRunner.light): `light` exports the project's last
Build's light the first time it is asked for, then serves it, joined with what the manifest says (the built actors and
the project as built), and the files from /cache-builds/<buildId>/. Another Build of the same variant's folder goes
once a newer one is exported (the package it was read from is gone).

A placed model (the asset library plan's stage L3a) is drawn on the page in its own mesh, cut or not, and lit part by
part: the manifest's `modelLight` names each placement's meshes in cut order with the identity of each one's light
layout (build.py Build.model_light), `light` gives it to the page as `models` with each part's built component, and
`pieces` holds each part's light as any built component's.

  python -B tools/viewer/build_light.py <package folder> --cache <cache> [--maps <game maps>]    export one package's
      light (the textures it did not write read from the game install's folder of maps), and print what it holds
"""
import argparse
import json
from pathlib import Path
import re
import shutil
import sys
import threading
from uuid import uuid4

import atomic_files
from export import Exporter, UNREADABLE
from package import Package
import publication
import settings

FORMAT = 4                      # 4: the four original ground corners and their baked UV1s
                                # 2: a placed model's meshes (the manifest's modelLight), each part's component read;
                                # 3: full trees use LOD 1's lightmap and sun shadow, as on the original map
FOLDER = 'builds'               # <cache>/builds/<buildId>/
URL = '/cache-builds/'          # where the page reads a Build's files (viewer.py translate_path)
BUILD_ID = re.compile(r'([A-Za-z][A-Za-z0-9_]*)-\d{8}-\d{6}(?:-[0-9a-f]{8})?')     # build.py: <variant>-<stamp>[-<attempt>]
MESHES = ('StaticMesh', 'FracturedStaticMesh')
_EXPORTING = threading.Lock()   # one export at a time: two pages asking at once get the one export


class LightError(Exception):
    def __init__(self, status, message):
        super().__init__(message)
        self.status, self.message = status, message


def has_light(m):
    """Whether a package's manifest names a Build's own light: a baked Build that relit the map (build.py)."""
    return (isinstance(m, dict) and not m.get('quick') and not m.get('lightingUnchanged')
            and isinstance(m.get('builtActors'), dict) and isinstance(m.get('asBuilt'), dict)
            and isinstance(m.get('buildId'), str) and bool(BUILD_ID.fullmatch(m['buildId'])))


def folder(cache, build_id):
    """The cache folder of a Build's light, or None for an id that is no Build's."""
    return Path(cache) / FOLDER / build_id if isinstance(build_id, str) and BUILD_ID.fullmatch(build_id) else None


def components(p, m):
    """The export indices of the components whose light a Build's light holds: each mesh component of every built
    actor `builtActors` names alone (another made piece cut into parts is drawn whole by the page, and lit live), each
    mesh component of a placed model's parts (the manifest's modelLight: the page binds each part's light to its share
    of the model's mesh), and every relit component (`relitComponents`), in the package's order."""
    out = set()
    actors = [a for a in (m.get('builtActors') or {}).values() if isinstance(a, str)]
    actors += [part.get('actor') for part in model_parts(m)]
    for actor in actors:
        index = p.by_name.get(actor) if isinstance(actor, str) else None
        if index:
            out.update(c for c in p.children.get(index, []) if 'MeshComponent' in p.cls(c))
    for name in m.get('relitComponents') or []:
        index = p.by_name.get(name) if isinstance(name, str) else None
        if index and 'MeshComponent' in p.cls(index):
            out.add(index)
    return sorted(out)


def model_parts(m):
    """Every part of every placed model the manifest's modelLight names (build.py Build.model_light), in order."""
    table = m.get('modelLight') if isinstance(m, dict) else None
    if not isinstance(table, dict):
        return []
    return [part for row in table.get('placements') or [] if isinstance(row, dict)
            for part in row.get('parts') or [] if isinstance(part, dict)]


def model_components(p, m):
    """{a placed model's part's built actor: its one mesh component's name} for the parts modelLight names (a copy
    keeps its donor's component under its new actor, which the page can't know): read from the package `p`."""
    out = {}
    for part in model_parts(m):
        index = p.by_name.get(part.get('actor')) if isinstance(part.get('actor'), str) else None
        found = [c for c in p.children.get(index, []) if 'MeshComponent' in p.cls(c)] if index else []
        if len(found) == 1:
            out[part['actor']] = p.name(found[0])
    return out


def read(package_path, m, out, caches=None):
    """The Build's light read from its package into the folder `out` (its atlases' files): the record light.json
    holds. `caches`: the game install's folder of maps, where the textures the Build did not write are (in the base
    map's texture caches; package.cache_file)."""
    p = Package(package_path, caches=caches)
    exporter = Exporter(p, Path(out), namespace='build', lightmaps=True)
    pieces = {}
    charts = {r['component'] for r in (m.get('starterCharts') or {}).get('placements', [])}
    corners = None
    for ci in components(p, m):
        try:
            mesh = p.effective(ci, 'StaticMesh', 0)
            if mesh <= 0 or p.cls(mesh) not in MESHES:
                continue
            tree = exporter.tree_for(mesh, p.refs(p.effective(ci, 'Materials')))
        except UNREADABLE as error:
            exporter.warn(p.name(ci), f'its mesh was not read: {error}')
            continue
        baked = exporter.baked(ci, mesh, 1 if tree else 0)
        if baked:
            if p.name(ci) in charts and baked.get('lightmap'):
                # The original plane is still the editor's shared drawing mesh. Read both
                # sets of half floats from this build, including the exact rounding on disk.
                if corners is None:
                    from mesh import read_mesh
                    from starter_surface import PLANE
                    old = read_mesh(p, p.by_name[PLANE])['uvs'][1]
                    new = read_mesh(p, mesh)['uvs'][1]
                    corners = [old[i:i+2] + new[i:i+2] for i in range(8, 16, 2)]
                baked['lightmap']['starterCorners'] = corners
            pieces[p.name(ci)] = baked
    models = model_components(p, m)
    return dict(format=FORMAT, buildId=m['buildId'], pieces=dict(sorted(pieces.items())),
                textures={k: v for k, v in sorted(exporter.textures.items()) if v}, diagnostics=exporter.diagnostics,
                **({'modelComponents': dict(sorted(models.items()))} if models else {}))


def export(package_path, m, cache, caches=None):
    """The Build's light (`m` its manifest, has_light) exported into the cache, unless it is there: its record. The
    folder is written beside its place and moved in whole, so a page never reads half of one."""
    target = folder(cache, m['buildId'])
    with _EXPORTING:
        if (target / 'light.json').is_file():
            kept = json.loads((target / 'light.json').read_text(encoding='utf-8'))
            if kept.get('format') == FORMAT:
                return kept
        temp = target.parent / ('.export-%s' % uuid4().hex[:8])
        temp.mkdir(parents=True)
        try:
            record = read(package_path, m, temp, caches)
            atomic_files.write_text(temp / 'light.json', json.dumps(record, indent=1) + '\n')
            if target.exists():
                shutil.rmtree(target)       # (an older format or an export cut short)
            atomic_files.replace(temp, target)
        finally:
            shutil.rmtree(temp, ignore_errors=True)
        prune(cache, m['buildId'])
        return record


def prune(cache, keep):
    """The other Builds' lights of the variant `keep` names (a Build's ID) out of the cache: their packages are gone."""
    variant = BUILD_ID.fullmatch(keep).group(1)
    root = Path(cache) / FOLDER
    for old in root.iterdir() if root.is_dir() else ():
        found = BUILD_ID.fullmatch(old.name)
        if old.is_dir() and old.name != keep and found and found.group(1) == variant:
            shutil.rmtree(old, ignore_errors=True)


def light(cache, output, project_id, variant, caches=None, assets=None):
    """The project's last Build's light for the page: what the cache holds of it (exported the first time), with what
    its manifest says: {buildId, builtAt, revision, map, actors (builtActors), project (asBuilt), pieces, textures,
    base (where its files are served)}. LightError(404) where the project's last package has none."""
    if not (isinstance(variant, str) and publication.VARIANT.fullmatch(variant)):
        raise LightError(404, 'The project has not been built yet.')
    package = Path(output) / variant
    try:
        with publication.guard(output, variant, wait=publication.READ_WAIT):
            try:
                m = json.loads((package / 'manifest.json').read_text(encoding='utf-8'))
            except (OSError, ValueError):
                raise LightError(404, 'The project has not been built yet.')
            if not isinstance(m, dict) or (m.get('project') or {}).get('id') != project_id:
                raise LightError(404, 'The project has not been built yet.')
            if not has_light(m):
                raise LightError(404, 'The project\'s last Build has no light of its own: it was a quick Build, or it '
                                      'relit nothing.')
            try:
                record = export(package / settings.COOKED / ('%s.upk' % variant), m, cache, caches)
            except (OSError,) + UNREADABLE as error:
                raise LightError(500, f'The light of the project\'s last Build could not be read: {error}')
    except publication.Busy as error:
        raise LightError(409, str(error))
    # (the assets it was made from, and those that changed since in the folder `assets`: asset_pins; a light baked on
    # another revision of a model is not the project's as built)
    import asset_pins
    changed = asset_pins.build_changes(m, assets)
    models = models_of(m, record)
    # As-built lamp identities come from the writer. A copied prop can have a live lamp even without a break group.
    live = next(((s.get('lights') or {}).get('live') for s in m.get('stages') or []
                 if isinstance(s, dict) and s.get('stage') == 'light' and isinstance(s.get('lights'), dict)), None)
    return dict(buildId=m['buildId'], builtAt=m.get('builtAt'), revision=(m.get('project') or {}).get('revision'),
                map=(m.get('source') or {}).get('map'), actors=m['builtActors'], project=m['asBuilt'],
                pieces=record['pieces'], textures=record['textures'], base='%s%s/' % (URL, m['buildId']),
                **({'liveLights': live} if isinstance(live, list) and live else {}),
                **({'assets': m['assets']} if m.get('assets') else {}),
                **({'assetsChanged': [dict(kind=c['kind'], id=c['id'], words=c['words']) for c in changed]} if changed else {}),
                **({'models': models} if models is not None else {}))


def models_of(m, record):
    """The page's record of a Build's placed models' light (research/editor-contracts.md 26.6): {version, placements:
    [{placement, actor, asset, digest, scale, key, parts: [{cut, actor, component, layout, rect, triangles}]}]}, the
    manifest's modelLight with each part's built component as the package names it (null where it has none); None
    where the manifest has no such table (no model, or a Build from before 18 December 2026)."""
    table = m.get('modelLight')
    if not isinstance(table, dict):
        return None
    names = record.get('modelComponents') or {}
    rows = []
    for row in table.get('placements') or []:
        if not isinstance(row, dict):
            continue
        rows.append(dict(row, parts=[dict(part, component=names.get(part.get('actor'))) for part in row.get('parts') or []
                                     if isinstance(part, dict)]))
    return dict(version=table.get('version'), placements=rows)


def main(argv=None):
    a = argparse.ArgumentParser(description=__doc__.split('\n\n')[0])
    a.add_argument('package', type=Path, help='a Build\'s package folder (<builds>/<Variant>)')
    a.add_argument('--cache', type=Path, required=True, help='the viewer cache to export into')
    a.add_argument('--maps', type=Path, help='the game install\'s folder of maps, where the textures '
                   'the Build did not write are')
    args = a.parse_args(argv)
    m = json.loads((args.package / 'manifest.json').read_text(encoding='utf-8'))
    if not has_light(m):
        sys.exit('%s names no light of its own (a quick Build, one that relit nothing, or one from before 27 November 2026)'
                 % args.package)
    record = export(args.package / settings.COOKED / ('%s.upk' % m['variant']), m, args.cache, args.maps)
    lit = sum(1 for r in record['pieces'].values() if r.get('lightmap'))
    print(json.dumps(dict(folder=str(folder(args.cache, m['buildId'])), pieces=len(record['pieces']), lightmaps=lit,
                          textures=len(record['textures']), diagnostics=len(record['diagnostics'])), indent=1))


if __name__ == '__main__':
    main()
