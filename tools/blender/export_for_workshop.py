"""Export the selection in Blender's Object Mode as one self-contained .glb for XCOM Map Workshop.
Run it in the Scripting workspace (open this file, Run Script) or from a command line.

    blender <scene.blend> --background --python export_for_workshop.py -- --out <model.glb> [options]

What it writes: the selected mesh objects as their evaluated meshes (modifiers applied, a rigged mesh in the pose it
stands in, or its rest pose with --rest-pose), triangulated and placed as in the scene. The scene's world origin
is the whole model's default pivot. The file includes normals, tangents, texture coordinates, pictures and the
selected UCX_<part>_<n> and UBX_<part>_<n> objects as the model's collision (a convex hull and a box for the object
named <part>). --lightmap-uv adds a second texture coordinate set laid out for the lightmap (Smart UV Project) on
each mesh that has none, which the editor uses before its own. Everything is made on a temporary copy that is deleted
afterwards: the scene, its objects, their modifiers, materials and selection are left as they were.

Procedural materials (noise, gradients, mixes and other nodes feeding the surface's inputs) don't export: bake them to
image textures first (Cycles' Bake to an image per input, then plug the images in). The script names each such
material and stops, unless --force is given. The armature, cameras and lights are never written.

Options (after Blender's own `--`, or in the Text editor the defaults below):
    --out <file.glb>      where to write it (default: the .blend's folder, named after the .blend)
    --lightmap-uv         add a lightmap texture coordinate set where a mesh has only one
    --rest-pose           a rigged mesh in its rest pose (default: the pose it stands in)
    --force               write even with procedural materials (their surfaces lose those inputs)

Nothing the editor ships imports this file: it needs Blender's own `bpy`. Its pure helpers (options, the helpers'
names, a material's inputs, the exporter's settings) are tested without Blender.
"""
from contextlib import ExitStack
import os
import re
import sys

try:
    import bpy  # noqa: F401  (Blender's own: present only inside Blender)
except ImportError:        # (outside Blender: the pure helpers alone)
    bpy = None

HELPER = re.compile(r'^(UCX|UBX)_(.+?)(?:_(\d+))?(?:\.\d{3})?$', re.IGNORECASE)    # the editor's (model_file.HELPER)
SURFACE_INPUTS = ('Base Color', 'Metallic', 'Roughness', 'Normal', 'Emission Color', 'Emission', 'Alpha')
PASSING = {'TEX_IMAGE', 'NORMAL_MAP', 'SEPARATE_COLOR', 'SEPARATE_RGB', 'UVMAP', 'TEX_COORD', 'MAPPING', 'REROUTE'}
LIGHTMAP_UV = 'Lightmap'


# ---------------------------------------------------------------- the pure helpers (tested without Blender)
def options(argv):
    """The script's options from Blender's command line (what follows its `--`): dict(out, lightmap_uv, rest_pose,
    force). ValueError naming an unknown option."""
    args = argv[argv.index('--') + 1:] if '--' in argv else []
    out = dict(out=None, lightmap_uv=False, rest_pose=False, force=False)
    k = 0
    while k < len(args):
        a = args[k]
        if a == '--out' and k + 1 < len(args):
            out['out'] = args[k + 1]
            k += 2
            continue
        flag = {'--lightmap-uv': 'lightmap_uv', '--rest-pose': 'rest_pose', '--force': 'force'}.get(a)
        if flag is None:
            raise ValueError('unknown option %r (the options are --out <file.glb>, --lightmap-uv, --rest-pose, '
                             '--force)' % a)
        out[flag] = True
        k += 1
    if out['out'] is not None and not out['out'].lower().endswith('.glb'):
        raise ValueError('--out names a .glb file, not %r' % out['out'])
    return out


def helper_of(name):
    """(kind 'hull' or 'box', the part it is for) of a collision helper's object name, else None."""
    m = HELPER.match(name or '')
    if not m:
        return None
    return ('hull' if m.group(1).upper() == 'UCX' else 'box', m.group(2))


def sort_objects(names):
    """(parts, helpers {name: (kind, part)}, unmatched [helper names whose part is not among the parts])."""
    loose = lambda n: re.sub(r'\.\d{3}$', '', n)
    helpers = {n: helper_of(n) for n in names if helper_of(n)}
    parts = [n for n in names if n not in helpers]
    known = {loose(p) for p in parts} | set(parts)
    unmatched = sorted(n for n, (_, part) in helpers.items() if part not in known and loose(part) not in known)
    return parts, helpers, unmatched


def procedural_inputs(links):
    """The surface inputs a material feeds from anything but pictures: `links` [(input name, [the node types on the
    way back from it])], as material_links reads them. [input names]."""
    out = []
    for name, chain in links:
        if name in SURFACE_INPUTS and any(t not in PASSING for t in chain):
            out.append(name)
    return sorted(set(out))


def export_settings(path, known=None):
    """The glTF exporter's settings for the workshop (a .glb, the selection only, modifiers applied, Y up, tangents,
    normals and texture coordinates, materials with their pictures; no animation, skin, morph, camera or light),
    `known` the exporter's property names where read, so a setting its version lacks is left out."""
    want = dict(filepath=path, export_format='GLB', use_selection=True, export_apply=True, export_yup=True,
                export_tangents=True, export_normals=True, export_texcoords=True, export_materials='EXPORT',
                export_image_format='AUTO', export_animations=False, export_skins=False, export_morph=False,
                export_cameras=False, export_lights=False, export_extras=False)
    return {k: v for k, v in want.items() if known is None or k in known}


def default_out(blend_path):
    """The .glb beside the .blend, named after it (or 'model.glb' for a scene never saved)."""
    if not blend_path:
        return os.path.abspath('model.glb')
    return os.path.splitext(blend_path)[0] + '.glb'


# ---------------------------------------------------------------- inside Blender
def material_links(material):
    """[(input name, [node types back from it])] of a material's Principled BSDF's linked inputs."""
    out = []
    tree = getattr(material, 'node_tree', None)
    if tree is None:
        return out
    for node in tree.nodes:
        if node.type != 'BSDF_PRINCIPLED':
            continue
        for socket in node.inputs:
            if not socket.is_linked:
                continue
            chain, stack, seen = [], [link.from_node for link in socket.links], set()
            while stack:
                n = stack.pop()
                if n.name in seen:
                    continue
                seen.add(n.name)
                chain.append(n.type)
                for s in n.inputs:
                    stack.extend(link.from_node for link in s.links)
            out.append((socket.name, chain))
    return out


def _temporary_copy(context, objects, rest_pose, cleanup):
    """[(copy, source)]: each selected mesh object's evaluated mesh, triangulated, as a new object at its world
    transform in a temporary collection; the armatures put in their rest pose for it when asked, then back."""
    import bmesh
    with ExitStack() as poses:
        if rest_pose:
            for obj in objects:
                for mod in obj.modifiers:
                    if mod.type == 'ARMATURE' and mod.object is not None and mod.object.data.pose_position != 'REST':
                        data = mod.object.data
                        previous = data.pose_position
                        data.pose_position = 'REST'
                        poses.callback(setattr, data, 'pose_position', previous)
        context.view_layer.update()
        depsgraph = context.evaluated_depsgraph_get()
        collection = bpy.data.collections.new('Workshop export (temporary)')
        cleanup.callback(bpy.data.collections.remove, collection)
        context.scene.collection.children.link(collection)
        made = []
        for obj in objects:
            mesh = bpy.data.meshes.new_from_object(obj.evaluated_get(depsgraph), preserve_all_data_layers=True,
                                                   depsgraph=depsgraph)
            cleanup.callback(bpy.data.meshes.remove, mesh)
            bm = bmesh.new()
            try:
                bm.from_mesh(mesh)
                bmesh.ops.triangulate(bm, faces=bm.faces[:])
                bm.to_mesh(mesh)
            finally:
                bm.free()
            copy = bpy.data.objects.new(obj.name, mesh)    # (Blender adds .001: the source keeps its name)
            cleanup.callback(bpy.data.objects.remove, copy, do_unlink=True)
            copy.matrix_world = obj.matrix_world.copy()
            collection.objects.link(copy)
            made.append((copy, obj))
        return made


def _add_lightmap_uv(context, copy):
    mesh = copy.data
    if len(mesh.uv_layers) >= 2 or not len(mesh.polygons):
        return False
    first = mesh.uv_layers.active.name if mesh.uv_layers.active is not None else None    # (a name: a new layer moves them)
    mesh.uv_layers.active = mesh.uv_layers.new(name=LIGHTMAP_UV)
    context.view_layer.objects.active = copy
    copy.select_set(True)
    with context.temp_override(active_object=copy, selected_objects=[copy], selected_editable_objects=[copy],
                               object=copy):
        bpy.ops.object.mode_set(mode='EDIT')
        try:
            bpy.ops.mesh.select_all(action='SELECT')
            # Keep islands of faces that meet at gentle angles joined in the mesh.
            bpy.ops.uv.smart_project(angle_limit=1.15, island_margin=0.02, area_weight=0.0, scale_to_bounds=False)
        finally:
            bpy.ops.object.mode_set(mode='OBJECT')
    copy.select_set(False)
    if first is not None:
        mesh.uv_layers.active = mesh.uv_layers[first]
    for layer in mesh.uv_layers:
        layer.active_render = layer.name == (first if first is not None else LIGHTMAP_UV)
    return True


def _write_selection(context, selected, helpers, opts, out, said):
    """Keep both the model's and its helpers' exact names in the GLB without changing the source objects."""
    with ExitStack() as cleanup:
        layer = context.view_layer
        cleanup.callback(setattr, layer.objects, 'active', layer.objects.active)
        for obj in layer.objects:
            if obj.select_get():
                cleanup.callback(obj.select_set, True)
                obj.select_set(False)  # only a temporary mesh may enter Edit Mode for the UV unwrap
        cleanup.callback(layer.update)
        # Blender requires unique object names. Release every copy's name before restoring
        # the originals, including when linking a copy, unwrapping or exporting fails.
        with ExitStack() as copies:
            made = _temporary_copy(context, selected, opts['rest_pose'], copies)
            layer.update()
            for copy, source in made:
                if source.name in helpers:
                    copy.data.materials.clear()
                elif opts['lightmap_uv'] and _add_lightmap_uv(context, copy):
                    said.append('%s: a lightmap texture coordinate set added' % source.name)
            for copy, source in made:
                if copy.name != source.name:
                    keep = source.name
                    source.name = 'Workshop source' if not keep.startswith('Workshop') else 'Temporary source'
                    cleanup.callback(setattr, source, 'name', keep)
                    copy.name = keep
                    if copy.name != keep:
                        raise RuntimeError('could not keep the object name %s in the export' % keep)
                copy.select_set(True)
            known = {p.identifier for p in bpy.ops.export_scene.gltf.get_rna_type().properties}
            if 'FINISHED' not in bpy.ops.export_scene.gltf(**export_settings(out, known)):
                raise RuntimeError('the glTF export was cancelled')


def export(context, opts):
    """Export the selection (the module's notes); returns the lines it says."""
    said = []
    if context.mode != 'OBJECT':
        raise RuntimeError('switch to Object Mode before exporting the selection')
    selected = [o for o in context.selected_objects if o.type == 'MESH']
    if not selected:
        raise RuntimeError('select the mesh objects to export (the model\'s parts and its UCX_/UBX_ collision)')
    parts, helpers, unmatched = sort_objects([o.name for o in selected])
    for name in unmatched:
        said.append('the collision object %s names no selected part: the editor leaves it out' % name)
    procedural = {}
    for obj in selected:
        if obj.name in helpers:
            continue
        for slot in obj.material_slots:
            if slot.material is not None:
                inputs = procedural_inputs(material_links(slot.material))
                if inputs:
                    procedural[slot.material.name] = inputs
    if procedural:
        words = '; '.join('%s (%s)' % (m, ', '.join(i)) for m, i in sorted(procedural.items()))
        if not opts['force']:
            raise RuntimeError('these materials are procedural and don\'t export: %s. Bake them to image textures first '
                               '(Cycles: Bake each input to an image, then plug the images into the material), or run '
                               'again with --force to write them without those inputs' % words)
        said.append('written without their procedural inputs (--force): %s' % words)
    out = opts['out'] or default_out(bpy.data.filepath)
    _write_selection(context, selected, helpers, opts, out, said)
    part = 'part' if len(parts) == 1 else 'parts'
    helper = 'collision object' if len(helpers) == 1 else 'collision objects'
    said.append(f'wrote {out} ({len(parts)} {part}, {len(helpers)} {helper}). '
                'Import it with Open > Assets > Import... or mapmaker asset import')
    return said


def main(argv=None):
    if bpy is None:
        raise SystemExit('run this inside Blender: blender <scene.blend> --background --python %s -- --out <model.glb>'
                         % os.path.basename(__file__))
    try:
        opts = options(sys.argv if argv is None else argv)
        for line in export(bpy.context, opts):
            print('workshop export:', line)
    except (ValueError, RuntimeError) as error:
        print('workshop export: stopped:', error)
        if bpy.app.background:
            raise SystemExit(1)


if __name__ == '__main__':
    main()
