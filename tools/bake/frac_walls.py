"""Generated fracturing walls in the variant map (private/plans/done/custom-geometry-implementation-plan.md, section 0,
stage F3): a copy of one of the map's fracturing walls (the donor) whose mesh and fragment columns are made from
numbers (frac_wall.py), everything else the donor's.

A copy that carries `generated` (native_copy.build's copies) is cloned as any fracturing copy is (clone_assembly, its
columns moved by move_columns), then add_walls changes it:

  kind 'fracWall'  dict(kind, version 1, wall: frac_wall's numbers): a FracturedStaticMesh of the wall under a
                   forced-export package of our own (PACKAGE), its RB_BodySetup (one convex box for each of the wall's
                   solids, cover_blocks' hull layout) and on the clone:
                   - the component: its StaticMesh the new mesh; FragmentBoundsMinZ and MaxZ the fragments' lowest and
                     highest world heights and NumResourceIndices the mesh's index count, as every placed wall of the
                     game saves them (research/evidence/frac-wall-audit.py, F0); its painted vertex colours (the
                     donor's LOD 0 overrides the mesh's, which the blend materials read) one for each new vertex, each
                     the colour of the donor's nearest vertex of the same slot;
                   - its lightmap (custom geometry plan, M2): in a baked Build, textures of its own the size of the
                     mesh's lightmap rectangle (frac_wall's `lightmapRect`, at the donor's density) with a texel's ring
                     (own_light; smaller built maps plan, F-151), which the relight then fills; in a
                     Build without baking (D9), one texel of the lightmap of the map's nearest lit piece, the one
                     nearest its median light, for the whole wall (a coordinate scale of 0): one even light, the
                     map's near it, in place of the donor's bake laid out for another shape (even_light); in a
                     baked Build its lightmap lists the lights that reach the made wall's own box (wall_box), as
                     native_copy.clone_copies lists them when it clones the donor, before the mesh is made (F-280);
                   - the map's dominant light (M2 item 2): in a baked Build, a shadow map of its own (a clone of one of
                     the map's ShadowMap2D of that light, its distance-field texture a blank one of the lightmap
                     rectangle's size with its ring, own_shadow_size), which the relight fills as a piece of another
                     map's, and
                     the light taken off the component's IrrelevantLights (the donor, an inside wall, lists the Bar's
                     moon there); without baking, the shadow map of the piece the even light comes from, at the same
                     texel (a scale of 0), or, where that piece has none, the light listed irrelevant, as that piece
                     and the game's inside pieces have it (dominant_shadow). Either way that map is the only one of
                     the light the piece lists: a donor outdoors has its own, laid out for its own mesh, which the
                     copy does not clone (native_copy.made_shadow_maps) and LOD 0 no longer lists (set_shadow_refs;
                     follow-ups item 2.2);
                   - the actor: its FragmentColumns written by F0's rule: one column for each tile of the game's grid
                     along the wall and each storey it reaches; a column lists the fragments whose box overlaps its
                     box (the tile along the wall, the storey, the wall's thickness), each with its lowest corner's
                     height (MinZ), lowest first; its box is the tile (cut to the wall's ends), the storey, and across
                     the wall the listed fragments' boxes together. Its posts' fragments (frac_wall's `post`, the strips
                     where it meets other made walls: the holding floors plan, Part D) are listed in none, so no blast
                     takes them (research/native/frac-hold.md). An indestructible wall has no columns.
                     A wall turned off the quarter turns has them by the
                     same rule in its own frame (turned_columns: a tile along its own line, F-145). Its list of the
                     pieces that go with it starts empty (door_columns and group_columns fill it); its neighbours'
                     columns, by the game's rule (neighbour_columns);
  kind 'fracSlab'  dict(kind, version 1, slab: frac_slab's numbers): a floor or roof slab (custom geometry plan,
                   M5), made as a wall is (its mesh by frac_slab.build, its body setup, its component, light and shadow
                   map), on a copy of one of the game's slabs (which keeps its floor flags, bPathColliding and
                   bCanStepUpOn, and its component's), the donor's painted-out fragments (EditorPaintedVisibleFragments)
                   dropped, at scale 1 whatever its donor's (as a ground shape's: unscale). Wood with a charred
                   secondary texture starts clean (wood_vertices). Its FragmentColumns follow the
                   slabs' rule (slab_columns: the piece's own 96 x 96 x 192 grid from its lowest corner less one unit,
                   a column for every cell, research/evidence/slab-audit.py). An explicit durability sets whether it
                   breaks in battle. Otherwise it holds unless its request's
                   `breaksInBattle` (an older one's `breaksFurther`) lets blasts break it (the holding floors plan,
                   B1 and B3: slab_holds): one that holds saves no FragmentColumns, the game's natives taking a
                   fragment's health only through them (L1), every fragment of its mesh saved not destroyable (L2),
                   and its component's bPreventChunkRemoval on; one that breaks keeps its columns and has the setting
                   off, so a hole in battle is a real hole and the tiles over it follow;
  kind 'ground'    dict(kind, version 1, ground: ground.py's numbers): a patch, block or ramp (custom geometry plan,
                   M6) on a copy of one of the game's plain pieces (GROUND_CLASSES: a StaticMeshComponent, its
                   material the ground's): its mesh a plain static mesh by ground.build, its body setup (a box or a
                   ramp's wedge, hulls.py), its lightmap and shadow map as a wall's; no columns (it doesn't break). A
                   donor placed scaled (the farm's ground planes at 2, the dirt road's grass at 4) gives a copy at
                   scale 1, its actor's DrawScale and DrawScale3D and its component's Scale and Scale3D set to 1
                   (unscale): the shape is made in world units, its look's repeat the one its donor's placing draws
                   (custom geometry plan, M4b item 5). A look given whole (ground_measure's recipe) carries its colour,
                   so the donor's paint is not passed to it;
  kind 'shell'     dict(kind, version 1, shell: made_shell.py's numbers): a made shape (made shells plan) on a copy of
                   one of the game's plain pieces, made as a ground shape is (a plain static mesh by made_shell.build,
                   at scale 1, retyped as a ground shape's copy), with a section for each of its skins, its
                   component's Materials the skins' materials (shell_materials: found in the map by their path, or
                   brought from the skin's map when the Build staged them), its body setup the shape's own collision
                   (made_shell.solids: thin pieces behind its surface, or as its mode says), and its mesh saving
                   UseSimpleLineCollision and UseSimpleBoxCollision true whatever its donor's (made shells plan, 6.3:
                   with either false the game would meet its drawn triangles for that kind of check, and the
                   collision made for it would count for nothing); no columns (it doesn't break);
  kind 'relit'     the copy's mesh is the donor's, unchanged: it only goes to the relight lit from nothing, as a
                   generated wall is (a reference beside one, in the same light).

The relight lights both kinds from nothing (relight.py --fresh-copy), and their tiles are seeded and rebuilt over the
generated wall's box (wall_box).

A door standing in a made wall's opening goes when the wall round it breaks (custom geometry plan, M3 item 4): a door
copied from one of the map's own walls is listed in the made wall's columns where its original's listing lands
(frac_columns.edit_columns); one that nothing lists yet (a door of another map, or one that stood in no wall) is listed
by door_columns in the wall's columns within a tile of it along the wall, on every storey, as the game's walls list
their doors (URB_Bar's door 7 in four tiles' columns, both storeys). The props and cover blocks of a group that breaks
together with a made wall are listed by group_columns in the columns they stand by (M3 item 4, F-101's limit), so they
go when that part of the wall breaks.

A made wall's columns and the fracturing pieces it touches list each other's columns (M3 item 3: neighbour_columns),
by the rule the game's own lists follow (research/native/frac-neighbours.md, F-69): a column lists another piece's
column when its box touches or overlaps that column's box cut to that piece's own bounds grown by one unit. A listing
passes a break on one step in the game (the damaged column's damage, up to its height, to each listed column), so
joined made walls, a made wall against one of the map's walls, and a wall on a storey floor break together where they
meet, as the game's do."""
import hashlib
import json
import os
import struct
import sys
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
sys.path.insert(0, str(HERE.parent / 'upk'))
sys.path.insert(0, str(HERE.parent / 'viewer'))
sys.path.insert(0, str(HERE))
import build_timing as bt  # noqa: E402
import cover_blocks  # noqa: E402
import frac_slab
import made_blasts  # noqa: E402
import frac_wall  # noqa: E402
import ground  # noqa: E402
import gen_mesh  # noqa: E402
import looks  # noqa: E402
import made_shell  # noqa: E402
import material_source  # noqa: E402
import native_fields  # noqa: E402
import wall_faces  # noqa: E402
from package import FormatError, Reader  # noqa: E402
import props as legacy_props  # noqa: E402

PACKAGE = 'XComMapEdGeo'
CUT_PACKAGE = 'XComMapEdCut'    # the map's own meshes copied with a broken piece's hole cut in (cut_copy, F-139)
KINDS = ('fracWall', 'fracSlab', 'ground', 'shell', 'relit', 'model')
MADE = ('fracWall', 'fracSlab')     # the fracturing kinds made from numbers (their own mesh and columns)
PLAIN = ('ground', 'shell', 'model')    # the kinds made as a plain static mesh on a plain piece (no columns)
SHELL_VERSIONS = (1,)               # a made shape's request (made shells plan, 3.3)
# the kinds whose copy stands at scale 1 whatever its donor's (their numbers and looks are in world units: the editor
# draws them so, custom geometry plan M4b item 5)
UNSCALED = ('fracWall', 'fracSlab', 'ground', 'shell', 'model')
# the classes a ground shape copies (plain pieces with a StaticMeshComponent, which the editor copies natively)
GROUND_CLASSES = ('XComLevelActor', 'StaticMeshActor', 'XComOpacityFadeLevelActor')
# the request's versions: 1, a wall's numbers; 2 (custom geometry plan, M3 item 2 and M4 item 1), with its end styles
# (`ends`), which the compiler works out from where the project's made walls meet, and its look (`look`, one of
# frac_wall.LOOKS); version 1 reads as two free ends in the Bar's inside wall; 3 (M4), its look named by its donor
# (`look: {mesh, measure}`, looks.py), any of the game's fracturing walls
# 4 (the custom geometry improvements plan, stage 2): the free form, its numbers `free: 1` saying everything in fields
# at any size (FREE_VERSION)
VERSIONS = (1, 2, 3, 4)
# a slab's and a ground shape's: 1, a look id (slab_looks.json, ground_looks.json) or none; 2 (M4), the look named by
# its donor (a ground shape's also by its material); 3, the free form
OTHER_VERSIONS = (1, 2, 3)
FREE_VERSION = {'fracWall': 4, 'fracSlab': 3, 'ground': 3}
TILE, STOREY = 96.0, 192.0
# the shortest wall (its tile edges' distance): a solid of 24 between its ends' insets
MIN_LENGTH = 24 + 2 * int(frac_wall.RECIPE['endInset'])
FORCED_EXPORT = 0x1
OWN_MAX = 1024      # a made piece's own lightmap and shadow map textures: no larger than the game's largest


def check(generated):
    """The copy's `generated` request, checked: dict(kind, version, wall) or ValueError."""
    if not isinstance(generated, dict) or generated.get('kind') not in KINDS:
        raise ValueError('a generated piece of an unknown kind: %r' % (generated,))
    if generated['kind'] == 'model':
        # a placed model of the user's assets (the asset library plan, 7.1): its record's and the compiler's fields
        import model_writer
        return model_writer.check(generated)
    if generated['kind'] == 'shell':
        if generated.get('version') not in SHELL_VERSIONS:
            raise ValueError('a made shape of request version %r (this Build knows %s)'
                             % (generated.get('version'), ' and '.join(map(str, SHELL_VERSIONS))))
        made_shell.check(generated.get('shell'))
        return generated
    if generated.get('version', 1) not in VERSIONS:
        raise ValueError('generated wall request version %r (this Build knows %s)'
                         % (generated.get('version'), ' and '.join(map(str, VERSIONS))))
    if generated['kind'] == 'relit':
        return generated
    if generated.get('version', 1) == FREE_VERSION[generated['kind']]:
        return check_free(generated)
    if generated['kind'] in ('fracSlab', 'ground'):
        version = generated.get('version', 1)
        if version not in OTHER_VERSIONS:
            raise ValueError('generated %s request version %r (this Build knows %s)'
                             % (generated['kind'], version, ' and '.join(map(str, OTHER_VERSIONS))))
        numbers = generated.get('slab' if generated['kind'] == 'fracSlab' else 'ground')
        donor_look(generated['kind'], numbers, version, 2)
        if generated['kind'] == 'fracSlab':
            frac_slab.check(generated.get('slab'))
        else:
            ground.check(generated.get('ground'))
        return generated
    wall = generated.get('wall')
    if not isinstance(wall, dict) or not all(isinstance(wall.get(k), (int, float)) for k in ('x0', 'x1')):
        raise ValueError('a generated wall needs its ends, x0 and x1')
    for key, what in (('ends', 'end styles'), ('posts', 'posts'), ('look', 'look')):
        if key in wall and generated.get('version', 1) < 2:
            raise ValueError("a generated wall's %s come%s with request version 2" % (what, 's' if key == 'look' else ''))
    donor_look('fracWall', wall, generated.get('version', 1), 3)
    R = frac_wall.look_of(wall)
    # (the shortest wall and its storeys by its look: the Bar look's 40 units, one or two storeys)
    inset = max(0.0, float(R['endInset']))
    least = MIN_LENGTH if not frac_wall.general(R) else 24 + 2 * inset
    if wall['x1'] - wall['x0'] < least:
        raise ValueError('a generated wall shorter than %d units (its solid %d, its ends stopping %d short)'
                         % (least, least - 2 * inset, inset))
    storeys = frac_wall.storeys_of(R)
    if wall.get('storeys', max(storeys)) not in storeys:
        raise ValueError('a generated wall of %r storeys (it has %s)' % (wall.get('storeys'), ' or '.join(map(str, storeys))))
    frac_wall.ends_of(wall)
    frac_wall.posts_of(wall)
    for o in wall.get('openings') or []:
        if not all(isinstance(o.get(k), (int, float)) for k in ('x0', 'x1', 'z0', 'z1')) \
                or not (wall['x0'] <= o['x0'] < o['x1'] <= wall['x1']) or not o['z0'] < o['z1']:
            raise ValueError('an opening outside its wall or of no size: %r' % (o,))
    return generated


def check_free(generated):
    """A free-form request (FREE_VERSION) checked: its numbers `free: 1`, a look absent, a look id or a donor look
    resolved (looks.resolved), and what its generator says it can build (each generator's check of the free form)."""
    kind = generated['kind']
    key = {'fracWall': 'wall', 'fracSlab': 'slab', 'ground': 'ground'}[kind]
    numbers = generated.get(key)
    if not isinstance(numbers, dict) or numbers.get('free') != 1:
        raise ValueError('a generated %s of request version %d is in the free form (free: 1)' % (kind, FREE_VERSION[kind]))
    look = numbers.get('look')
    if isinstance(look, dict):
        looks.check_look(looks.REQUESTS[kind][0], look)
        if not isinstance(look.get('recipe'), dict):
            raise ValueError('the look of %s has not been resolved (looks.resolved)' % look['mesh'])
    if 'mapping' in numbers:
        import uv_mapping
        uv_mapping.check(numbers['mapping'])
    generator = {'fracWall': frac_wall, 'fracSlab': frac_slab, 'ground': ground}[kind]
    if not hasattr(generator, 'check_free'):
        raise ValueError('this Build makes no free-form %s yet' % kind)
    generator.check_free(numbers)
    return generated


def donor_look(kind, numbers, version, since):
    """A request's look named by its donor (a dict: looks.py) comes with request version `since`, which always names
    one, and has been resolved (its recipe put in by looks.resolved); a look id with an older one. ValueError
    otherwise."""
    look = numbers.get('look') if isinstance(numbers, dict) else None
    if isinstance(look, dict):
        if version < since:
            raise ValueError('a generated %s whose look is named by its donor comes with request version %d' % (kind, since))
        looks.check_look(looks.REQUESTS[kind][0], look)
        if not isinstance(look.get('recipe'), dict):
            raise ValueError('the look of %s has not been resolved (looks.resolved)' % look['mesh'])
    elif version >= since:
        raise ValueError('a generated %s of request version %d names its look by its donor ({mesh, measure})' % (kind, version))


def local_box(wall):
    """The box the wall's solid stands in, in its mesh's frame (its ends in from its tile edges: frac_wall.solid_wall;
    across, its look's outline: frac_wall.extent). A free-form wall's is the generator's (frac_wall.solid_box)."""
    if wall.get('free') == 1:
        # (the generator's own box of its solid: its outline with the trims, its ends as they reach, leaning ones too)
        return [float(v) for v in frac_wall.solid_box(wall)]
    R = frac_wall.shaped(wall)
    lo, hi = frac_wall.extent(R)
    solid = frac_wall.solid_wall(wall)
    return [solid['x0'], solid['x1'], lo, hi, R['bottom'], R['top']]


def world_box(box, matrix):
    """The world box [x0, x1, y0, y1, z0, z1] of the local box `box` under the 4 x 4 `matrix`."""
    corners = np.array([[x, y, z, 1.0] for x in box[0:2] for y in box[2:4] for z in box[4:6]]) @ np.asarray(matrix).T
    return [float(v) for k in range(3) for v in (corners[:, k].min(), corners[:, k].max())]


def wall_box(p, actor, location, rotation, generated):
    """The world box a generated copy stands in (its tiles are seeded and rebuilt over it): the generated wall's,
    or for 'relit' the donor's own box at the copy's pose (None: let the caller work it out as for any copy)."""
    kind = generated.get('kind')
    if kind not in MADE and kind not in PLAIN:
        return None
    comp = mesh_component(p, actor)
    if kind == 'shell':
        return world_box(made_shell.local_box(generated['shell']), piece_matrix(p, comp, location, rotation, kind))
    if kind == 'model':
        # (its box as the compiler found it from the captured asset; add_walls holds the mesh to it)
        return world_box(generated['build']['box'], piece_matrix(p, comp, location, rotation, kind))
    generated = looks.resolved(generated, p, p.name(actor))
    box = (local_box(generated['wall']) if kind == 'fracWall' else frac_slab.local_box(generated['slab']) if kind == 'fracSlab'
           else ground.local_box(generated['ground']))
    return world_box(box, piece_matrix(p, comp, location, rotation, kind))


def donor_scale(p, comp):
    """The scale the donor's placing draws its mesh at (its actor's DrawScale and DrawScale3D times its component's
    Scale and Scale3D), or None where that is 1."""
    actor = p.exports[comp - 1]['outer']
    a = [v * p.effective(actor, 'DrawScale', 1) for v in p.effective(actor, 'DrawScale3D', [1, 1, 1])]
    c = [v * p.effective(comp, 'Scale', 1) for v in p.effective(comp, 'Scale3D', [1, 1, 1])]
    scale = [x * y for x, y in zip(a, c)]
    return None if all(abs(v - 1.0) < 1e-4 for v in scale) else scale


def piece_matrix(p, comp, location, rotation, kind):
    """The copy's local-to-world matrix (lightmap_texels.world_matrix at its pose); a ground shape's or slab's on a
    scaled donor at scale 1, as unscale leaves its copy."""
    import lightmap_texels
    if kind not in UNSCALED or donor_scale(p, comp) is None:
        return lightmap_texels.world_matrix(p, comp, location, rotation)
    from export_math import multiply, transform
    actor = p.exports[comp - 1]['outer']
    am = transform(p.effective(actor, 'Location', [0, 0, 0]) if location is None else location,
                   p.effective(actor, 'Rotation', [0, 0, 0]) if rotation is None else rotation, [1.0, 1.0, 1.0])
    cm = transform(p.effective(comp, 'Translation', [0, 0, 0]), p.effective(comp, 'Rotation', [0, 0, 0]), [1.0, 1.0, 1.0])
    return np.array(multiply(am, cm), float)


def unscale(g, p, actor_old, actor_new, comp_old, comp_new):
    """A ground shape's or slab's copy of a scaled donor at scale 1: the clone actor's DrawScale and DrawScale3D and its
    component's Scale and Scale3D, those that aren't 1, set to 1 (in place, or added where only the archetype has
    them). Returns the names set."""
    import native_copy
    import native_lights
    walker = native_copy.Walker(p, g)
    done = []
    for old, new, single, vector in ((actor_old, actor_new, 'DrawScale', 'DrawScale3D'),
                                     (comp_old, comp_new, 'Scale', 'Scale3D')):
        data = bytearray(g.export_data(new))
        start = native_lights.props_start(p, old)
        before = bytes(data)
        if abs(float(p.effective(old, single, 1.0)) - 1.0) > 1e-6:
            data = native_lights.set_property(walker, g, data, start, single, 'FloatProperty', None,
                                              struct.pack('<f', 1.0))
            done.append(single)
        if any(abs(float(v) - 1.0) > 1e-6 for v in p.effective(old, vector, [1.0, 1.0, 1.0])):
            data = native_lights.set_property(walker, g, data, start, vector, 'StructProperty', 'Vector',
                                              struct.pack('<3f', 1.0, 1.0, 1.0))
            done.append(vector)
        if bytes(data) != before:
            g.relocate(new, bytes(data))
    return done


# a ground shape copied from a StaticMeshActor is made an XComLevelActor (its subclass): the game's mouse and 3D
# cursor never pick a StaticMeshActor (research/native/piece-flags.md), so the cursor went through a made block's top
# to the ground under it (F-130, EXP-78 run F)
RETYPED = {'StaticMeshActor': 'XComLevelActor'}


def retype_ground_copy(g, p, original, actor, comp):
    """A ground shape's copy of a StaticMeshActor made an XComLevelActor (RETYPED): its class and its mesh component's
    archetype (the class default's StaticMeshComponent0) set to XComLevelActor's, imported where the map has none. Its
    properties are all a StaticMeshActor's, which an XComLevelActor has too; the rest take the class's defaults, as
    the game's own XComLevelActors with no archetype do. Returns the class it took, or None (a donor of another class
    keeps it)."""
    new_class = RETYPED.get(p.cls(original))
    if new_class is None:
        return None
    package = g.find_import('Package', 'XComGame', 0)
    if package is None:
        # (the cooked maps hold XComGame as a package export: their XComGame class imports hang under it)
        found = [i for i in range(1, len(p.exports) + 1)
                 if p.cls(i) == 'Package' and p.name(i) == 'XComGame' and p.exports[i - 1]['outer'] == 0]
        if len(found) != 1:
            raise ValueError('the map has no XComGame package to import %s from' % new_class)
        package = found[0]
    cls = g.add_import('Core', 'Class', package, new_class)
    default = g.add_import('XComGame', new_class, package, 'Default__%s' % new_class)
    comp_arch = g.add_import('Engine', 'StaticMeshComponent', default, 'StaticMeshComponent0')
    g.entries[actor - 1].put('<i', 0, cls)
    g.entries[comp - 1].put('<i', 20, comp_arch)
    return new_class


def mesh_component(p, actor):
    """The actor's mesh component: its FracturedStaticMeshComponent, or a plain piece's StaticMeshComponent."""
    return p.own(actor, 'FracturedStaticMeshComponent') or p.own(actor, 'StaticMeshComponent')


def donor_component(p, actor, kind):
    """The component of the donor `actor` whose mesh a generated copy of `kind` takes or makes: a ground shape's or
    made shape's StaticMeshComponent, the others' FracturedStaticMeshComponent (0 where it saves none)."""
    return p.own(actor, 'StaticMeshComponent' if kind in PLAIN else 'FracturedStaticMeshComponent') or 0


def made_component(p, actor, generated):
    """The component a copy made from numbers (`generated`: its request) puts its mesh on (donor_component), or None
    for one that keeps its donor's mesh ('relit') or of no kind this module makes. It gets its own lighting in
    add_walls, so its donor's shadow map of the dominant light is not cloned (native_copy.made_shadow_maps)."""
    kind = generated.get('kind') if isinstance(generated, dict) else None
    if kind not in KINDS or kind == 'relit':
        return None
    return donor_component(p, actor, kind) or None


def check_ground_paint(p, comp, mesh, item):
    """Check the native holder after staging, before drawing in its vertex channels.

    Only the component's slot zero survives on this generated mesh. A material inherited solely
    from the donor mesh's section would disappear when that mesh is replaced.
    """
    import surface_paint
    look = item.get('generated', {}).get('ground', {}).get('look') or {}
    material = look.get('material', surface_paint.MATERIAL)
    expected = surface_paint.ROCK_MESH if material == surface_paint.ROCK else surface_paint.MESH
    if not mesh or p.name(mesh) != expected or item.get('materialSlots'):
        raise ValueError('Surface paint needs the original %s with no slot replacements.' % expected)
    materials = p.effective(comp, 'Materials')
    slots = p.refs(materials) if materials else []
    if not slots or slots[0] <= 0 or p.name(slots[0]) != material:
        raise ValueError('Surface paint needs %s in component slot 0.' % material)
    check_ground_material(p, slots[0], material)


def check_ground_material(p, mat, material=None):
    """The layered material that will actually be drawn after staging on either receiver."""
    import material_facts
    import material_programs
    import shader_cache
    import surface_paint
    material = material or surface_paint.MATERIAL
    if material == surface_paint.ROCK:
        import paint_tiles
        return paint_tiles.check_material(p, mat)
    if (not mat or mat <= 0 or material not in surface_paint.MATERIALS or p.name(mat) != material
            or p.cls(mat) != 'MaterialInstanceConstant'):
        raise ValueError('Surface paint needs the original %s instance.' % material)
    how, base, switches, owner = material_programs.shader_key(p, mat)
    if (how != 'root' or switches or shader_cache.guid_text(base) != surface_paint.BASE_ID
            or p.name(owner) != surface_paint.ROOT or p.own(mat, 'Parent') != owner):
        raise ValueError('Surface paint needs the tested %s shader without switches.' % surface_paint.ROOT)
    textures = surface_paint.TEXTURES
    if material == surface_paint.ELEVATION:
        textures = dict(textures, Botom_Diffuse='EarthElevation.Textures.EarthElevation_DIF')
    if material_facts.parameters(p, mat)['textures'] != textures:
        raise ValueError('Surface paint needs the original GroundForest textures in the destination.')
    physical = p.own(mat, 'PhysMaterial')
    if not physical or p.name(physical) != 'PhysicalMaterials.PM_Grass':
        raise ValueError('Surface paint needs the original GroundForest grass physical material.')


# ---------------------------------------------------------------------------------------------------- columns
def columns(frag_boxes, grid, held=()):
    """The fragment columns of a wall whose fragments have the world boxes `frag_boxes` ([x0, x1, y0, y1, z0, z1]),
    by F0's rule on the game's tile grid (grid: native_copy.level_grid's; the tiles counted from its corner tx, ty,
    tz): [dict(box, frags: [(fragment, minZ)] lowest first)], along the wall then up. The fragments `held` (a made
    wall's posts, the holding floors plan's L1) are listed in none: the battle takes a fragment's health only through
    its columns; a column that would list nothing else is none."""
    lo = [min(b[2 * k] for b in frag_boxes) for k in range(3)]
    hi = [max(b[2 * k + 1] for b in frag_boxes) for k in range(3)]
    along = 0 if hi[0] - lo[0] >= hi[1] - lo[1] else 1
    across = 1 - along
    corner = (grid['tx'], grid['ty'])[along]
    first = int(np.floor((lo[along] - corner) / TILE + 1e-6))
    last = int(np.ceil((hi[along] - corner) / TILE - 1e-6))
    zfirst = int(np.floor((lo[2] - grid['tz']) / STOREY + 1e-6))
    zlast = int(np.ceil((hi[2] - grid['tz']) / STOREY - 1e-6))
    out = []
    for i in range(first, last):
        a0, a1 = max(corner + TILE * i, lo[along]), min(corner + TILE * (i + 1), hi[along])
        if a1 - a0 < 1e-3:
            continue
        for s in range(zfirst, zlast):
            z0, z1 = grid['tz'] + STOREY * s, grid['tz'] + STOREY * (s + 1)
            probe = [0.0] * 6
            probe[2 * along:2 * along + 2] = [a0, a1]
            probe[2 * across:2 * across + 2] = [lo[across], hi[across]]
            probe[4:6] = [z0, z1]
            listed = [f for f, b in enumerate(frag_boxes) if f not in held
                      and all(min(b[2 * k + 1], probe[2 * k + 1]) - max(b[2 * k], probe[2 * k]) > 0 for k in range(3))]
            if not listed:
                continue
            box = list(probe)
            box[2 * across] = min(frag_boxes[f][2 * across] for f in listed)
            box[2 * across + 1] = max(frag_boxes[f][2 * across + 1] for f in listed)
            frags = sorted(((f, frag_boxes[f][4]) for f in listed), key=lambda x: (x[1], x[0]))
            out.append(dict(box=box, frags=frags))
    return out


def turned(matrix):
    """Whether a made wall standing by the 4 x 4 `matrix` is turned about the vertical off the quarter turns: upright
    (its own z the world's), its own x along neither world axis. Its columns are then made along its own line
    (turned_columns); a wall on a quarter turn, or tilted, keeps F0's rule on the world's axes (columns)."""
    m = np.asarray(matrix, float)
    x, z = m[:3, 0], m[:3, 2]
    upright = abs(z[0]) <= 1e-9 * abs(z[2]) and abs(z[1]) <= 1e-9 * abs(z[2])
    return bool(upright and min(abs(x[0]), abs(x[1])) > 1e-9 * np.linalg.norm(x))


def turned_columns(local_boxes, matrix, grid, held=()):
    """The fragment columns of a made wall turned off the quarter turns (turned), F0's rule in the wall's own frame
    (F-145): its fragments have the boxes `local_boxes` in its mesh's frame (frac_wall.build's) and stand by the 4 x 4
    `matrix`. A column is a tile along the wall's own line, counted from its fragments' lowest corner along it less one
    unit (a piece's own grid, as slab_columns counts one), by a storey of the level's grid (grid: native_copy.level_grid's
    tz) up; it lists the fragments whose box overlaps its stretch along the wall and whose world heights overlap the
    storey, each with its world MinZ, lowest first; its box is the world box round its stretch (cut to the wall's ends)
    across the listed fragments' reach, at the storey's heights. Columns on the world's axes (columns) would each list
    fragments from much of a slanting wall's length, with a box reaching places none of them stand, so a blast near
    the box broke fragments far from it. [dict(box, frags)], along the wall then up, as columns gives; the fragments
    `held` listed in none, as columns has them."""
    m = np.asarray(matrix, float)
    world = [world_box(b, m) for b in local_boxes]
    lo, hi = min(b[0] for b in local_boxes), max(b[1] for b in local_boxes)
    anchor = lo - 1.0
    count = max(1, int(np.ceil((hi - anchor) / TILE - 1e-6)))
    zfirst = int(np.floor((min(w[4] for w in world) - grid['tz']) / STOREY + 1e-6))
    zlast = int(np.ceil((max(w[5] for w in world) - grid['tz']) / STOREY - 1e-6))
    out = []
    for i in range(count):
        a0, a1 = max(anchor + TILE * i, lo), min(anchor + TILE * (i + 1), hi)
        if a1 - a0 < 1e-3:
            continue
        for s in range(zfirst, zlast):
            z0, z1 = grid['tz'] + STOREY * s, grid['tz'] + STOREY * (s + 1)
            listed = [f for f, (b, w) in enumerate(zip(local_boxes, world)) if f not in held
                      and min(b[1], a1) - max(b[0], a0) > 0 and min(w[5], z1) - max(w[4], z0) > 0]
            if not listed:
                continue
            across = [min(local_boxes[f][2] for f in listed), max(local_boxes[f][3] for f in listed)]
            box = world_box([a0, a1] + across + [0.0, 0.0], m)
            box[4:6] = [z0, z1]
            frags = sorted(((f, world[f][4]) for f in listed), key=lambda x: (x[1], x[0]))
            out.append(dict(box=box, frags=frags))
    return out


def slab_columns(frag_boxes):
    """The fragment columns of a slab whose fragments have the world boxes `frag_boxes`, by the slabs' rule (custom
    geometry plan, M5; research/evidence/slab-audit.py rule_columns, 97% of the game's roof columns): cells of 96 x 96 x
    192 counted from the slab's lowest corner less one unit; a column for every cell its box reaches, empty ones
    included, in x, then y, then up; it lists the fragments whose box meets the cell (touching counts, as UE3's
    FBox::Intersect), each with its lowest corner's height, lowest first; its box the cell cut across to the listed
    fragments' boxes (the cell's whole height; an empty column the whole cell)."""
    lo = [min(b[2 * k] for b in frag_boxes) for k in range(3)]
    hi = [max(b[2 * k + 1] for b in frag_boxes) for k in range(3)]
    step = (TILE, TILE, STOREY)
    anchor = [v - 1.0 for v in lo]
    n = [max(1, int(np.ceil((hi[k] - anchor[k]) / step[k] - 1e-6))) for k in range(3)]
    out = []
    for i in range(n[0]):
        for j in range(n[1]):
            for s in range(n[2]):
                cell = [anchor[0] + step[0] * i, anchor[0] + step[0] * (i + 1), anchor[1] + step[1] * j,
                        anchor[1] + step[1] * (j + 1), anchor[2] + step[2] * s, anchor[2] + step[2] * (s + 1)]
                listed = [f for f, b in enumerate(frag_boxes)
                          if all(min(b[2 * q + 1], cell[2 * q + 1]) - max(b[2 * q], cell[2 * q]) >= 0 for q in range(3))]
                box = list(cell)
                for k in range(2):
                    if listed:
                        box[2 * k] = max(cell[2 * k], min(frag_boxes[f][2 * k] for f in listed))
                        box[2 * k + 1] = min(cell[2 * k + 1], max(frag_boxes[f][2 * k + 1] for f in listed))
                frags = sorted(((f, frag_boxes[f][4]) for f in listed), key=lambda x: (x[1], x[0]))
                out.append(dict(box=box, frags=frags))
    return out


def made_columns(slab, frag_boxes, local_boxes, matrix, grid, held=()):
    """The fragment columns of a made wall or slab (`slab`) whose fragments have the world boxes `frag_boxes` and the
    boxes `local_boxes` in its mesh's frame, standing by the 4 x 4 `matrix`: a slab's by the slabs' rule
    (slab_columns), a wall turned off the quarter turns by F0's in its own frame (turned_columns), any other wall's by
    F0's on the world's axes (columns, on the level's grid `grid`); a wall's posts' fragments (`held`) in none."""
    if slab:
        return slab_columns(frag_boxes)
    if turned(matrix):
        return turned_columns(local_boxes, matrix, grid, held)
    return columns(frag_boxes, grid, held)


def _tag(g, name, kind, size, struct_name=None):
    out = struct.pack('<iiiiii', g.name(name), 0, g.name(kind), 0, size, 0)
    return out + (struct.pack('<ii', g.name(struct_name), 0) if struct_name else b'')


def _none(g):
    return struct.pack('<ii', g.name('None'), 0)


def column_element(g, walker, template, column):
    """A FragmentColumns element from the struct bytes `template` (one of the donor's columns): its Bounds and
    FragCache set to `column`'s, its DestructibleCache and FracActorCache emptied."""
    import native_copy
    b = bytearray(template)
    bounds = native_copy.find_prop(walker, b, 0, len(b), 'Bounds[0]')
    box = column['box']
    struct.pack_into('<6fB', b, bounds[2], box[0], box[2], box[4], box[1], box[3], box[5], 1)
    entries = [_tag(g, 'FragIndex', 'IntProperty', 4) + struct.pack('<i', f)
               + _tag(g, 'MinZ', 'FloatProperty', 4) + struct.pack('<f', z) + _none(g) for f, z in column['frags']]
    b = native_copy.with_array(g, b, (0, len(b)), native_copy.find_prop(walker, b, 0, len(b), 'FragCache[0]'),
                               'FragCache', entries)
    for name in ('DestructibleCache', 'FracActorCache'):
        field = native_copy.find_prop(walker, b, 0, len(b), name + '[0]')
        if field is not None:
            b = native_copy.with_array(g, b, (0, len(b)), field, name, [])
    return bytes(b)


# ---------------------------------------------------------------------------------------------------- the component
class GrownObjects:
    """What native_fields' readers ask of a package, for a component's bytes in the numbering of the map being grown
    (package_grow.Grower `g`): its licensee, and that a reference names one of its objects, the ones added included."""

    def __init__(self, g):
        self.g = g
        self.header = dict(lic=g.h['lic'])

    def name(self, index):
        if not -len(self.g.imports) <= index <= len(self.g.entries):
            raise FormatError('Invalid object reference %d' % index)
        return index


def lod0(data, at, objects):
    """LOD 0's lighting record of a mesh component whose native data is data[at:] (native_fields.mesh_lods, the one
    reader of it: each count is held to the bytes, each reference to `objects`' objects, each value given with its
    place in `data`). `objects` is the package whose numbering the bytes are in: a viewer Package for its own data, or
    GrownObjects for the map being grown. A component with no LOD record, or one that does not read, is a ValueError."""
    lods = native_fields.mesh_lods(Reader(data, at), objects)['lods']
    if not lods:
        raise ValueError('a component with no LOD record')
    return lods[0]


def _lod_colours(data, at, objects):
    """Where LOD 0's painted vertex colours lie in a mesh component's native data data[at:] (lod0's record): (the
    flag's offset, the end of the colour array)."""
    lod = lod0(data, at, objects)
    if lod['lightmap']['type'] == 1:
        raise ValueError('a vertex-lit component (lightmap type 1) can\'t take a generated mesh')
    return lod['overrideVertexColorsOffset'], lod['overrideVertexColorsEnd']


def wood_vertices(p, comp, lod):
    """Vertices of a made slab where red blends in charred wood (F-991). Both the masked and unmasked
    materials bind the charred texture as Diffuse_Mod. Other slots can use red for a different blend."""
    slots = set()
    for slot, mat in enumerate(p.refs(p.effective(comp, 'Materials'))):
        if mat <= 0:
            continue
        for row in p.structs(p.own(mat, 'TextureParameterValues')):
            if row.get(('ParameterName', 0), {}).get('value') == 'Diffuse_Mod':
                tex = row.get(('ParameterValue', 0), {}).get('value')
                if tex and p.name(tex) == 'TexLibrary_Floor.Textures.WoodFloorA_Charred_DIF':
                    slots.add(slot)
    return {v for s in lod['sections'] if s['slot'] in slots
            for v in lod['indices'][1][s['first']:s['first'] + 3 * s['triangles']]}


def clean_wood(colours, vertices):
    """Use the intact boards in both the mesh and the component override. BGRA stores red third.
    Keep the separate damage mask and all other channels as painted."""
    for v in vertices:
        c = colours[v]
        colours[v] = c[:2] + b'\xff' + c[3:]


def painted(donor, built, faces=None):
    """One painted colour for each vertex of the generated mesh: the donor's override at its nearest vertex of the
    same slot (`donor`: dict(positions, colours, slots), the donor mesh's and its component's; with a measured look's
    `frame`, in_frame first puts both in the wall's frame). A wall whose face shows the look's other side (its
    `sides`: wall_profile.sided) takes that half's paint from the mirrored place on the side it shows (copied_halves).
    A face that shows a side of another look (`faces`, wall_faces.face_inputs': {face: dict(f, paint)}) takes its
    paint from that look's donor (`paint`, in its own frame; mirrored where it shows that look's other side), its
    slots counted from its `offset`; where that donor paints none, the colour its look's recipe gives a face. A
    `donor` of None (the wall's own donor paints none) leaves the wall's own vertices their mesh's colours."""
    lod = built['mesh']['lods'][0]
    pos = np.array(lod['positions'], float)
    slot_of = np.zeros(len(pos), int)
    for s in lod['sections']:
        for v in set(lod['indices'][1][s['first']:s['first'] + 3 * s['triangles']]):
            slot_of[v] = s['slot']
    out = list(lod['colours']) if donor is None else [None] * len(pos)
    own = np.ones(len(pos), bool)
    for X, face in (faces or {}).items():
        f = face['f']
        mine = (slot_of >= f['offset']) & (slot_of < f['offset'] + f['sections'])
        own &= ~mine
        if not mine.any():
            continue
        if face['paint'] is None:
            colour = bytes.fromhex((f.get('colours') or {}).get('outside', 'fffffeff'))
            for k in np.flatnonzero(mine):
                out[k] = colour
            continue
        # (a face's trims of another look: wall_profile.faced's '<face>.trims', its face in `face`)
        F = f.get('face', X)
        _nearest(face['paint'], pos, slot_of - f['offset'], np.flatnonzero(mine), out, built.get('whole'),
                 {F: f['side']} if f['side'] != F else None, f.get('frame'))
    if donor is not None:
        _nearest(donor, pos, slot_of, np.flatnonzero(own), out, built.get('whole'), built.get('sides'), donor.get('frame'))
    clean_wood(out, built.get('cleanWood', ()))
    return out


def _nearest(donor, pos, slot_of, which, out, whole, sides, frame):
    """painted's reading: each made vertex of `which` given the donor's colour at its nearest vertex of the same slot,
    the copied halves of `sides` mirrored first (copied_halves) and both put in the wall's frame by the donor's
    `frame` (in_frame)."""
    dpos, dslot = donor['positions'], donor['slots']
    span = None
    if sides:
        span = made_span(pos, whole)
        pos = copied_halves(pos, sides, whole)
    if frame:
        dpos, pos = in_frame(dpos, pos, frame, whole, span)
    for slot in np.unique(slot_of[which]):
        rows = which[slot_of[which] == slot]
        cand = np.flatnonzero(dslot == slot)
        if not len(cand):
            cand = np.arange(len(dpos))
        closest = _closest(dpos[cand], pos[rows])
        for k, j in zip(rows, cand[closest]):
            out[k] = donor['colours'][j]


def _closest(source, points):
    """Indices of nearest vertices. The first vertex in donor order wins
    a tie, including coincident vertices with different painted colours.
    """
    result = np.empty(len(points), dtype=np.intp)
    unresolved = np.arange(len(points))
    if len(source) * len(points) > 32768 and len(source) > 1 and np.isfinite(source).all() and np.isfinite(points).all():
        from scipy.spatial import cKDTree
        unique, first = np.unique(source, axis=0, return_index=True)
        if len(unique) == 1:
            return np.full(len(points), first[0], np.intp)
        distance, nearest = cKDTree(unique).query(points, k=2)
        clear = distance[:, 1] > distance[:, 0] * (1 + 1e-12) + 1e-12
        result[clear] = first[nearest[clear, 0]]
        unresolved = np.flatnonzero(~clear)
    step = max(1, 65536 // max(1, len(source)))
    for start in range(0, len(unresolved), step):
        ids = unresolved[start:start + step]
        squared = (source - points[ids, None, :]) ** 2
        result[ids] = squared.sum(2).argmin(1)
    return result


def made_span(p, whole=None):
    """(the made wall's first x, its last) in the frame of its positions `p`: theirs, or a piece cut from a longer
    wall's whole one (made_split: `whole` [where it starts, the wall's length, ...])."""
    if whole:
        return -float(whole[0]), float(whole[1]) - float(whole[0])
    return float(p[:, 0].min()), float(p[:, 0].max())


def copied_halves(pos, sides, whole=None):
    """The made wall's positions `pos` with each vertex on a face showing the look's other side (`sides`, the wall's:
    wall_profile.shown_sides) put where its paint is read: across the centre line (y turned) and along the wall end for
    end (x mirrored about the middle of the wall, or of the whole wall for a piece of one: made_span), so a copied face
    takes the paint of the side it shows at the place that shows the same thing from that side."""
    shown = frac_wall.wall_profile.own_sides(sides)
    p = np.array(pos, float)
    copied = np.zeros(len(p), bool)
    if shown['A'] != 'A':
        copied |= p[:, 1] > 1e-6
    if shown['B'] != 'B':
        copied |= p[:, 1] < -1e-6
    if not copied.any():
        return p
    lo, hi = made_span(np.array(pos, float), whole)
    p[copied, 0] = lo + hi - p[copied, 0]
    p[copied, 1] = -p[copied, 1]
    return p


def in_frame(dpos, pos, frame, whole=None, span=None):
    """(donor positions, made positions) for painting a measured look's wall (custom geometry plan, M4): the donor's
    turned along x, centred across and moved down as its measurer had them (wall_measure's `frame`: turned, centre,
    lowered (a donor over its pivot), its x range),
    and each made vertex's x put on the donor's length (the made wall's ends made_span's, or `span` where its positions
    were moved first: copied_halves): by its distance from the made wall's nearer end, from the
    donor's same end, up to half the donor's length; past that to and fro over its middle half, so a longer wall
    repeats its donor's paint and keeps the ends' paint at its ends. A piece cut from a longer wall (made_split:
    `whole` [where it starts, the wall's length]) is put on it as part of the whole wall: no end's paint at a cut."""
    d = np.array(dpos, float)
    if frame.get('turned'):
        d = np.c_[d[:, 1], -d[:, 0], d[:, 2]]
    d[:, 1] -= float(frame.get('centre', 0.0))
    if frame.get('lowered'):
        d[:, 2] -= float(frame['lowered'])         # (a donor over its pivot: the made wall stands that much lower)
    p = np.array(pos, float)
    dlo, dhi = (float(v) for v in frame.get('x', (d[:, 0].min(), d[:, 0].max())))
    half = max((dhi - dlo) / 2, 1e-6)
    mlo, mhi = span or made_span(p, whole)
    a, b = p[:, 0] - mlo, mhi - p[:, 0]

    def fold(t):
        q = half / 2
        u = np.mod(t - half, 2 * q)
        return np.where(t <= half, t, np.where(u < q, half - u, q + (u - q)))
    p[:, 0] = np.where(a <= b, dlo + fold(a), dhi - fold(b))
    return d, p


def donor_paint(p, comp, mesh_dict):
    """The donor component's painted colours with the donor mesh's vertices and their slots, or None when it paints
    none."""
    e = p.exports[comp - 1]
    data = p.data[e['off']:e['off'] + e['size']]
    flag, end = _lod_colours(data, p.properties(comp)[1] - e['off'], p)
    if not data[flag]:
        return None
    stride, n = struct.unpack_from('<2I', data, flag + 1)
    if not n:
        return None
    raw = data[flag + 17:end]
    colours = [bytes(raw[4 * k:4 * k + 4]) for k in range(n)]
    lod = mesh_dict['lods'][0]
    slots = np.zeros(len(lod['positions']), int)
    for s in lod['sections']:
        for v in set(lod['indices'][1][s['first']:s['first'] + 3 * s['triangles']]):
            slots[v] = s['slot']
    if len(colours) < len(lod['positions']):
        return None
    return dict(positions=np.array(lod['positions'], float), colours=colours, slots=slots)


def lightmap_offsets(data, at, objects):
    """Where LOD 0's texture lightmap lies in a mesh component's native data data[at:] (lod0's record): dict(slots
    [(texture offset, scale offset)] for its three slots, scale, bias (the offsets of its coordinate scale and bias)),
    or None for a component whose LOD 0 has no texture lightmap."""
    lm = lod0(data, at, objects)['lightmap']
    if lm['type'] != 2:
        return None
    return dict(slots=[(s['textureOffset'], s['scaleOffset']) for s in lm['slots']],
                scale=lm['coordinateScaleOffset'], bias=lm['coordinateBiasOffset'])


def own_light(g, p, comp, rect):
    """A made piece's lightmap of its own in a baked Build (smaller built maps plan, F-151): for each slot of the
    donor component `comp`'s LOD 0 lightmap that has a texture, a blank texture of the rectangle `rect` (w, h) with
    its one-texel ring, each side a power of two (lightmap_textures.blank_texture), which the relight fills. Before,
    the rectangle went in a clone of the donor's whole atlas. dict(kind 'rect', rect, textures [one for each slot, 0
    where the donor has none], size (width, height) of the textures): set_light puts the rectangle one texel in from
    their corner. None for a donor with no texture lightmap at LOD 0."""
    import lightmap_fields
    import lightmap_textures
    lods = lightmap_fields.component_fields(p, comp)['lods']
    lm = lods[0]['lightmap'] if lods else {}
    if lm.get('type') != 2 or not any(s['index'] > 0 for s in lm['slots']):
        return None
    w = lightmap_textures.power_of_two(rect[0] + 2, lightmap_textures.SMALLEST['PF_DXT1'])
    h = lightmap_textures.power_of_two(rect[1] + 2, lightmap_textures.SMALLEST['PF_DXT1'])
    textures = [lightmap_textures.blank_texture(g, p, s['index'], w, h) if s['index'] > 0 else 0 for s in lm['slots']]
    return dict(kind='rect', rect=tuple(rect), textures=textures, size=(w, h))


def own_shadow_size(rect):
    """The size of a made piece's shadow map of its own (shadow_map_export, blank): its lightmap rectangle `rect`
    with a texel's ring, each side a power of two and at least the game's smallest."""
    import lightmap_textures
    return tuple(lightmap_textures.power_of_two(v + 2, lightmap_textures.SMALLEST['PF_G8']) for v in rect)


def set_light(data, at, light, objects):
    """`data` with LOD 0's texture lightmap set as `light` says: dict(kind 'rect', rect (w, h), textures, size (w, h))
    points its slots at the textures (own_light's) and puts the rectangle (w by h texels) one texel in from their
    corner; dict(kind 'even', textures [3], scales [3 x 3], bias (u, v)) points every vertex at one texel of those
    textures. `objects`: lod0's."""
    if not light:
        return data
    o = lightmap_offsets(data, at, objects)
    if o is None:
        return data
    data = bytearray(data)
    if light['kind'] == 'rect':
        (w, h), (tw, th) = light['rect'], light['size']
        for (tex, _), index in zip(o['slots'], light['textures']):
            if index > 0:
                struct.pack_into('<i', data, tex, index)
        struct.pack_into('<2f', data, o['scale'], w / tw, h / th)
        struct.pack_into('<2f', data, o['bias'], 1 / tw, 1 / th)
    else:
        for (tex, scale), index, value in zip(o['slots'], light['textures'], light['scales']):
            struct.pack_into('<i', data, tex, index)
            struct.pack_into('<3f', data, scale, *value)
        struct.pack_into('<2f', data, o['scale'], 0.0, 0.0)
        struct.pack_into('<2f', data, o['bias'], *light['bias'])
    return bytes(data)


def fit_rect(rect, atlas):
    """A made piece's lightmap rectangle (w, h) as it goes in an atlas (w, h): as it is where it fits, else scaled down
    to fit, both sides by the same factor (a lower density: the plain asphalt look's donor, a street block beyond the
    play area, has a 32-texel atlas, smaller than a block's rectangle at the recipe's density)."""
    w, h = rect
    if not atlas:
        return (w, h)
    aw, ah = atlas
    if w <= aw and h <= ah:
        return (w, h)
    f = min(aw / w, ah / h)
    return (max(1, min(aw, int(w * f))), max(1, min(ah, int(h * f))))


def atlas_size(p, comp):
    """(width, height) of the atlas a component's LOD-0 texture lightmap is in, or None."""
    import lightmap_fields
    lods = lightmap_fields.component_fields(p, comp)['lods']
    if not lods or lods[0]['lightmap'].get('type') != 2:
        return None
    tex = lods[0]['lightmap']['slots'][0]['index']
    return (int(p.own(tex, 'SizeX')), int(p.own(tex, 'SizeY'))) if tex > 0 else None


def even_light(p, box, skip=(), near=1500.0):
    """An even light for a made wall standing in the world box `box` in a Build without baking (D9): dict(kind
    'even', textures, scales, bias, piece) from the lightmap of the map's lit piece nearest the box (a level actor's
    mesh component with a texture lightmap, within `near` of it; not one of `skip`'s actors): its texel whose light
    (what a flat surface gets: colour times its summed directional values) is nearest the median of its lit texels.
    None when no piece is near."""
    import lightmap_encode as codec
    import lightmap_fields
    import native_copy
    from lightmap_textures import top_mip_rect
    centre = np.array([(box[0] + box[1]) / 2, (box[2] + box[3]) / 2, (box[4] + box[5]) / 2])
    if not hasattr(p, '_even_sources'):
        p._even_sources = {}
        p._even_samples = {}
    excluded = frozenset(skip)
    if excluded not in p._even_sources:
        actors = [a for a in native_copy.level_actors(p) if a not in excluded]
        locations = np.array([native_copy.placed_pose(p, actor)[0] for actor in actors], float).reshape(-1, 3)
        p._even_sources[excluded] = actors, locations
    actors, positions = p._even_sources[excluded]
    delta = positions - centre
    # Restrict the search first, then use the original distance (including
    # actor number as tie breaker) on the remaining positions.
    possible = np.flatnonzero((abs(delta) <= near).all(1))
    found = [(float(np.linalg.norm(delta[i])), actors[i]) for i in possible]
    for distance, actor in sorted(found):
        if distance > near:
            break
        if actor in p._even_samples:
            return p._even_samples[actor]
        for ci in p.children.get(actor, []):
            if not p.cls(ci).endswith('StaticMeshComponent'):
                continue
            try:
                lods = lightmap_fields.component_fields(p, ci)['lods']
            except Exception:       # a component the reader doesn't take: the next
                continue
            if not lods or lods[0]['lightmap'].get('type') != 2:
                continue
            lm = lods[0]['lightmap']
            nac, dmc = lm['slots'][0]['index'], lm['slots'][1]['index']
            if nac <= 0 or dmc <= 0:
                continue
            w, h = int(p.own(nac, 'SizeX')), int(p.own(nac, 'SizeY'))
            x0, y0 = int(np.floor(lm['coordinateBias'][0] * w + 1e-6)), int(np.floor(lm['coordinateBias'][1] * h + 1e-6))
            x1 = int(np.ceil((lm['coordinateBias'][0] + lm['coordinateScale'][0]) * w - 1e-6))
            y1 = int(np.ceil((lm['coordinateBias'][1] + lm['coordinateScale'][1]) * h - 1e-6))
            try:
                a, b = top_mip_rect(p, nac, x0, y0, x1, y1), top_mip_rect(p, dmc, x0, y0, x1, y1)
            except Exception:       # mips the reader can't reach: the next piece
                continue
            if not a.size or a.shape != b.shape:
                continue
            colour, directional = codec.decode(a, b, lm['slots'][1]['scale'])
            flat = (colour * directional.sum(-1, keepdims=True)).mean(-1)
            lit = flat > 1e-3
            if lit.sum() < 4:
                continue
            median = float(np.median(flat[lit]))
            ty, tx = np.unravel_index(int(np.argmin(np.where(lit, np.abs(flat - median), np.inf))), flat.shape)
            p._even_samples[actor] = dict(
                kind='even', textures=[s['index'] for s in lm['slots']], scales=[s['scale'] for s in lm['slots']],
                bias=((x0 + tx + 0.5) / w, (y0 + ty + 0.5) / h), piece=p.name(ci), light=median,
                texel=(int(tx), int(ty), int(flat.shape[1]), int(flat.shape[0])))
            return p._even_samples[actor]
    return None


def dominant_shadow(p):
    """dict(guid (16 bytes), source (a ShadowMap2D of it, shadowmaps.shadow_maps' dict, on a 1,024-texel square
    where the map has one, else its largest)) for the map's dominant light, or None for a map without one."""
    import native_copy
    import shadowmaps
    guid = native_copy.dominant_guid(p)
    if guid is None:
        return None
    lights = {g: l for g, l in shadowmaps.dominant_lights(p).items() if g == guid.hex()}
    best = None
    for _, _, sm, _ in shadowmaps.dominant_receivers(p, lights):
        size = (p.own(sm['texture'], 'SizeX'), p.own(sm['texture'], 'SizeY'))
        if size == (1024, 1024):
            return dict(guid=guid, source=sm)
        if best is None or size[0] * size[1] > best[1]:
            best = (sm, size[0] * size[1])
    return dict(guid=guid, source=best[0] if best else None)


def piece_shadow(p, piece, guid, light):
    """The shadow map of the dominant light `guid` on component `piece` (the even light's piece), at the texel the
    even light `light` took (the same place in its rectangle: the maps' shadow maps share their lightmap's layout), as
    a dict(source, scale (0, 0), bias), or None where it has none."""
    import shadowmaps
    ci = p.by_name[piece]
    maps = [sm for sm in shadowmaps.shadow_maps(p, ci) if sm['guid'] == guid.hex() and not sm['factor']]
    if not maps or not light.get('texel'):
        return None
    sm = maps[0]
    w, h = p.own(sm['texture'], 'SizeX'), p.own(sm['texture'], 'SizeY')
    tx, ty, rw, rh = light['texel']
    sx, sy = sm['scale'][0] * w, sm['scale'][1] * h
    x0, y0 = int(np.floor(sm['bias'][0] * w + 1e-6)), int(np.floor(sm['bias'][1] * h + 1e-6))
    x = x0 + min(int(sx) - 1, int((tx + 0.5) / rw * sx)) if sx >= 1 else x0
    y = y0 + min(int(sy) - 1, int((ty + 0.5) / rh * sy)) if sy >= 1 else y0
    return dict(source=sm, scale=(0.0, 0.0), bias=((x + 0.5) / w, (y + 0.5) / h))


def shadow_map_export(g, p, walker, component, shadow):
    """A new ShadowMap2D under `component` (an export index of the grown map) for the dominant light: a clone of
    `shadow['source']` (shadowmaps' dict) with its coordinate scale and bias `shadow`'s, and its texture one of its
    own (`shadow['clone']` true: the relight writes it), blank of `shadow['size']` (lightmap_textures.blank_texture,
    of the source's class and format), or the source's (false). Returns its index."""
    import lightmap_textures
    import native_copy
    src = shadow['source']['export']
    texture = shadow['source']['texture']
    if shadow.get('clone'):
        texture = (lightmap_textures.blank_texture(g, p, texture, *shadow['size']) if shadow.get('size')
                   else lightmap_textures.clone_texture(g, p, texture))
    e = p.exports[src - 1]
    data = bytearray(p.data[e['off']:e['off'] + e['size']])
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    at = walker.value(bytes(data), start, len(data), 'Texture[0]')
    if at is None:
        raise ValueError('%s saves no texture' % p.name(src))
    struct.pack_into('<i', data, at, texture)
    data = native_copy.set_struct(walker, g, data, start, 'CoordinateScale', 'Vector2D', '<2f', shadow['scale'])
    data = native_copy.set_struct(walker, g, data, start, 'CoordinateBias', 'Vector2D', '<2f', shadow['bias'])
    g.fresh_net_index(src, data, at=start - 4)
    new = g.add_export(src, bytes(data))
    g.entries[new - 1].put('<i', 8, component)
    return new


def irrelevant(walker, g, data, start, guid, listed):
    """`data` (a component's bytes, tagged properties from `start`) with the light `guid` (16 bytes) on its
    IrrelevantLights (`listed` true) or off it."""
    import native_lights
    raw = walker.value(bytes(data), start, len(data), 'IrrelevantLights[0]')
    guids = []
    if raw is not None:
        n = struct.unpack_from('<i', data, raw)[0]
        guids = [bytes(data[raw + 4 + 16 * k:raw + 20 + 16 * k]) for k in range(n)]
    kept = [x for x in guids if x != guid] + ([guid] if listed else [])
    if kept == guids:
        return data
    return native_lights.set_property(walker, g, data, start, 'IrrelevantLights', 'ArrayProperty', None,
                                      struct.pack('<i', len(kept)) + b''.join(kept))


def set_shadow_refs(data, at, objects, drop=(), add=None):
    """`data` (a component's bytes, its native data from `at`) with LOD 0's ShadowMaps written again: the exports of
    `drop` taken out (the donor's maps of the dominant light that were not cloned: native_copy.made_shadow_maps), the
    shadow map export `add` (one of `objects`' objects: lod0's) added at its end. The others keep their order."""
    if add is not None:
        objects.name(add)
    maps = lod0(data, at, objects)['shadowMaps']
    refs = [r for r in maps['refs'] if r not in set(drop)] + ([add] if add is not None else [])
    count, end = maps['at'], maps['at'] + 4 + 4 * len(maps['refs'])
    return data[:count] + struct.pack('<i', len(refs)) + b''.join(struct.pack('<i', r) for r in refs) + data[end:]


def shadow_record(p, shadow, sm):
    """What the Build's record says of a made piece's shadow map of the dominant light (add_walls' `shadow` and the
    `sm` it was made from): its export, whether its texture is its own (a clone the relight fills), the map it was
    cloned from, whether the light is listed irrelevant instead, and the donor's maps left out (follow-ups item 2.2:
    named where there were any). None for a map without a dominant light."""
    if shadow is None:
        return None
    out = dict(export=shadow['export'], own=bool(sm and sm.get('clone')), source=sm['source']['path'] if sm else None,
               irrelevant=shadow['export'] is None)
    if shadow.get('uncloned'):
        out['donorMapsLeftOut'] = [p.name(i).split('.')[-1] for i in shadow['uncloned']]
    return out


def component_data(g, walker, p, old, new, mesh_index, built, paint, matrix, light=None, shadow=None, plain=False,
                   gone=(), faces=None):
    """The clone component's bytes with the generated mesh: StaticMesh, FragmentBoundsMinZ and MaxZ,
    NumResourceIndices, LOD 0's painted colours one for each new vertex (or none, when the donor paints none and so
    does every donor of a face of another look, `faces`: painted), and
    its texture lightmap as `light` says (set_light); `shadow` dict(guid, export (a ShadowMap2D made for it, or None),
    uncloned (the donor's maps of that light, not cloned: native_copy.made_shadow_maps)) gives it that shadow map
    alone for the dominant light and takes the light off its IrrelevantLights, or with no export lists it there and
    gives it none of that light (follow-ups item 2.2: the donor's map is laid out for the donor's mesh). `gone`: the
    fragments its blasts knock out (made_blasts.hidden), saved as the game's maps save painted-out fragments:
    EditorPaintedVisibleFragments and DestroyedChunks."""
    e = p.exports[old - 1]
    start = legacy_props.props_start(p.data, e, p.names) - e['off']
    data = bytearray(g.export_data(new))
    lod = built['mesh']['lods'][0]
    pos = np.array(lod['positions'], float)
    wz = (np.c_[pos, np.ones(len(pos))] @ np.asarray(matrix).T)[:, 2]
    fields = (('StaticMesh', 'ObjectProperty', '<i', mesh_index),) if plain else (
        ('StaticMesh', 'ObjectProperty', '<i', mesh_index),
        ('FragmentBoundsMinZ', 'FloatProperty', '<f', float(wz.min())),
        ('FragmentBoundsMaxZ', 'FloatProperty', '<f', float(wz.max())),
        ('NumResourceIndices', 'IntProperty', '<i', len(lod['indices'][1])))
    for name, kind, fmt, value in fields:
        at = walker.value(bytes(data), start, len(data), name + '[0]')
        if at is None:
            # a donor that saves none has its default there (a plain piece its archetype's mesh, KB-42's roadhouse
            # wall a FragmentBoundsMinZ of 0): the made mesh's value is written at the properties' start
            data = bytearray(data[:start] + _tag(g, name, kind, 4) + struct.pack(fmt, value) + data[start:])
            continue
        struct.pack_into(fmt, data, at, value)
    if shadow:
        data = bytearray(irrelevant(walker, g, data, start, shadow['guid'], shadow['export'] is None))
    end_props = native_props_end(walker, data, start)
    objects = GrownObjects(g)
    data = bytearray(set_light(bytes(data), end_props, light, objects))
    flag, end = _lod_colours(data, end_props, objects)
    if paint is None and not any(f['paint'] is not None for f in (faces or {}).values()):
        block = b'\0'
    else:
        colours = built['wearColours'] if 'wearColours' in built else painted(paint, built, faces)
        block = b'\x01' + struct.pack('<2I', 4, len(colours)) + struct.pack('<2i', 4, len(colours)) + b''.join(colours)
    data = bytes(data[:flag] + block + data[end:])
    if shadow:
        data = set_shadow_refs(data, end_props, objects, drop=shadow.get('uncloned') or (), add=shadow['export'])
    # the donor's painted-out fragments and their boxes (lists of the donor's own) say nothing of the made mesh's:
    # dropped; the made piece's own written (custom geometry editing plan, B5)
    if not gone:
        return painted_arrays(g, walker, data, start)
    return painted_arrays(g, walker, data, start, made_blasts.visible_value(len(built['mesh']['fractured']['fragments']), gone),
                          made_blasts.chunks_value(built, gone))


def keeps_chunks(p, comp):
    """Whether a fracturing component keeps its fragments (`bPreventChunkRemoval`, its own or its archetype's: the
    bar's roof, most of the game's floors and roofs)."""
    return bool(p.effective(comp, 'bPreventChunkRemoval', False))


def allow_chunk_removal(g, walker, data, start, keep=False):
    """A broken piece's component bytes with `bPreventChunkRemoval` saved off (F-138: while it is on, the fragments
    saved painted out are drawn in the game, and a blast takes none away), or on with `keep` (a made slab that holds)."""
    import native_lights
    return bytes(native_lights.set_property(walker, g, bytearray(data), start, 'bPreventChunkRemoval', 'BoolProperty',
                                            None, b'\x01' if keep else b'\x00'))


def breaks_further(request, durability):
    """Explicit durability wins over a pre-broken piece's legacy breaksFurther setting."""
    return durability != 'indestructible' if durability is not None else bool(request.get('breaksFurther'))


def slab_holds(generated):
    """By default a made wall breaks and a made slab holds unless breaksInBattle (or an older request's
    breaksFurther) lets blasts break it."""
    return (generated.get('kind') == 'fracSlab' and not generated.get('breaksInBattle')
            and not generated.get('breaksFurther'))


def holds_in_battle(item):
    """The copy's durability takes precedence over the defaults of its generated mesh."""
    value = item.get('durability')
    return value == 'indestructible' if value is not None else slab_holds(item['generated'])


def broken_made(item, p, comp, out, name):
    """A made piece's blasts (`item`'s generated): the fragments they knock out (item['gone']), and whether it stays
    whole in battle (item['whole']): a made slab that holds (holds_in_battle), or a wall whose donor's component keeps its
    fragments (keeps_chunks) and whose request doesn't ask it to break further (`breaksFurther`). Such a piece gets its
    hole in its mesh (made_blasts.cut), a mesh of its own name. Returns (out, its mesh name), cut or as built."""
    gone = made_blasts.hidden(out, item['generated'].get('blasts')) if item['generated']['kind'] in MADE else []
    item['gone'] = gone
    if item['generated']['kind'] == 'fracSlab':
        item['whole'] = bool(gone) and holds_in_battle(item)
    else:
        item['whole'] = bool(gone) and keeps_chunks(p, comp) and not breaks_further(item['generated'], item.get('durability'))
    if not item['whole']:
        return out, name
    mesh = made_blasts.cut(out['mesh'], gone)
    return (dict(out, mesh=mesh, counts=dict(out['counts'], triangles=len(mesh['lods'][0]['indices'][1]) // 3)),
            made_blasts.cut_name(name, gone))


def cut_copy(g, p, mesh, gone):
    """The map's fracturing mesh `mesh` (an export of `p`) with the fragments `gone` left out (made_blasts.cut): a
    mesh of its own in our forced-export package CUT_PACKAGE (made with the first, its count of net objects and its
    GUID kept up as more are added), its tagged properties the map mesh's, its body setup a copy of the map mesh's.
    The same mesh cut the same way is made once. Returns dict(export, name, mesh: the cut mesh)."""
    import native_copy
    state = getattr(g, 'cut_meshes', None)
    if state is None:
        data = struct.pack('<i', -1) + _none(g)
        package = g.add_export(cover_blocks.export_template(g, p, 'Package', outer=0), data, number=0,
                               name_index=g.name(CUT_PACKAGE))
        if g.entries[package - 1].get('<I', 44) != 1:
            raise ValueError('the map\'s forced-export packages count net objects for more than one generation')
        state = g.cut_meshes = dict(package=package, made={})
    name = made_blasts.cut_name(p.name(mesh).split('.')[-1], gone)
    if name in state['made']:
        return state['made'][name]
    m = gen_mesh.read(p, mesh)
    cut = made_blasts.cut(m, gone)
    body_old = p.own(mesh, 'BodySetup') or m['bodySetup']
    net = 2 * len(state['made']) + 1
    index = len(g.entries) + 1
    e = p.exports[mesh - 1]
    head = bytearray(p.data[e['off']:e['off'] + m['start']])
    struct.pack_into('<i', head, 0, net)
    at = native_copy.Walker(p, g).value(bytes(head), 4, len(head), 'BodySetup[0]')
    body = index + 1 if body_old > 0 else 0
    if at is not None:
        struct.pack_into('<i', head, at, body)
    data = bytes(head) + gen_mesh.write(dict(cut, bodySetup=body), g.next_offset() + len(head), licensee=g.h['lic'])
    if g.add_export(mesh, data, number=0, name_index=g.name(name)) != index:
        raise RuntimeError('the cut mesh did not get the planned index')
    g.entries[index - 1].put('<i', 8, state['package'])
    if body:
        eb = p.exports[body_old - 1]
        raw = struct.pack('<i', net + 1) + bytes(p.data[eb['off'] + 4:eb['off'] + eb['size']])
        if g.add_export(body_old, raw) != index + 1:
            raise RuntimeError("the cut mesh's body setup did not get the planned index")
        g.entries[index].put('<i', 8, index)
    state['made'][name] = rec = dict(export=index, name=name, mesh=cut)
    entry = g.entries[state['package'] - 1]
    entry.put('<I', 48, 2 * len(state['made']) + 1)
    entry.data[52:68] = hashlib.md5(('%s|%s' % (CUT_PACKAGE, ','.join(sorted(state['made'])))).encode()).digest()
    return rec


def use_mesh(g, walker, data, start, index, mesh=None):
    """A mesh component's bytes `data` (its tagged properties from `start`) drawing mesh export `index`: its
    StaticMesh, written at the properties' start where it saves none (its archetype's), and, for a fracturing
    component given its mesh (`mesh`, gen_mesh's form), its NumResourceIndices where it saves one. The one writer of a
    component's mesh: the made pieces' and a prop built broken (prop_state.py)."""
    data = bytearray(data)
    at = walker.value(bytes(data), start, len(data), 'StaticMesh[0]')
    if at is None:
        data = bytearray(data[:start] + _tag(g, 'StaticMesh', 'ObjectProperty', 4) + struct.pack('<i', index)
                         + data[start:])
    else:
        struct.pack_into('<i', data, at, index)
    at = walker.value(bytes(data), start, len(data), 'NumResourceIndices[0]')
    if at is not None and mesh is not None:
        struct.pack_into('<i', data, at, len(mesh['lods'][0]['indices'][1]))
    return bytes(data)


def painted_arrays(g, walker, data, start, visible=None, chunks=None):
    """A component's bytes `data` (its tagged properties from `start`) with its EditorPaintedVisibleFragments and
    DestroyedChunks taken out and, when given, `visible` and `chunks` (their values: made_blasts) put in before its
    properties' None."""
    import native_copy
    data = bytes(data)
    for name in ('EditorPaintedVisibleFragments[0]', 'DestroyedChunks[0]'):
        found = native_copy.find_prop(walker, data, start, len(data), name)
        if found is not None:
            _, tag, at, size = found
            data = data[:tag] + data[at + size:]
    if visible is None:
        return data
    end = native_props_end(walker, data, start) - 8
    return (data[:end] + _tag(g, 'EditorPaintedVisibleFragments', 'ArrayProperty', len(visible)) + visible
            + _tag(g, 'DestroyedChunks', 'ArrayProperty', len(chunks)) + chunks + data[end:])


def native_props_end(walker, data, start):
    """Where the tagged properties from `start` end (after their None)."""
    gen = walker.walk(bytes(data), start, len(data))
    try:
        while True:
            next(gen)
    except StopIteration as done:
        return done.value


# ---------------------------------------------------------------------------------------------------- the exports
def body_setup_boxes(g, boxes, spec):
    """An RB_BodySetup's tagged properties with one convex element for each box (lo, hi) (cover_blocks'
    convex_hull and layout, an element for each), or for each hull element given whole (hulls.hull_element's fields:
    a ramp's wedge, ground.py)."""
    def array(name, fmt, items):
        payload = struct.pack('<i', len(items)) + b''.join(struct.pack('<' + fmt, *(x if isinstance(x, list) else [x]))
                                                           for x in items)
        return _tag(g, name, 'ArrayProperty', len(payload)) + payload
    elems = b''
    for item in boxes:
        h = item if isinstance(item, dict) else cover_blocks.convex_hull(item[0], item[1], spec)
        box = struct.pack('<6fB', *h['ElemBox'][0], *h['ElemBox'][1], h['ElemBox'][2])
        elems += (array('VertexData', '3f', h['VertexData']) + array('PermutedVertexData', '4f', h['PermutedVertexData'])
                  + array('FaceTriData', 'i', h['FaceTriData']) + array('EdgeDirections', '3f', h['EdgeDirections'])
                  + array('FaceNormalDirections', '3f', h['FaceNormalDirections'])
                  + array('FacePlaneData', '4f', h['FacePlaneData'])
                  + _tag(g, 'ElemBox', 'StructProperty', len(box), 'Box') + box + _none(g))
    convex = struct.pack('<i', len(boxes)) + elems
    agg = _tag(g, 'ConvexElems', 'ArrayProperty', len(convex)) + convex + _none(g)
    return (_tag(g, 'PreCachedPhysDataVersion', 'IntProperty', 4) + struct.pack('<i', spec['version'])
            + _tag(g, 'AggGeom', 'StructProperty', len(agg), 'KAggregateGeom') + agg + _none(g))


SIMPLE_COLLISION = ('UseSimpleRigidBodyCollision', 'UseSimpleLineCollision', 'UseSimpleBoxCollision')


def slab_cover_collision(out, matrix, grid_z):
    """For an intact fixed slab, support a cover line starting inside its thickness (EXP-226).

    A fractured mesh defaults to its triangles for lines. The walking line starts 30 units above
    the tile centre, but the cover line starts at the centre and misses the top above it. Use
    the slab's cut-out solids there, up to the drawn top so walking stays at the authored height.
    """
    import tile_build
    import tile_rule
    if not np.allclose(matrix[2, :3], (0, 0, 1), atol=1e-7, rtol=0):
        return out
    top = max(f['box'][5] for f in out['fragments'])
    level = tile_rule.TILE[2]
    above = (matrix[2, 3] + top - grid_z) % level - level / 2
    # Do not lift an inset hull into the small occupancy box and close the tile.
    # The slab's rectangular runs all have the same bottom, including around holes.
    if not 0 < above < tile_build.LIFT or out['solids'][0][0][2] > top - above:
        return out
    solids = [(lo, (hi[0], hi[1], top)) for lo, hi in out['solids']]
    return dict(out, solids=solids, simpleLine=True)


def mesh_properties(g, p, donor_mesh, body, simple=False, simple_line=False):
    """The generated mesh's tagged properties: the donor mesh's, its BodySetup the new one. `simple` (a made shape's,
    made shells plan 6.3): the three simple-collision flags saved true whatever the donor mesh saves, so every trace
    meets the shape's own collision and none its drawn triangles. A raised slab's
    `simple_line` selects just line checks, leaving the box and rigid body flags alone."""
    out = _tag(g, 'BodySetup', 'ObjectProperty', 4) + struct.pack('<i', body)
    for name in ('LightMapCoordinateIndex', 'LightMapResolution'):
        value = p.own(donor_mesh, name)
        if name == 'LightMapCoordinateIndex' and value is not None:
            value = 1       # (a made mesh's lightmap is its second channel, whatever channel the donor's is in)
        if value is not None:
            out += _tag(g, name, 'IntProperty', 4) + struct.pack('<i', int(value))
    for name in SIMPLE_COLLISION:
        value = True if simple or (simple_line and name == 'UseSimpleLineCollision') else p.own(donor_mesh, name)
        if value is not None:
            out += _tag(g, name, 'BoolProperty', 0) + bytes([1 if value else 0])
    return out + _none(g)


def shell_materials(p, shell, files=None, opened=None):
    """A made shape's skins' materials as references of `p` (the map being grown's source), slot by slot: each skin's
    look's material found by its path in the map, else in the map its look names (`files`: {map: its staged file},
    transplant's; the material then brought into the staged map, so found there by path). ValueError for a material
    that can't be found."""
    painted = set()
    if 'surfacePaint' in shell:
        made_shell.check(shell)
        painted = {int(s['chart'].split(':')[3]) for s in shell['surfacePaint']['surfaces']}
    out = []
    for k, skin in enumerate(shell['skins']):
        path = skin['look']['material']
        found = material_source.find(p, path)
        if not found:
            raise ValueError("skin %d's material %s is not in the map (its look's map %s was not staged)"
                             % (k, path, skin['look'].get('map') or 'is not named'))
        if k in painted:
            check_ground_material(p, found, path)
        out.append(found)
    return out


# a material by its path in a package: material_source.py's, the one finder
_find_material = material_source.find
MATERIAL_CLASSES = material_source.MATERIAL_CLASSES


def named_slots(g, walker, p, comp_old, comp_new, rows, plain):
    """The made piece's component `comp_new` (in the map `g` grows over `p`, its donor's `comp_old`) with game materials
    named by their paths over its slots: `rows` [{slot, material: {path}, destroyed?: {path} | None}] (a copy's
    `materialSlots`, which the compiler writes for the zones a made piece names: tools/editor/zone_edits.py;
    material_source.py staged them). `Materials[slot]` becomes the material; a fracturing piece's
    `DestroyedMaterials[slot]` becomes `destroyed` (None, or a row without one: no entry, the material kept when
    broken, F-590). The donor's entry is never left on a named slot: at the first break it drew the donor's look over
    the whole piece (F-592; EXP-193's case C8C, the trial's hook alone made it). Lists shorter than a slot are grown with empty
    entries (the mesh's own material, none when broken). ValueError for a material the map does not hold, or a
    destroyed material on a plain piece. Returns the component's bytes."""
    import native_copy
    if plain and any('destroyed' in row for row in rows):
        raise ValueError('a plain piece has no destroyed materials')
    ec = p.exports[comp_old - 1]
    start = legacy_props.props_start(p.data, ec, p.names) - ec['off']
    data = bytearray(g.export_data(comp_new))
    lists = {}
    for key in ('Materials', 'DestroyedMaterials'):
        inherited = p.effective(comp_old, key, None)
        lists[key] = native_copy.object_array(walker, data, start, key) or (list(p.refs(inherited)) if inherited else [])

    def found(path):
        ref = material_source.find(p, path)
        if not ref:
            raise ValueError('the map holds no material %s, which a slot names (it was not staged)' % path)
        return ref
    destroyed = False
    for row in rows:
        k = int(row['slot'])
        mats = lists['Materials']
        mats += [0] * (k + 1 - len(mats))
        # (a material from pictures: the instance this Build wrote of it, custom_materials.rows' `export`)
        m = row['material']
        if 'asset' in m and not m.get('export'):
            raise ValueError('the material %s, which a slot names, was not written' % m['asset'])
        mats[k] = m['export'] if 'asset' in m else found(m['path'])
        if not plain:
            listed = lists['DestroyedMaterials']
            listed += [0] * (k + 1 - len(listed))
            listed[k] = found(row['destroyed']['path']) if row.get('destroyed') else 0
            destroyed = True
    for key in ('Materials',) + (('DestroyedMaterials',) if destroyed else ()):
        data = native_copy.set_object_array(walker, g, data, start, key, lists[key])
    return bytes(data)


def model_control_path():
    """The path of the game instance a model's material is copied from (material_control.MATERIAL)."""
    import material_control
    return material_control.MATERIAL


def model_control_map():
    import material_control
    return material_control.MAP


_POOL = []


def _pool():
    """The threads the textures' blocks are encoded on (dxt1.encode_mips: NumPy lets go of the GIL), made once."""
    if not _POOL:
        from concurrent.futures import ThreadPoolExecutor
        _POOL.append(ThreadPoolExecutor(max(1, min(8, os.cpu_count() or 1))))
    return _POOL[0]


def model_record(item, out):
    """A placed model's copy's fields of add_walls' record: its asset, content, placement and cut (the stable
    identities its baked light is bound by on the page), its sections and its materials, and its mesh's light layout
    (`layout`: made_model.build's `light`, its light key, layout digest, rectangle and triangles; stage L3a)."""
    gen = item['generated']
    b = gen['build']
    return dict(asset=gen['model']['asset'], digest=b['digest'], placement=b['placement'], cut=list(b['cut']),
                scale=list(gen.get('scale') or [1.0, 1.0, 1.0]), sections=out['slots'], slots=len(item['skinMaterials']),
                materials=list(item['skinMaterials']), collides=b['collides'], simpleCollision=b['collides'],
                notes=[n['code'] for n in out.get('notes') or []],
                **({'layout': dict(out['light'])} if out.get('light') else {}),
                **({'breaks': item['breaks']} if item.get('breaks') else {}))


def simple_flags(item):
    """Whether a made shape's mesh saves the simple-collision flags true (every mode but 'none')."""
    return made_shell.collision_mode(item['generated']['shell']) != 'none'


def _package(g, p, names, *, package=PACKAGE, bodies=True):
    """Our forced-export package (PACKAGE), its entry copied from one of the map's own, counting net objects for its
    meshes and their body setups, a GUID from its contents."""
    data = struct.pack('<i', -1) + _none(g)
    index = g.add_export(cover_blocks.export_template(g, p, 'Package', outer=0), data, number=0, name_index=g.name(package))
    e = g.entries[index - 1]
    if e.get('<I', 44) != 1:
        raise ValueError('the map\'s forced-export packages count net objects for more than one generation')
    e.put('<I', 48, (2 if bodies else 1) * len(names) + 1)
    e.data[52:68] = hashlib.md5(('%s|%s' % (package, ','.join(names))).encode()).digest()
    return index


def door_columns(g, p, walls, doors, pad=TILE):
    """Each door copy that stands in a made wall's opening and that the wall's columns don't list yet, listed in the
    wall's columns within `pad` of it along the wall, on every storey (the game lists URB_Bar's door 7 in its wall's
    columns over four tiles, both storeys). `walls`: add_walls' records; `doors`: [(copy export, world box, its
    original's export)] of the door families' copies (leaf and frame). A door stands in an opening when their boxes meet by more than 8 along the
    wall and up, and at all across it (the compiler's overlaps_by). Each entry is a copy of one of the map's own
    entries for a piece of the same class (its MinZ the door's lowest point less one, as URB_Bar's frames save it).
    Returns [dict(wall, door, columns)] for each door listed."""
    if not doors:
        return []

    def pick(w, columns, along):
        out = []
        for door, dbox, original in doors:
            if any(x['actor'] == door for c in columns for x in c['entries']):
                continue                # listed already (edit_columns)
            if not any(overlaps_by(dbox, hole, 8.0) for hole in w['openings']):
                continue
            lo, hi = dbox[2 * along] - pad, dbox[2 * along + 1] + pad
            hit = [k for k, c in enumerate(columns) if min(hi, c['box'][2 * along + 1]) - max(lo, c['box'][2 * along]) > 1.0]
            if hit:
                out.append((door, dbox, original, hit))
        return out
    return [dict(wall=r['wall'], door=r['piece'], original=r['original'], columns=r['columns'])
            for r in _list_in_columns(g, p, walls, pick)]


def group_columns(g, p, walls, groups, pad=24.0):
    """The props and cover blocks of each group that breaks together with a made wall, listed in that wall's columns
    they stand by: each column whose box meets the piece's box grown by `pad` (a picture hangs a unit off the wall's
    face), or the nearest one when none does, so a piece always goes with some part of its wall. `walls`: add_walls'
    records, each with `group` (the break group it is in, or none); `groups`: {group: [(export, world box, the export
    whose class its entry copies)]}, the group's breakable pieces. Returns [dict(wall, piece, original, columns)]."""
    def pick(w, columns, along):
        out = []
        for piece, box, original in groups.get(w.get('group'), ()):
            if any(x['actor'] == piece for c in columns for x in c['entries']):
                continue
            grown = [v + (-pad if k % 2 == 0 else pad) for k, v in enumerate(box)]
            hit = [k for k, c in enumerate(columns)
                   if all(min(grown[2 * a + 1], c['box'][2 * a + 1]) - max(grown[2 * a], c['box'][2 * a]) > 0 for a in range(3))]
            if not hit and columns:
                def apart(c):
                    return sum(max(0.0, c['box'][2 * a] - box[2 * a + 1], box[2 * a] - c['box'][2 * a + 1]) ** 2 for a in range(3))
                hit = [min(range(len(columns)), key=lambda k: apart(columns[k]))]
            if hit:
                out.append((piece, box, original, hit))
        return out
    return _list_in_columns(g, p, [w for w in walls if w.get('group')], pick)


def _list_in_columns(g, p, walls, pick):
    """Pieces listed in made walls' columns: for each made wall of `walls` (add_walls' records), pick(wall, its
    columns (frac_columns.fragment_columns'), the axis along it) gives [(piece export, its world box, the export whose
    class its entry copies, column indices)]; each gets a copy of one of the map's own DestructibleCache entries for a
    piece of that class (its MinZ the piece's lowest point less one, as the game's frames save it; its CutdownFloor 0,
    as a door's) in those columns. Returns [dict(wall, piece, original, columns)]."""
    import frac_columns
    import native_copy
    walker = native_copy.Walker(p, g)
    level = p.by_name['TheWorld.PersistentLevel']
    templates = {}
    for i in range(1, len(p.exports) + 1):
        if p.cls(i) in native_copy.FRACTURING and p.exports[i - 1]['outer'] == level:
            e = p.exports[i - 1]
            start = legacy_props.props_start(p.data, e, p.names) - e['off']
            parsed = frac_columns.fragment_columns(walker, p.data[e['off']:e['off'] + e['size']], start)
            for c in (parsed[1] if parsed else []):
                for x in c['entries']:
                    if x['actor'] > 0 and x['actorAt'] is not None:
                        templates.setdefault(p.cls(x['actor']), x)
    if not templates:
        return []
    out = []
    for w in walls:
        if w.get('kind') != 'fracWall':
            continue
        e = p.exports[w['original'] - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        b = bytearray(g.export_data(w['copy']))
        parsed = frac_columns.fragment_columns(walker, b, start)
        if parsed is None:
            continue
        field, columns = parsed
        box = w['box']
        along = 0 if box[1] - box[0] >= box[3] - box[2] else 1
        lists = [[x['raw'] for x in c['entries']] for c in columns]
        picked = pick(w, columns, along)
        for piece, pbox, original, hit in picked:
            template = templates.get(p.cls(original)) or next(iter(templates.values()))
            raw = bytearray(native_copy.entry_for(template, piece))
            if template['minZAt'] is not None:
                struct.pack_into('<f', raw, template['minZAt'], float(pbox[4]) - 1.0)
            if template['cutdownAt'] is not None:
                raw[template['cutdownAt']] = 0
            for k in hit:
                lists[k].append(bytes(raw))
            out.append(dict(wall=w['copy'], piece=piece, original=original, columns=hit))
        if picked:
            parts = [frac_columns.column_with(g, walker, b, c, new) for c, new in zip(columns, lists)]
            g.relocate(w['copy'], native_copy.rebuilt(b, field, parts))
    return out


# ---------------------------------------------------------------------------------------------------- neighbours
NEIGHBOUR_GROW = 1.0            # the other piece's bounds, grown by this, cut its column's box (the game's rule)
NEIGHBOUR_SLACK = 0.01          # boxes this close count as touching (the game compares closed boxes)


def lists_column(box, other, bounds):
    """Whether a column whose box is `box` lists another piece's column `other` (boxes [x0, x1, y0, y1, z0, z1]): it
    touches or overlaps `other` cut to that piece's `bounds` (a box, or None for no cut on an axis: [lo or None, hi or
    None] x 3) grown by NEIGHBOUR_GROW."""
    cut = list(other)
    for k in range(3):
        lo, hi = bounds[2 * k], bounds[2 * k + 1]
        if lo is not None:
            cut[2 * k] = max(cut[2 * k], lo - NEIGHBOUR_GROW)
        if hi is not None:
            cut[2 * k + 1] = min(cut[2 * k + 1], hi + NEIGHBOUR_GROW)
        if cut[2 * k] > cut[2 * k + 1]:
            return False
    return all(box[2 * k] <= cut[2 * k + 1] + NEIGHBOUR_SLACK and cut[2 * k] <= box[2 * k + 1] + NEIGHBOUR_SLACK
               for k in range(3))


def neighbour_columns(g, p, walls, pieces):
    """The made walls of `walls` (add_walls' records) and every fracturing piece they touch list each other's columns
    by the game's rule (lists_column), in their FracActorCache. `pieces`: the level's other fracturing pieces as they
    stand in the grown map, [dict(export, original (the export whose layout its bytes keep: itself, or a copy's
    original), bounds (its vertices' box, None on an axis not known: the game's columns are already cut to it across
    and along, so the heights are what matter: FragmentBoundsMinZ and MaxZ))]. A made wall's bounds are its box.
    Listings between two of the map's own pieces are the map's, left as they are. A made piece that holds (its record's
    `holds`) has no columns, so no piece the pass sees keeps an entry naming it: a copy moved with the slab's donor
    keeps its donor's links to the slab (frac_columns.move_columns' partners), which would name columns it does not
    have (the holding floors plan, B1). Returns [dict(wall, other, lists (the wall's listings of the other's columns),
    listed (the other's of the wall's))]."""
    import frac_columns
    import native_copy
    walker = native_copy.Walker(p, g)
    made = [dict(export=w['copy'], original=w['original'], bounds=list(w['box']), made=True)
            for w in walls if w.get('kind') in MADE]
    if not made:
        return []
    holding = {w['copy'] for w in walls if w.get('holds')}
    every = made + [dict(x, made=False) for x in pieces if x['export'] not in {m['export'] for m in made}]
    for x in every:
        e = p.exports[x['original'] - 1]
        x['start'] = legacy_props.props_start(p.data, e, p.names) - e['off']
        x['bytes'] = bytearray(g.export_data(x['export']))
        parsed = frac_columns.fragment_columns(walker, x['bytes'], x['start'])
        x['field'], x['columns'] = parsed if parsed else (None, [])
        lo = [min(c['box'][2 * k] for c in x['columns']) for k in range(3)] if x['columns'] else None
        hi = [max(c['box'][2 * k + 1] for c in x['columns']) for k in range(3)] if x['columns'] else None
        x['span'] = [v for k in range(3) for v in (lo[k], hi[k])] if lo else None
        x['new'] = [[] for _ in x['columns']]
    out = []
    for a in made:
        for b in every:
            if b is a or not b['columns'] or not a['columns'] or (b['made'] and b['export'] < a['export']):
                continue
            # (pieces far apart: nothing to test)
            if any(a['span'][2 * k] > b['span'][2 * k + 1] + 2 or b['span'][2 * k] > a['span'][2 * k + 1] + 2 for k in range(3)):
                continue
            lists = listed = 0
            for i, ca in enumerate(a['columns']):
                for n, cb in enumerate(b['columns']):
                    if lists_column(ca['box'], cb['box'], b['bounds']):
                        a['new'][i].append((b['export'], n))
                        lists += 1
                    if lists_column(cb['box'], ca['box'], a['bounds']):
                        b['new'][n].append((a['export'], i))
                        listed += 1
            if lists or listed:
                out.append(dict(wall=a['export'], other=b['export'], lists=lists, listed=listed))
    for x in every:
        if not any(x['new']) and not any(n['actor'] in holding for c in x['columns'] for n in c['neighbours']):
            continue
        parts = []
        for c, new in zip(x['columns'], x['new']):
            have = set()
            for n in c['neighbours']:
                at = native_copy.find_prop(walker, n['raw'], 0, len(n['raw']), 'ColumnIndex[0]')
                have.add((n['actor'], struct.unpack_from('<i', n['raw'], at[2])[0] if at else 0))
            raws = [n['raw'] for n in c['neighbours'] if n['actor'] not in holding]
            for actor, index in new:
                if (actor, index) not in have:
                    have.add((actor, index))
                    # (an index of 0 is left out, as the game saves a struct's default values)
                    raws.append(_tag(g, 'FracActor', 'ObjectProperty', 4) + struct.pack('<i', actor)
                                + (_tag(g, 'ColumnIndex', 'IntProperty', 4) + struct.pack('<i', index) if index else b'')
                                + _none(g))
            parts.append(frac_columns.column_with(g, walker, x['bytes'], c, [e['raw'] for e in c['entries']], raws))
        g.relocate(x['export'], native_copy.rebuilt(x['bytes'], x['field'], parts))
    return out


def overlaps_by(a, b, least):
    """Whether the boxes a and b ([x0, x1, y0, y1, z0, z1]) meet by more than `least` along b's longer side and up,
    and at all across it (the compiler's overlaps_by, the page's boxesMeet)."""
    along = 0 if b[1] - b[0] >= b[3] - b[2] else 1
    over = [min(a[2 * k + 1], b[2 * k + 1]) - max(a[2 * k], b[2 * k]) for k in range(3)]
    return over[along] > least and over[2] > least and over[1 - along] > 0


def _shell_meshes(requests):
    """Checked shell numbers and their decoded templates only. The caller
    owns the package and is the only process that assigns export numbers.
    """
    import decomp
    if len(requests) >= 24 and os.environ.get(decomp.WORK_ENV) and (os.cpu_count() or 1) >= 4:
        from concurrent.futures import ProcessPoolExecutor
        from concurrent.futures.process import BrokenProcessPool
        import multiprocessing
        jobs = min(4, os.cpu_count() // 2)
        try:
            with ProcessPoolExecutor(jobs, mp_context=multiprocessing.get_context('spawn')) as pool:
                # Keep templates shared inside each group and balance large
                # and small shapes. Return results in the original order.
                groups = [requests[k::jobs] for k in range(jobs)]
                parts = list(pool.map(_build_group, groups))
            return [parts[k % jobs][k // jobs] for k in range(len(requests))]
        except (BrokenProcessPool, OSError):
            pass  # no map writes yet, retry locally
    return _build_group(requests)


def _build_group(requests):
    return [made_shell.build_checked(shell, template) for shell, template in requests]


def _assemble_shells(built):
    # The same shape on the same template produces one mesh. Its copies
    # still need their own placement, material, light and component data.
    unique, requests, rows = {}, [], []
    for k, (item, _, donor, template, out, _) in enumerate(built):
        if out is not None:
            continue
        shell = item['resolved']['shell']
        key = donor, made_shell.canonical(shell)
        if key not in unique:
            unique[key] = len(requests)
            requests.append((shell, template))
        rows.append((k, unique[key]))
    meshes = _shell_meshes(requests)
    for k, index in rows:
        built[k] = (*built[k][:4], meshes[index], built[k][5])


def add_walls(g, p, items, grid, bake=True, assets=None, cache=None, report=None, paint_inputs=None):
    """The generated copies `items` ([dict(original: the donor actor's export, info: clone_assembly's dict for the
    copy, generated, location, rotation, label)]) made in the map being grown: returns a record for each (dict(kind,
    copy, mesh, bodySetup, fragments, columns, vertices, triangles, box, light)). `bake`: the Build bakes the lighting
    (each wall's lightmap its own rectangle, which the relight fills); without, each wall gets an even light. `assets`:
    the build's captured assets (asset_pins.Pins) its placed models are made from, `cache` the viewer cache their
    textures' mips are kept in (model_writer.py); `report` (a dict) is given the models' `models` (Models.report)."""
    import frac_columns
    import native_copy
    import custom_materials
    walker = native_copy.Walker(p, g)
    built, records = [], []
    decorations = None
    dominant = None
    opened = {}         # (the maps of faces' looks, read once: wall_faces.face_inputs)
    templates = {}
    models = None       # (the placed models: model_writer.Models, made with the first)
    custom = None
    wrecks = {}         # (a breaking model's wreck meshes: model_breaks.wreck_mesh's entries, by name)
    for i, item in enumerate(items):
        bt.progress('Building shapes', i, len(items))
        original = item['original']
        # (a look named by its donor takes its recipe from the catalogue, or from measuring the donor here)
        gen = item['resolved'] = check(item['generated'] if item['generated'].get('kind') in ('shell', 'model')
                                       else looks.resolved(item['generated'], p, p.name(original)))
        comp_old = donor_component(p, original, gen['kind'])
        if gen['kind'] in PLAIN:
            if not comp_old or p.cls(original) not in GROUND_CLASSES:
                raise ValueError('%s is no plain piece: a %s copies one (%s)' % (
                    p.name(original), 'ground shape' if gen['kind'] == 'ground' else 'made shape', ', '.join(GROUND_CLASSES)))
        else:
            if not comp_old or p.cls(original) not in native_copy.FRACTURING:
                raise ValueError('%s is no fracturing piece: a generated wall copies one' % p.name(original))
        # (a plain piece placed from an archetype may save no mesh of its own: it has its archetype's)
        donor_mesh = p.own(comp_old, 'StaticMesh') or p.effective(comp_old, 'StaticMesh', None)
        if gen['kind'] == 'relit':
            records.append(dict(kind='relit', copy=item['info']['actor'], label=item.get('label')))
            continue
        if gen['kind'] == 'model':
            # (a placed model: its meshes made once a variant on one template, the first model's donor's, so two
            # placements of one variant share their mesh whatever their donors: model_writer.Models)
            import model_writer
            if models is None:
                models = model_writer.Models(assets, model_writer.template_of(p, donor_mesh))
                models.donor_mesh = donor_mesh
            out, name = models.mesh(gen)
            built.append((item, comp_old, models.donor_mesh, models.template, out, name))
            if gen['build'].get('breaks'):
                # (a model that breaks, leaving a wreck: the wreck's mesh, made as any model's: model_breaks.py)
                import model_breaks
                wrecks.update(model_breaks.wreck_mesh(models, item))
            continue
        if gen['kind'] == 'shell':
            if donor_mesh not in templates:
                templates[donor_mesh] = gen_mesh.read(p, donor_mesh)
            template = templates[donor_mesh]
        else:
            template = gen_mesh.read(p, donor_mesh)
        if gen['kind'] == 'ground':
            import baked_paint
            if 'surfacePaint' in gen['ground'] and not baked_paint.is_texture(gen['ground']['surfacePaint']):
                check_ground_paint(p, comp_old, donor_mesh, item)
            # (its vertices take the colour the donor's paint mostly gives, by area: the ground's blend materials
            # read them)
            # (a look given whole carries the colour measured on its donor's placing)
            paint = None if isinstance(gen['ground'].get('look'), dict) else donor_paint(p, comp_old, template)
            sections = None
            if baked_paint.is_texture(gen['ground'].get('surfacePaint')):
                import baked_writer
                if custom is None:
                    custom = custom_materials.CustomMaterials(assets, cache, _pool(), paint_inputs)
                sections = baked_writer.prepare(custom, p, item, gen['ground'])
            soil = ground.soil_top(item)
            out = ground.build(gen['ground'], template, paint_sections=sections, soil=soil,
                               colour=ground.dominant_colour(paint['colours'], template) if paint else None)
            name = ground.mesh_name(gen['ground']) + ('_soil' if soil else '')
            built.append((item, comp_old, donor_mesh, template, out, name))
            continue
        if gen['kind'] == 'shell':
            # (a made shape: its skins' materials found before anything is written, so a missing one stops nothing
            # half made)
            item['skinMaterials'] = shell_materials(p, gen['shell'])
            built.append((item, comp_old, donor_mesh, template, None, made_shell.mesh_name(gen['shell'])))
            continue
        hold = gen['kind'] == 'fracSlab' and holds_in_battle(item)
        if gen['kind'] == 'fracSlab':
            # (one that holds in battle saves its fragments not destroyable, a mesh of its own name: B1's L2)
            out, name = frac_slab.build(gen['slab'], template, hold=hold), frac_slab.mesh_name(gen['slab'], hold=hold)
            lod = out['mesh']['lods'][0]
            out['cleanWood'] = wood_vertices(p, comp_old, lod)
            clean_wood(lod['colours'], out['cleanWood'])
            if 'surfacePaint' in gen['slab']:
                import slab_wear
                placement = slab_wear.donor(p, comp_old, template, gen['slab'])
                slab_wear.apply(out, gen['slab'], placement)
        else:
            out, name = frac_wall.build(gen['wall'], template), frac_wall.mesh_name(gen['wall'])
        out, name = broken_made(item, p, comp_old, out, name)
        # A blast hole can still be spanned by the original solids. Keep fragment checks for
        # those and for slabs that can break in play. Identical slabs can sit at different heights.
        if hold and not item['gone']:
            matrix = piece_matrix(p, comp_old, item['location'], item['rotation'], gen['kind'])
            out = slab_cover_collision(out, matrix, grid['tz'])
            if out.get('simpleLine'):
                name += '_Cover'
        built.append((item, comp_old, donor_mesh, template, out, name))
    if templates:
        _assemble_shells(built)
    if items:
        bt.progress('Building shapes', len(items), len(items))
    if not built:
        return records
    dominant = dominant_shadow(p)
    names = sorted({b[5] for b in built} | set(wrecks))
    package = _package(g, p, names)
    spec = cover_blocks.RECIPES[1]['bodySetup']
    made = {}
    for net, name in enumerate(names, 1):
        item, comp_old, donor_mesh, template, out, _ = wrecks.get(name) or next(b for b in built if b[5] == name)
        # (the body setup's entry is its donor mesh's; a donor mesh with none, as a plain piece's may be, lends none, so
        # another body setup of the map's lends its entry, as cover_blocks takes one: a template of 0 would copy the
        # entry just added, the mesh, and the body setup would be saved as a static mesh)
        body_old = (p.own(donor_mesh, 'BodySetup') or gen_mesh.read(p, donor_mesh)['bodySetup']
                    or cover_blocks.export_template(g, p, 'RB_BodySetup', outer_class='StaticMesh'))
        index = len(g.entries) + 1
        mesh = dict(out['mesh'], bodySetup=index + 1)
        simple = ((item['generated'].get('kind') == 'shell' and made_shell.collision_mode(item['generated']['shell']) != 'none')
                  or (item['generated'].get('kind') == 'model' and item['generated']['build']['collides']))
        head = struct.pack('<i', net) + mesh_properties(g, p, donor_mesh, index + 1, simple=simple,
                                                       simple_line=out.get('simpleLine', False))
        # (its fragments as the map's own cook saves them: an imported map of Enemy Unknown's format is licensee 59)
        data = head + gen_mesh.write(mesh, g.next_offset() + len(head), licensee=g.h['lic'])
        if g.add_export(donor_mesh, data, number=0, name_index=g.name(name)) != index:
            raise RuntimeError('the generated mesh did not get the planned index')
        g.entries[index - 1].put('<i', 8, package)
        body = (struct.pack('<i', len(names) + net) + body_setup_boxes(g, out['solids'], spec) + struct.pack('<i', 0))
        if g.add_export(body_old, body, number=spec['number'], name_index=g.name(spec['name'])) != index + 1:
            raise RuntimeError("the generated mesh's body setup did not get the planned index")
        g.entries[index].put('<i', 8, index)
        made[name] = index
    # (the materials made from the user's pictures that made pieces' zones and models' slots name: custom_materials.py)
    pictured = custom_materials.wanted([b[0] for b in built])
    if custom is None and (models is not None or pictured):
        custom = custom_materials.CustomMaterials(assets, cache, _pool(), paint_inputs)
    if models is not None:
        # the placed models' materials and textures, in the package's group (model_writer.py): their net indices after
        # the meshes' and body setups', the package's count raised to take them
        control = _find_material(p, model_control_path())
        if not control:
            raise ValueError("the map holds no %s, which a model's material is copied from (the Build's staging brings "
                             'it from %s)' % (model_control_path(), model_control_map()))
        models.custom = custom
        added = models.materials(g, p, walker, package, 2 * len(names) + 1,
                                 [b[0] for b in built if b[0]['generated'].get('kind') == 'model']
                                 + [w[0] for _, w in sorted(wrecks.items())], control,
                                 cache=cache, pool=_pool())
        if wrecks:
            import model_breaks
            model_breaks.join_materials([b[0] for b in built], wrecks)
        if pictured:
            added += custom.rows(g, p, models.group, 2 * len(names) + 1 + added, [b[0] for b in built])
        e = g.entries[package - 1]
        e.put('<I', 48, 2 * len(names) + 1 + added)
        e.data[52:68] = hashlib.md5(('%s|%s|%s' % (PACKAGE, ','.join(names), ','.join(
            sorted(models.report()['meshes'])) + '|%d' % added)).encode()).digest()
        if report is not None:
            report['models'] = models.report()
    elif pictured:
        # (made pieces in materials from pictures alone: the group made for them, as a model's would be)
        import model_writer
        group = model_writer.material_group(g, package, 2 * len(names) + 1)
        added = 1 + custom.rows(g, p, group, 2 * len(names) + 2, [b[0] for b in built])
        e = g.entries[package - 1]
        e.put('<I', 48, 2 * len(names) + 1 + added)
        e.data[52:68] = hashlib.md5(('%s|%s|custom|%d' % (PACKAGE, ','.join(names), added)).encode()).digest()
    if report is not None and custom is not None and (custom.written['instances'] or custom.written['textures']):
        report['customMaterials'] = custom.report()
    bt.phase('shapeComponents')
    for i, (item, comp_old, donor_mesh, template, out, name) in enumerate(built):
        bt.progress('Fitting shape components', i, len(built))
        info = item['info']
        comp_new = info['mapping'][comp_old]
        is_wall = item['generated']['kind'] == 'fracWall'
        plain = item['generated']['kind'] in PLAIN
        is_shell = item['generated']['kind'] == 'shell'
        is_model = item['generated']['kind'] == 'model'
        matrix = piece_matrix(p, comp_old, item['location'], item['rotation'], item['generated']['kind'])
        if item['generated']['kind'] in UNSCALED and donor_scale(p, comp_old) is not None:
            unscale(g, p, item['original'], info['actor'], comp_old, comp_new)
        retyped = retype_ground_copy(g, p, item['original'], info['actor'], comp_new) if plain else None
        paint = None if plain else donor_paint(p, comp_old, template)
        if paint is not None and is_wall:
            # a measured look paints in its wall's own frame (its donor turned and centred as the measurer had it)
            paint['frame'] = frac_wall.look_of(item['resolved']['wall']).get('frame')
        # a face that shows a side of another look (the wall faces from any look plan): its donor's materials and paint
        faces = wall_faces.face_inputs(p, dict(item, generated=item['resolved']), out, opened) if is_wall else {}
        # the fragments' world boxes, and the columns by F0's rule
        boxes = [world_box(f['box'], matrix) for f in out['fragments']]
        lo = [min(x[2 * k] for x in boxes) for k in range(3)]
        hi = [max(x[2 * k + 1] for x in boxes) for k in range(3)]
        wall_box = [v for k in range(3) for v in (lo[k], hi[k])]
        shadow, sm = None, None
        if bake:
            # (at its donor's density, as before; its own textures are no larger than the game's largest, its ring in;
            # a made shape at its own density: its donor is any plain piece, often a stage's plate of a small atlas,
            # which would squeeze a large shape's lightmap to a few texels, F-310)
            atlas = None if is_shell or is_model else atlas_size(p, comp_old)
            out['lightmapRect'] = fit_rect(fit_rect(out['lightmapRect'], atlas), (OWN_MAX - 2, OWN_MAX - 2))
            with bt.measure('shapeLightmaps'):
                light = own_light(g, p, comp_old, out['lightmapRect'])
            if dominant and dominant['source']:
                rw, rh = out['lightmapRect']
                sw, sh = own_shadow_size(out['lightmapRect'])
                sm = dict(source=dominant['source'], size=(sw, sh), scale=(rw / sw, rh / sh), bias=(1 / sw, 1 / sh),
                          clone=True)
        else:
            with bt.measure('shapeLightmaps'):
                light = even_light(p, wall_box)
            if dominant and light:
                sm = piece_shadow(p, light['piece'], dominant['guid'], light)
        if dominant:
            shadow = dict(guid=dominant['guid'], export=shadow_map_export(g, p, walker, comp_new, sm) if sm else None,
                          uncloned=info.get('uncloned') or [])
        gone = item.get('gone') or []
        g.relocate(comp_new, component_data(g, walker, p, comp_old, comp_new, made[name], out, paint, matrix, light,
                                            shadow, plain=plain, gone=gone, faces=faces))
        if is_shell or is_model:
            # (a made shape's Materials: its skins', slot by slot; a model's, its slots' own instances)
            import native_copy
            ec = p.exports[comp_old - 1]
            g.relocate(comp_new, bytes(native_copy.set_object_array(
                walker, g, bytearray(g.export_data(comp_new)), legacy_props.props_start(p.data, ec, p.names) - ec['off'],
                'Materials', item['skinMaterials'])))
        if is_model and item['generated']['build'].get('breaks'):
            # (a model that breaks: its copy made a prop with its events, model_breaks.py)
            import model_breaks
            item['breaks'] = model_breaks.make(g, p, walker, item, comp_old, comp_new, made, dominant, matrix)
        if faces:
            # (its Materials: its donor's, then each face look's donor's, slot by slot: wall_faces.materials_list)
            import native_copy
            ec = p.exports[comp_old - 1]
            mats = wall_faces.materials_list(p.refs(p.effective(comp_old, 'Materials')),
                                             min(f['f']['offset'] for f in faces.values()), faces)
            g.relocate(comp_new, bytes(native_copy.set_object_array(
                walker, g, bytearray(g.export_data(comp_new)), legacy_props.props_start(p.data, ec, p.names) - ec['off'],
                'Materials', mats)))
        if item.get('materialSlots'):
            # (game materials named by their paths over its slots, and their destroyed materials: named_slots)
            g.relocate(comp_new, named_slots(g, walker, p, comp_old, comp_new, item['materialSlots'], plain))
        # a broken piece whose donor keeps its fragments: kept whole, its hole in its mesh (broken_made), or, asked to
        # break further, let go of them (F-138). A made slab's setting follows whether it holds, whatever its donor's:
        # on for one that holds, off for one that breaks in battle (the holding floors plan, B1 and B3)
        keeps = keeps_chunks(p, comp_old)
        holds = holds_in_battle(item)
        if item['generated']['kind'] == 'fracSlab':
            unkept, set_to = keeps and not holds, (holds if holds != keeps else None)
        else:
            custom = item.get('durability') is not None and not holds
            unkept = keeps and (custom or (bool(gone) and not item.get('whole')))
            set_to = False if unkept else None
        if set_to is not None:
            ec = p.exports[comp_old - 1]
            g.relocate(comp_new, allow_chunk_removal(g, walker, g.export_data(comp_new),
                                                     legacy_props.props_start(p.data, ec, p.names) - ec['off'], keep=set_to))
        if plain:
            records.append(dict(kind=item['generated']['kind'], copy=info['actor'], original=item['original'], openings=[],
                                group=0, retyped=retyped,
                                label=item.get('label'), mesh=made[name], meshName=name, bodySetup=made[name] + 1,
                                fragments=0, vertices=out['counts']['vertices'], triangles=out['counts']['triangles'],
                                solids=len(out['solids']), columns=0, painted=False, box=wall_box,
                                **({'skins': len(item['skinMaterials']), 'simpleCollision': simple_flags(item),
                                    'role': made_shell.role_of(item['generated']['shell']),
                                    'collides': made_shell.collision_mode(item['generated']['shell']) != 'none'}
                                   if is_shell else {}),
                                **(model_record(item, out) if is_model else {}),
                                lightmapRect=out['lightmapRect'],
                                light=(None if light is None else dict(kind='rect', rect=light['rect']) if light['kind'] == 'rect'
                                       else dict(kind='even', piece=light['piece'], light=round(light['light'], 4))),
                                shadowMap=shadow_record(p, shadow, sm)))
            continue
        slab = item['generated']['kind'] == 'fracSlab'
        # (a piece that holds has none: the natives take a fragment's health only through its columns, B1's L1; a
        # wall's posts are in none, Part D)
        held = {f for f, b in enumerate(out['fragments']) if b.get('post')}
        cols = [] if holds else made_columns(slab, boxes, [f['box'] for f in out['fragments']], matrix, grid, held)
        actor = info['actor']
        e = p.exports[item['original'] - 1]
        start = legacy_props.props_start(p.data, e, p.names) - e['off']
        b = bytearray(g.export_data(actor))
        parsed = frac_columns.fragment_columns(walker, b, start)
        if parsed is None:
            raise ValueError('%s saves no fragment columns to write over' % p.name(item['original']))
        field, old = parsed
        s0, e0 = old[0]['element']
        template_col = bytes(b[s0:e0])
        pieces = [column_element(g, walker, template_col, c) for c in cols]
        g.relocate(actor, native_copy.rebuilt(b, field, pieces))
        debris = {}
        if is_wall and not holds and not item.get('whole'):
            if decorations is None:
                import wall_debris
                decorations = wall_debris.Decorations(g, p, walker)
            body = frac_wall.solid_wall(item['resolved']['wall'])
            debris = decorations.wall(item['original'], actor, comp_new, out, matrix, gone, cols, body)
        lo, hi = (0.0, 0.0) if slab else frac_wall.extent(frac_wall.shaped(item['resolved']['wall']))
        holes = [] if slab else [world_box([o['x0'], o['x1'], lo, hi, o['z0'], o['z1']], matrix)
                                 for o in item['generated']['wall'].get('openings') or []]
        records.append(dict(kind=item['generated']['kind'], copy=actor, original=item['original'], openings=holes,
                            group=item.get('wallGroup') or 0, **debris,
                            label=item.get('label'), mesh=made[name], meshName=name,
                            bodySetup=made[name] + 1, fragments=out['counts']['fragments'],
                            vertices=out['counts']['vertices'], triangles=out['counts']['triangles'],
                            solids=len(out['solids']), columns=len(cols), painted=paint is not None,
                            broken=len(gone), **({'chunksLet': True} if unkept else {}),
                            **({'holds': True} if holds else {}), **({'posts': len(held)} if held else {}),
                            **({'faceLooks': [dict(face=X, mesh=f['donor']['mesh'], map=f['donor']['map'],
                                                   side=f['f']['side'], painted=f['paint'] is not None)
                                              for X, f in sorted(faces.items())]} if faces else {}),
                            **({'keptWhole': True} if item.get('whole') else {}), box=wall_box,
                            lightmapRect=out['lightmapRect'],
                            light=(None if light is None else dict(kind='rect', rect=light['rect']) if light['kind'] == 'rect'
                                   else dict(kind='even', piece=light['piece'], light=round(light['light'], 4))),
                            shadowMap=shadow_record(p, shadow, sm)))
    if decorations is not None:
        decorations.finish()
    bt.progress('Fitting shape components', len(built), len(built))
    return records
