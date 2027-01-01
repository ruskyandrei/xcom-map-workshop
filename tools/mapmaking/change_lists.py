"""A change list: what `mapmaker patch apply` makes of a project's working copy, written as data (JSON) by an agent.

    {"format": "mapmaker-changes", "version": 1,
     "project": "<the project's id>",
     "copy": {"sha256": "<the working copy's file, as mapmaker inspect gives it>", "revision": 7},
     "operation": "west-gate",
     "snap": "off",
     "changes": [
       {"op": "delete", "target": "added:2b0c...", "keepCover": true},
       {"op": "add", "ref": "gate", "piece": "FenceGate", "as": "base:XComLevelActor_311"},
       {"op": "move", "target": "group:a1b2c3d4", "by": [96, 0, 0]}]}

The list is tied to the project by its id and to the working copy it was written against by the copy's SHA-256 (and
its revision, when given): a copy changed since is a conflict, never a guess. `operation` names the list once and for
all: the same operation given again returns what it did and changes nothing, and the same name with other contents is
a conflict. Each change is one operation of OPERATIONS, its fields as the table says; a field no operation knows is
refused, so a misspelt one is never passed over. Places are game units (x, y across, z up; a tile is 96, a level 64),
turns degrees from +x toward +y unless a field says native units.

Targets name what a change acts on, as `mapmaker inspect` lists them: `added:<id>` (an added record by its id, or by its
output name), `base:<actor>` or `base:<map>:<actor>` (one of the base map's own things), `stream:<level>:<actor>`
(a mission level's object), `group:<id>`, `building:<id>`, `zone:<id>` (a landing zone), `mission:<n>` (an entry of
the missions list) and `ref:<name>` (what an earlier change of the same list made, by its `ref`). A target must name
exactly one thing; `was` ({field: value}, as inspect shows the fields) says what the change expects to find there, and
a target found otherwise is a conflict.

Snap is the editor's setting, for the whole list: `off` (the default: every value as given, to 1/10,000 unit), `fine`
(moves in steps of 24 units, turns of 15 degrees) or `tile` (whole tiles across, levels up, quarter turns). A step is
taken on the amount moved or turned from where the thing stood, as the editor's drag and typed values take it, and
every value a step changed is said. A thing the game keeps per tile (a spawn point, a diagonal cover mark) moves by
whole tiles and levels whatever the snap: an amount that is not whole tiles is refused with the reason.

Nothing here reads a file or asks a server: `parse` checks a list's form and gives a ChangeList; the operations
themselves are change_ops.py's.
"""
import hashlib
import json
import math
import re

from patch_ops import PatchError

FORMAT, VERSION = 'mapmaker-changes', 1
OPERATION_ID = re.compile(r'[A-Za-z0-9][A-Za-z0-9._-]{0,63}')       # (a file's name in the map's edits folder)
PROJECT_ID = re.compile(r'[0-9a-f]{8}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{4}-[0-9a-f]{12}')
SHA256 = re.compile(r'[0-9a-f]{64}')
REF = re.compile(r'[A-Za-z][A-Za-z0-9_.-]{0,47}')
TOP = ('format', 'version', 'project', 'copy', 'operation', 'snap', 'changes', 'note')

# The editor's snap settings (tools/viewer/web/snap_steps.js SNAP_STEPS: the steps across, up and of a turn; 0 is
# continuous); a test reads the page's table and holds this one to it.
SNAP_STEPS = {'off': dict(across=0, up=0, turn=0), 'fine': dict(across=24, up=24, turn=15), 'tile': dict(across=96, up=64, turn=90)}
TILE_STEPS = SNAP_STEPS['tile']       # the least step of a thing the game keeps per tile (snap_steps.js snapInForce)


# ---- the operations: their fields, read by the parser and said by the help ----------------------------------------

# a field's kind: what the parser takes for it
KINDS = {
    'target': 'a target (added:<id>, base:<actor>, group:<id>, building:<id>, zone:<id>, mission:<n>, ref:<name>)',
    'targets': 'a list of targets',
    'xyz': '[x, y, z]: three numbers',
    'size': '[x, y, z] or null',
    'number': 'a number',
    'degrees': 'degrees, from +x toward +y',
    'durability': '"default", "indestructible" or an integer from 1 to 2147483647 HP',
    'bool': 'true or false',
    'text': 'text',
    'ref': 'a name (a letter, then letters, digits and _ . -), which later changes target as ref:<name>',
    'object': 'a record',
    'list': 'a list of one or more',
    'tile': '[i, j] or [i, j, level]: a tile of the map\'s grid, fractions kept',
    'pair': '[a, b]: two numbers',
    'array': 'a list (it may be empty)',
    'entries': 'a list (it may be empty), or null',
    'material': 'a game material\'s path, Package.Group.Name, a material from pictures {asset, revision}, or null',
    'trims': 'none, A or B (a side of its own look), {look, side} (a side of another look: its mesh, or the look\'s name or '
             'words), or null (those of what the face shows)',
}

TARGET_FIELD = ('target', 'target', 'what the change acts on')
DURABILITY = ('durability', 'durability', 'HP per fragment. Custom HP lets a held slab break')
WAS = ('was', 'object', 'the values the target is expected to have now ({field: value}, as inspect shows them): found '
       'otherwise, the list is a conflict')
STROKE_HELP = ('{"op":"paint","source":{"asset":"sand","revision":1},"paths":[[[48,96],[600,384]]],"size":[192,192]}. '
               'For one ground piece choose source from mapmaker looks material --on paint ({"game":"Package.Group.Name"}) '
               'or --mine. Optional mapping {"mode":"size","u":192,"v":192,"turn":0}. Reuse a saved layer by id. '
               'Brush pictures are opaque. Animation, transparency and glow are omitted. '
               'Defaults are ellipse, [192,192] diameters, turn 0 degrees, strength 1, hardness 0.5. '
               'Or use shape rectangle. Original terrain blends have layers earth, grass and leaves. Optional seed, '
               'variation {"amount":0.4,"size":48}, scatter {"spacing":96,"jitter":0.2,"offset":0}. '
               'Omit layer for erase and smooth. Smooth one top at a time without scatter (spacing defaults to 12). '
               'Fill takes op and source or layer. On a painted native or tiled piece use {"op":"detail","detail":"fine"} '
               'to change output detail. Options are coarse, standard or fine. '
               'Reset takes just {"op":"reset"}.')


class Operation:
    """One operation's form: its increment of the plan, what it does, its fields [(name, kind, words)], those it
    needs, and the groups of fields of which exactly one is given."""

    def __init__(self, stage, does, fields, required=(), one_of=()):
        self.stage, self.does, self.fields = stage, does, list(fields)
        self.required, self.one_of = tuple(required), [tuple(g) for g in one_of]
        self.kinds = {name: kind for name, kind, _ in self.fields}


OPERATIONS = {
    'move': Operation('7a', 'Move a thing to a place or by an amount: an added piece (with the parts of its copied '
                      'assembly), one of the map\'s own pieces (with the rest of the map\'s assembly it is in), a group '
                      '(every member, buildings among them), a building (its floor boxes), a spawn point (by whole tiles '
                      'across and levels up: the game keeps it per tile), a no-spawn volume (its box), a landing zone. A '
                      'piece in a group moves with its group: target the group, or ungroup it first.',
                      [TARGET_FIELD, ('to', 'xyz', 'where the target\'s place goes (a group\'s or building\'s: its first '
                                      'member\'s place, as inspect gives it)'),
                       ('by', 'xyz', 'how far it moves'), WAS],
                      required=('target',), one_of=[('to', 'by')]),
    'rotate': Operation('7a', 'Turn a thing about the vertical: a piece (an assembly about its pivot part), or a group about '
                        '`about` (default: the middle of its members\' places; a group holding a building turns by '
                        'quarter turns only), a spawn point, a landing zone (by quarter turns: it faces north, east, south '
                        'or west).',
                        [TARGET_FIELD, ('yaw', 'degrees', 'its turn after (a piece\'s own yaw)'),
                         ('by', 'degrees', 'how far it turns'), ('about', 'xyz', 'the point a group turns about'), WAS],
                        required=('target',), one_of=[('yaw', 'by')]),
    'resize': Operation('7a', 'Size or mirror a copy of a piece or one of the map\'s pieces: `sizeBy` [x, y, z] over the '
                        'actor\'s own scale in its own axes, none zero, a negative one mirroring (exact: Snap steps '
                        'lengths, not this multiplier); null takes the size back to the piece\'s own. A cover block is '
                        'sized by cover-set.',
                        [TARGET_FIELD, ('sizeBy', 'size', 'the multiplier, or null'), WAS], required=('target', 'sizeBy')),
    'delete': Operation('7a', 'Delete a thing as the editor deletes it: an added piece with the parts of its copied '
                        'assembly, one of the map\'s pieces (the core of a map\'s assembly takes the whole assembly), a '
                        'group with its members, a building, a spawn point, a landing zone, a cover block. It leaves its '
                        'groups. A breakable piece a cover block stands '
                        'for may not leave the block standing alone unless `keepCover` says so (or the list deletes the '
                        'block too, or pairs it again).',
                        [TARGET_FIELD, ('keepCover', 'bool', 'leave a cover block that stood for it as it is'), WAS],
                        required=('target',)),
    'add': Operation('7a', 'Add a copy of a game piece, resolved as a generator resolves it (a library name, or '
                     '"<map>:<actor>"), placed by its pivot (`at`), by its box\'s middle on a tile (`tile`, as '
                     'd.at_tile), or where a target stands (`as`: its place and turn, so a replacement takes the place '
                     'of what it replaces).',
                     [('ref', 'ref', 'a name for what is made'), ('piece', 'text', 'the piece: a library name or <map>:<actor>'),
                      ('prefer', 'text', 'a map whose own placing of the piece to take (as ctx.sources.name(..., prefer=))'),
                      ('at', 'xyz', 'its pivot\'s place'), ('tile', 'tile', 'the tile its box\'s middle stands on'),
                      ('z', 'number', 'with tile: its box\'s bottom (default: the grid\'s bottom)'),
                      ('as', 'target', 'take this target\'s place and turn'),
                      ('deg', 'degrees', 'its turn (default 0, or the `as` target\'s)'),
                      ('flags', 'object', 'its flags {walking, cover, sight, floor, mouse: true or false}'),
                      ('state', 'text', 'damaged or destroyed: a prop built already broken'),
                      ('durability', 'durability', 'applies to the first piece of an assembly'),
                      ('sizeBy', 'size', 'its size over its actor\'s own scale')],
                     required=('piece',), one_of=[('at', 'tile', 'as')]),
    'replace': Operation('7a', 'Delete the targets and add the pieces of `with` (each an add change without `op`) as one '
                         'change: an `as` in them may name a target being replaced.',
                         [('targets', 'targets', 'what is replaced'), ('with', 'list', 'the add changes that take its place'),
                          ('keepCover', 'bool', 'as delete\'s')],
                         required=('targets', 'with')),
    'flags': Operation('7a', 'Set a piece\'s flags as the editor\'s Flags panel does: each of walking, cover, sight, floor, '
                       'mouse true or false, or null to take it back to the piece\'s own. For a copied or base piece, '
                       'flags.hidesWithFloor true requests inclusion in its building floor cutaway. False or null restores '
                       'automatic listing. This leaves the walkable floor setting alone.',
                       [TARGET_FIELD, ('flags', 'object', '{role: true, false or null}'), WAS], required=('target', 'flags')),
    'group': Operation('7a', 'Group two or more things (pieces, lights, buildings, groups), as Ctrl+G does: each leaves '
                       'the group it was in. With `together` enabled, linked props share damage. A block needs '
                       'a breakable prop directly in this group. A drawn wall alone leaves the block in place.',
                       [('ref', 'ref', 'a name for the group'), ('members', 'targets', 'what the group holds'),
                        ('together', 'bool', 'break together and switch off lights, effects and sounds when a prop is destroyed (default false)')], required=('members',)),
    'ungroup': Operation('7a', 'End a group, as Ungroup does: its members take its place in the group that held it.',
                         [TARGET_FIELD, WAS], required=('target',)),
    'pair-cover': Operation('7a', 'Make a cover block and the breakable pieces it gives cover for a group of their own that '
                            'breaks together, so the block goes when they break. Use props. Walls cannot remove blocks.',
                            [('block', 'target', 'the cover block'), ('pieces', 'targets', 'the breakable pieces')],
                            required=('block', 'pieces')),
    'cover': Operation('7a', 'Add an invisible cover block, as a generator\'s d.cover and the editor\'s Add panel make one: '
                       '`kind` low or high (cover), block (a blocker: it stops movement and gives no cover) or floor (an '
                       'invisible floor to stand on, its top at its place); its corner at `at` or on a tile\'s low corner '
                       '(`tile`), `size` across from that corner along its own x and y, `heights` below and above its floor '
                       '(a floor takes none), turned `deg` about its corner. Minimum width, depth and block height are 8 units. Pair '
                       'it with the breakable pieces it stands for by pair-cover (block ref:<its ref>).',
                       [('ref', 'ref', 'a name for the block'), ('kind', 'text', 'low, high, block or floor'),
                        ('at', 'xyz', 'its corner, on its floor'), ('tile', 'tile', 'the tile whose low corner is its corner'),
                        ('z', 'number', 'with tile: its floor\'s height (default: the level\'s bottom)'),
                        ('size', 'pair', '[x, y]: units across from its corner'),
                        ('heights', 'pair', '[bottom, top] about its floor (default: low -12 to 84, high and block -12 to 96)'),
                        ('deg', 'degrees', 'its turn about its corner')],
                       required=('kind', 'size'), one_of=[('at', 'tile')]),
    'cover-split': Operation('8', 'Split a standalone blocker along its local x or y axis. Both segments must be at least 8 units.',
                             [TARGET_FIELD, ('axis', 'text', 'x or y'), ('at', 'number', 'distance from its low corner'),
                              ('gap', 'number', 'optional opening after the cut'), ('ref', 'ref', 'the second segment'), WAS],
                             required=('target', 'axis', 'at')),
    'cover-set': Operation('7a', 'Size or retype a cover block, a blocker or an invisible floor, as its handles and the piece '
                           'panel do: `size` across from its corner (the corner stays: its +x and +y sides move), `heights` '
                           'about its floor, `kind` (low, high or block: a floor stays a floor), or `box`, its box in the '
                           'world, for one standing square to the grid (its corner and size across, and its heights about '
                           'its floor, which stays). A blocker shortened leaves a gap; a cover change makes the rest of it. '
                           'Held to the compiler\'s rule; with snap on, each side moves in the setting\'s steps from where it '
                           'stood.',
                           [TARGET_FIELD, ('kind', 'text', 'low, high or block'), ('size', 'pair', '[x, y]: units across from its corner'),
                            ('heights', 'pair', '[bottom, top] about its floor'),
                            ('box', 'list', '[x0, y0, z0, x1, y1, z1]: its box in the world (not with size or heights)'), WAS],
                           required=('target',)),
    'light': Operation('7b', 'Add a light made from the editor\'s recipe (point or spot), its values the recipe\'s but those given, '
                       'held to the compiler\'s ranges. A spot points down unless `pitch` and `deg` turn it.',
                       [('ref', 'ref', 'a name for the light'), ('kind', 'text', 'point (the default) or spot'),
                        ('at', 'xyz', 'its place'), ('color', 'list', '[r, g, b], 0 to 255'),
                        ('brightness', 'number', '0 to 100'), ('radius', 'number', '1 to 16384'),
                        ('falloffExponent', 'number', '0.1 to 64, lower values keep the light brighter farther from the source'),
                        ('innerConeAngle', 'number', 'a spot\'s, 0 to 89'),
                        ('outerConeAngle', 'number', 'a spot\'s, 0 to 89.99'), ('enabled', 'bool', 'on (default true)'),
                        ('pitch', 'degrees', 'a spot\'s tilt (-90: straight down)'), ('deg', 'degrees', 'a spot\'s turn')],
                       required=('at',)),
    'values': Operation('7b', 'Set a light\'s values (color, brightness, radius, falloffExponent, cone angles, enabled), an '
                        'effect\'s (scale, startsOn, parameters, follow) or a sound\'s (radiusMin, radiusMax, volume, pitch, '
                        'startsOn) or a spawn point\'s (a pod\'s commander, secondary, use; a Meld point\'s difficulty, '
                        'destroyedOnTurn, spawnGroup; a no-spawn volume\'s aliens, civilians), the project\'s or the map\'s '
                        'own; null takes a value back to its own. A map\'s light the '
                        'editor shows as view only (the sun, a baked area light, one Kismet names) is refused with why.',
                        [TARGET_FIELD, ('values', 'object', '{name: value or null}'), WAS], required=('target', 'values')),
    'effect': Operation('7b', 'Add a copy of a map\'s effect or ambient sound (the map prepared here), as the '
                        'editor copies one.',
                        [('ref', 'ref', 'a name for the copy'), ('from', 'text', '<map>:<actor> (Emitter_77, AmbientSound_3)'),
                         ('at', 'xyz', 'its place'), ('deg', 'degrees', 'its turn'), ('scale', 'number', 'an effect\'s size')],
                        required=('from', 'at')),
    'wall': Operation('7b', 'Add a wall made from numbers in a wall look (mapmaker looks wall), drawn from `at` toward `deg` '
                      'for `length`, as a generator\'s d.wall makes it.',
                      [('ref', 'ref', 'a name for the wall'), ('look', 'text', 'the look\'s name or words'),
                       ('at', 'xyz', 'its start'), ('deg', 'degrees', 'the way it runs'), ('length', 'number', 'how long'),
                       ('height', 'number', 'its top (default 256)'), ('thick', 'number', 'to each side of its line (default 8)'),
                       ('bottom', 'number', 'its bottom about `at` (default -16)'),
                       ('openings', 'array', '[{x0, x1, z0, z1}] along it'), ('sides', 'object', 'what each face shows'), DURABILITY,
                       ('materials', 'object', '{zone: a game material\'s path, or {asset, revision}}: A, B (a face\'s surface), A.band, B.band, '
                                               'A.trim, B.trim (a face\'s trims alone), trim (its top and the trims no face names), inside '
                                               '(mapmaker looks material --on wall)'),
                       ('trims', 'object', '{face: none, A or B (a side of its own look), {look, side} (another look\'s), or null}: '
                                           'each face\'s trims apart from what it shows'),
                       ('fragments', 'text', 'smaller or larger pieces than its look\'s, or null (its look\'s)')],
                      required=('look', 'at', 'length')),
    'slab': Operation('7b', 'Add a floor or roof made from numbers in a slab look, `size` from its corner `at`.',
                      [('ref', 'ref', 'a name for the slab'), ('look', 'text', 'the look\'s name or words'),
                       ('at', 'xyz', 'its corner'), ('size', 'pair', '[sx, sy]'), ('holes', 'array', '[{x0, x1, y0, y1}]'),
                       ('z0', 'number', 'its plate\'s bottom about `at` (default -2)'), ('z1', 'number', 'its top (default 2)'), DURABILITY,
                       ('materials', 'object', '{zone: a game material\'s path, or {asset, revision}}: top (with its edges), underside (mapmaker '
                                               'looks material --on floor)')],
                      required=('look', 'at', 'size')),
    'ground': Operation('7b', 'Add ground made from numbers in a ground look, `size` from its corner `at`.',
                        [('ref', 'ref', 'a name for it'), ('look', 'text', 'the look\'s name or words'),
                         ('shape', 'text', 'patch (the default), block, ramp or rock'), ('at', 'xyz', 'its corner'),
                         ('size', 'pair', '[sx, sy]'), ('deg', 'degrees', 'its turn'), ('z0', 'number', 'default -5'),
                         ('z1', 'number', 'default 3'),
                         ('materials', 'object', '{"top": a game material\'s path, or {asset, revision}}: its top and sides (mapmaker looks material '
                                                 '--on ground)')],
                        required=('look', 'at', 'size')),
    'shell': Operation('7b', 'Add a made shape (the shape tools\' numbers) cloned from a plain piece, checked by the '
                       'compiler\'s own rule.',
                       [('ref', 'ref', 'a name for it'), ('donor', 'text', 'the plain piece: a library name or <map>:<actor>'),
                        ('shell', 'object', 'its numbers'), ('at', 'xyz', 'its frame\'s place'), ('deg', 'degrees', 'its turn')],
                       required=('donor', 'shell', 'at')),
    'shell-collision': Operation('7b', 'Replace only a made shape\'s collision in its local coordinates. Keeps the drawing, '
                                 'place, flags, id and groups. Check cover and routes on a new build.',
                                 [TARGET_FIELD, ('collision', 'object', 'the complete collision record, e.g. mode given with '
                                                 'solids, each a box [x0,x1,y0,y1,z0,z1] or a hull of [x,y,z] points'), WAS],
                                 required=('target', 'collision')),
    'model': Operation('7b', 'Add a model of the workspace\'s assets (mapmaker asset list), its pivot at `at`, checked '
                       'by the compiler\'s own rule and against the workspace\'s assets. It breaks in battle as its asset '
                       'says (mapmaker asset show), or stays whole.',
                       [('ref', 'ref', 'a name for it'), ('asset', 'text', 'the asset\'s id'), ('at', 'xyz', 'its pivot\'s place'),
                        ('deg', 'degrees', 'its turn'), ('scale', 'size', 'its placement\'s own scale on the asset\'s size, each '
                                                         '0.01 to 100 across, a negative one mirroring that axis'),
                        ('flags', 'object', 'its flags {walking, cover, sight, floor, mouse: true or false}, over the asset\'s'),
                        ('durability', 'durability', 'over its asset\'s hit points, where its asset breaks'),
                        ('state', 'text', 'destroyed: built broken, as its asset\'s wreck alone or nothing (damage sets it '
                                          'on one placed)')],
                       required=('asset', 'at')),
    'model-set': Operation('7b', 'Set a placed model\'s asset (another of the workspace\'s, at its current revision) or '
                           'its scale (null: the asset\'s size alone). Keeps its place, turn, flags, id and groups.',
                           [TARGET_FIELD, ('asset', 'text', 'the asset\'s id'),
                            ('scale', 'size', '[sx, sy, sz] (a negative one mirrors), or null'), WAS],
                           required=('target',)),
    'made': Operation('7b', 'Set numbers of a made wall, floor or ground in the free form (x0..z1, tall, openings, holes, '
                      'sides, mapping, shape, look, points, materials; a wall\'s fragments, smaller or larger pieces than its '
                      'look\'s); null takes one out. Held to the compiler\'s free form. On ground, setting look to a '
                      'catalogue name or a material path from mapmaker looks ground chooses a look for a plain patch. '
                      'Use mapmaker prepare first if the workspace piece library has not been scanned.',
                      [TARGET_FIELD, ('set', 'object', '{number: value or null}'), WAS], required=('target', 'set')),
    'paint': Operation('P2b', 'Paint over the selected material on a patch, block or ramp below 60 degrees. '
                       'The first stroke converts a tile-drawn version 2 '
                       'piece to free-form version 5 at the same size. Use an added target or an earlier ground ref. '
                       'Inspect local XY bounds with mapmaker paint inspect. On ramps X runs by distance uphill from x0. '
                       'On Balcony Low floors use char, on Pier AWH Floor Sub clean. Neither accepts smooth. '
                       'For a ground shell choose its chart and use shell-local XY. '
                       'Snap steps diameters and turns and moves relative to the first hit. '
                       'On the editable New map patch added:starter-ground use local XY and a brush picture. '
                       'On legacy LWR starter:ground use world XY and stroke {"op":"assign"} before painting. '
                       'Reset keeps the assignment. {"op":"reset","restore":true} restores stock ground.',
                       [TARGET_FIELD, ('targets', 'targets', 'joined native tops with matching mapping, in the first top\'s local frame'),
                        ('stroke', 'object', STROKE_HELP), WAS,
                        ('chart', 'text', 'one ground shell chart id from paint inspect, such as part:0:skin:0:top'),
                        ('palette', 'object', 'single piece. For Rock Plateaus use {"mode":"tiled","layers":[{"id":"earth",'
                         '"source":{"asset":"gravel","revision":1}}]}. On flat GroundForest use mode baked, layers grass, '
                         'earth and optionally leaves, each with optional source and size mapping. To change just the '
                         'palette on painted ground use stroke {"op":"palette"}.'),
                        ('assign', 'bool', 'assign the starter palette and apply the first stroke together')],
                       required=('stroke',), one_of=[('target', 'targets')]),
    'material': Operation('7b', 'Apply a material directly to a made wall, floor, roof or ground shape. '
                          'A plain piece uses its default look. Use both for both wall faces, A or B for one. '
                          'Each face includes its band unless you set A.band or B.band separately. '
                          'A.trim and B.trim cover individual trims. Use trim for the top and remaining trims, '
                          'inside for the faces a break shows. A floor or roof takes top (including edges) '
                          'and underside. Ground takes top (including sides). Use mapmaker check project to '
                          'find unavailable game materials. Those zones keep the original material.',
                          [TARGET_FIELD, ('zone', 'text', 'both, A or B on a wall, top on other pieces, or a detail zone'),
                           ('material', 'material', 'game path (mapmaker looks material --on wall|floor|ground), '
                            '{asset, revision} (mapmaker looks material --mine), or null to restore the original'),
                           ('mapping', 'object', 'its own texture mapping (as a made piece\'s surface: mode size, fit or count, '
                                                 'modeV, u, v, world...): by default a tiling one is laid at its repeat, '
                                                 'aligned to the world'), WAS],
                          required=('target', 'zone', 'material')),
    'apply-look': Operation('7b', 'Give made walls a saved look of the workspace\'s assets (mapmaker asset list --type look; '
                            'mapmaker asset new look keeps one): each wall takes every field of the look (its faces, trims, '
                            'body, mapping and the zones\' materials) and keeps its own size, place, gaps and break '
                            'pattern; a wall becomes a copy of the look\'s base look\'s donor where its base look changes. '
                            'What does not fit (a face of another look the wall is too thin for) is said and given as near '
                            'as it can be. Each wall holds its own copy: the look changed or deleted later changes none.',
                            [('targets', 'targets', 'the made walls'), ('look', 'text', 'the saved look\'s id')],
                            required=('targets', 'look')),
    'trims': Operation('7b', 'Set what a made wall\'s face\'s trims are apart from what it shows: none (the face flat from its '
                       'foot to its top on its plane, the wall that much thinner there; its collision and cover its look\'s), '
                       'A or B (a side of its own look), {look, side} (a side of another look, its mesh or the look\'s name, '
                       'whose map the Build brings), or null (those of what the face shows). A material on them alone is the '
                       'material operation\'s zone A.trim or B.trim.',
                       [TARGET_FIELD, ('face', 'text', 'A or B'), ('trims', 'trims', 'none, A, B, {look, side} or null'), WAS],
                       required=('target', 'face', 'trims')),
    'opening': Operation('7b', 'Move an opening of a made wall along it and up (or a hole of a made floor across), or set '
                         'its edges; the list\'s snap steps a move.',
                         [TARGET_FIELD, ('index', 'number', 'which opening, from 0'), ('by', 'pair', '[along, up] (a hole: [x, y])'),
                          ('to', 'object', '{x0, x1, z0, z1} (a hole: {x0, x1, y0, y1})'), WAS],
                         required=('target', 'index'), one_of=[('by', 'to')]),
    'building': Operation('7b', 'Add a building the Build makes from nothing: its floors, each a list of boxes [x0, y0, z0, x1, '
                          'y1, z1] in game units, floor 0 first.',
                          [('ref', 'ref', 'a name for it'), ('name', 'text', 'its name'), ('kind', 'text', 'building or ufo'),
                           ('floors', 'list', '[[box, ...], ...]'), ('cursorFloors', 'bool', 'its floors are the cursor\'s')],
                          required=('floors',)),
    'floors': Operation('7b', 'Set a building\'s floor boxes: its floors, each a list of boxes, floor 0 first.',
                        [TARGET_FIELD, ('floors', 'list', '[[box, ...], ...]'), WAS], required=('target', 'floors')),
    'merge-buildings': Operation('7b', 'Make two of the project\'s buildings one: each floor of `keep` takes the boxes of the '
                                 'same floor of `fold`.',
                                 [('keep', 'target', 'the building kept'), ('fold', 'target', 'the building folded into it'),
                                  ('name', 'text', 'the merged building\'s name')], required=('keep', 'fold')),
    'paste': Operation('7b', 'Paste a prefab of the workspace\'s library as the editor pastes it: the page pastes it into a '
                       'disposable copy of the candidate, and what it made (pieces, links, buildings, the prefab\'s group) '
                       'is taken in only when every piece was placed. `at` is where the prefab\'s own corner goes; with '
                       '`corner` (default) and whole quarter turns, the turned footprint\'s low corner.',
                       [('ref', 'ref', 'a name for what the paste made (its group)'), ('prefab', 'text', 'the prefab\'s name or id'),
                        ('at', 'xyz', 'where its corner goes'), ('tile', 'tile', 'the tile its corner goes on'),
                        ('z', 'number', 'with tile: the height of the ground there'), ('deg', 'degrees', 'its turn'),
                        ('corner', 'bool', 'turned about its footprint\'s corner (default true)')],
                       required=('prefab',), one_of=[('at', 'tile')]),
    'spawn': Operation('7c', 'Add a copy of one of the map\'s pods or Meld points, as the Spawns view copies one: on the '
                       'tile asked, by whole tiles from its template, at its height above its own floor. A pod is copied '
                       'only when plain (not the commander\'s, a secondary pod, of a forced type or linked).',
                       [('ref', 'ref', 'a name for the copy'), ('from', 'target', 'the pod or Meld point copied (base:<actor>)'),
                        ('tile', 'tile', 'its tile, whole numbers (and level)'), ('deg', 'degrees', 'its turn (default: its template\'s)'),
                        ('spawn', 'object', 'its own values')],
                       required=('from', 'tile')),
    'volume': Operation('7c', 'Add a no-spawn volume over a box, a copy of one of the map\'s (`from`) or a new one; placed '
                        'freely, as the editor places one. To bring one from another map, omit `from` and supply the '
                        'destination box and both spawn switches.',
                        [('ref', 'ref', 'a name for it'), ('box', 'list', '[x0, y0, z0, x1, y1, z1]'),
                         ('from', 'target', 'the map\'s volume copied'), ('spawn', 'object', '{aliens, civilians: true or false}')],
                        required=('box',)),
    'box': Operation('7c', 'Set a no-spawn volume\'s box, the project\'s or one of the map\'s.',
                     [TARGET_FIELD, ('box', 'list', '[x0, y0, z0, x1, y1, z1]'), WAS], required=('target', 'box')),
    'zone': Operation('7c', 'Add a landing zone, held to the editor\'s rule for one (spawns.valid_zone, the page\'s twin): '
                      'a mission level is ticked on one zone at most.',
                      [('ref', 'ref', 'a name for it'),
                       ('at', 'xyz', 'exact location, 64 units above ground. For a game tile centre see mapmaker api landing_location'),
                       ('direction', 'text', 'north (default), east, south or west'),
                       ('kind', 'text', 'normal (default), inside, alternate, noEvac or default. Inside moves the squad back '
                        'three tiles and can leave the front soldier outside the evacuation area'),
                       ('missionType', 'text', 'a mission type it is for'), ('councilType', 'text', 'a council type it is for'),
                       ('mission', 'list', 'the mission levels that land at it'), ('flight', 'text', '01 to 08'),
                       ('alternate', 'object', '{location, direction}: an alternate zone\'s second place')],
                      required=('at',)),
    'zone-set': Operation('7c', 'Set a landing zone\'s fields (direction, kind, missionType, councilType, mission, flight, '
                          'alternate, other, lwr, ew); null takes one out. move and rotate place it.',
                          [TARGET_FIELD, ('set', 'object', '{field: value or null}'), WAS], required=('target', 'set')),
    'intro': Operation('7c', 'Choose the landing intro for all zones. Rope works with dropship and fast-rope intros. '
                       'It follows a distinct Long War evac on a project zone and falls back to landing 1. '
                       'Missions with their own landing keep it. Default restores saved Skyranger settings.',
                       [('kind', 'text', 'rope or default')], required=('kind',)),
    'diagonal': Operation('8', 'Replace, remove or restore diagonal cover on one whole tile.',
                          [('tile', 'tile', 'whole tile and level'), ('toward', 'list', 'corner pairs [sx, sy], each sign -1 or 1'),
                           ('low', 'array', 'the half-cover subset of toward'), ('action', 'text', 'remove or restore')],
                          required=('tile',), one_of=[('toward', 'action')]),
    'exalt': Operation('8', 'Place a hold area with its group, operative, radar or reinforcement from mapmaker features.',
                       [TARGET_FIELD, ('tile', 'tile', 'whole tile and level, low corner for a hold area'),
                        ('size', 'xyz', 'hold width and depth in tiles, height in levels (default donor footprint, four levels)'),
                        ('floor', 'number', 'exact floor height for a tile placement, default level bottom'),
                        ('values', 'object', 'turnsToCapture for a hold or array for an extraction radar'),
                        ('reset', 'bool', 'restore the original object and its group')], required=('target',),
                       one_of=[('tile', 'reset')]),
    'exalt-copy': Operation('8', 'Copy a reinforcement point into one listed wave set or place an additional radar array.',
                            [TARGET_FIELD, ('tile', 'tile', 'whole tile and level'), ('floor', 'number', 'surface height'),
                             ('ref', 'ref', 'a name for the new copy'), ('stage', 'object', 'drop-in {system, set} from features'),
                             ('array', 'number', 'radar array number from features')],
                            required=('target', 'tile'), one_of=[('stage', 'array')]),
    'exalt-clear': Operation('8', 'Clear hold areas, operative starts, radars and reinforcements on one selected EXALT '
                             'level. Keep its landing, evac and cleanup. Place required parts again in this change list.',
                             [('level', 'text', 'level name with layout kept or added in mapmaker features <key> exalt --json')],
                             required=('level',)),
    'exalt-cleanup': Operation('8', 'Set the EXALT dressing policy and actor exceptions.',
                               [('mode', 'text', 'game or keep'), ('actors', 'object', 'full actor paths to keep, remove or null to reset')]),
    'patch-level': Operation('8', 'Change switches on one Long War patch level. Other switches stay as saved.',
                             [('level', 'text', 'level name'), ('enabled', 'bool', 'stream the level'),
                              ('script', 'bool', 'run the script'), ('skip', 'array', 'replace disabled change IDs, [] to clear')],
                             required=('level',)),
    'patch-part': Operation('8', 'Move or delete a patch piece, ladder or rework area. Resize an area by radius.',
                            [TARGET_FIELD, ('at', 'xyz', 'world location or centre'), ('yaw', 'degrees', 'piece yaw'),
                             ('radius', 'number', 'area reach in game units'), ('action', 'text', 'delete or restore')],
                            required=('target',)),
    'durability': Operation('8', 'Set durability in battle for one destructible prop, door, fracturing piece, made wall '
                            'or slab. HP applies to each fragment on a fracturing piece. Custom HP lets a held slab break. '
                            'Use "default" to remove the override. Check defaultDurability with mapmaker inspect.',
                            [TARGET_FIELD, ('value', 'durability', 'changes only the selected piece'), WAS], required=('target', 'value')),
    'damage': Operation('8', 'Set initial damage for a base piece or a copy. Break needs a mesh or material change. '
                        'If the piece disappears (look "gone"), use delete for a standalone piece. '
                        'Deleting an assembly member removes the whole assembly. A placed model takes destroyed or '
                        'restore: built broken, it is its asset\'s wreck alone (or nothing where it leaves none), and one '
                        'whose asset stays whole is refused.',
                        [TARGET_FIELD, ('state', 'text', 'damaged, destroyed or restore'), WAS], required=('target', 'state')),
    'missions': Operation('7c', 'The missions the map serves, as the Missions window lists them: `set` the whole list (null: '
                          'every one of the base map\'s), or `add` entries and `drop` positions of the list as it is. An '
                          'entry is one of the base map\'s missions, {"record": n}, or an added kind, {"kind": ...} (with '
                          '"ship" for a UFO kind). Use features <key> council --json for optional Council kinds. '
                          'These need a compatible Variant and Replace.',
                          [('set', 'entries', 'the whole list, or null'), ('add', 'list', 'entries to add'),
                           ('drop', 'list', 'positions of the list to take out (from 0)')]),
}


def described(name):
    """An operation's help: its line and its fields."""
    op = OPERATIONS[name]
    lines = ['%s: %s' % (name, op.does)]
    for field, kind, words in op.fields:
        need = ' (needed)' if field in op.required else ''
        lines.append('    %s: %s%s; %s' % (field, KINDS[kind].split(':')[0] if kind != 'target' else 'a target', need, words))
    for group in op.one_of:
        lines.append('    one of: %s' % ', '.join(group))
    return lines


def help_text():
    """The change list's form and every operation, made from OPERATIONS, for `mapmaker patch apply --help`."""
    out = ['A change list is one JSON object:',
           '  {"format": "%s", "version": %d, "project": <id>, "copy": {"sha256": <hash>, "revision": <n>},' % (FORMAT, VERSION),
           '   "operation": <a name of this list>, "snap": "off" | "fine" | "tile", "changes": [{"op": <operation>, ...}, ...]}',
           'mapmaker inspect <key> gives the project id, the copy\'s sha256 and revision, and every target.',
           'Targets: added:<id>, base:<actor>, stream:<level>:<actor>, group:<id>, building:<id>, zone:<id>, mission:<n>, '
           'ref:<name> (made earlier in the list). Places in game units, turns in degrees. Each change may carry "note".',
           'Operations:']
    for name in OPERATIONS:
        out += ['  ' + line for line in described(name)]
    return '\n'.join(out)


# ---- the parser ---------------------------------------------------------------------------------------------------

class ChangeList:
    """A change list read and checked for its form: `project`, `sha256` and `revision` of the copy it expects (revision
    None when not given), `operation`, `snap` (its steps: SNAP_STEPS's), `changes` (the operations' records) and
    `digest`, the SHA-256 of the list's canonical JSON (what tells a retry from another list under the same name)."""

    def __init__(self, value):
        self.value = value
        self.project, self.operation = value['project'], value['operation']
        self.sha256, self.revision = value['copy']['sha256'], value['copy'].get('revision')
        self.snap_name = value.get('snap', 'off')
        self.snap = SNAP_STEPS[self.snap_name]
        self.changes = value['changes']
        self.digest = canonical_digest(value)


def canonical_digest(value):
    return hashlib.sha256(json.dumps(value, sort_keys=True, separators=(',', ':'), ensure_ascii=False).encode('utf-8')).hexdigest()


def _refuse(where, words):
    raise PatchError('%s: %s' % (where, words), 'usage')


def _number(v):
    return isinstance(v, (int, float)) and not isinstance(v, bool) and math.isfinite(v)


def check_field(where, kind, value):
    """A field's value held to its kind (KINDS); a refusal names the field's place in the list."""
    if kind == 'target':
        if not isinstance(value, str) or ':' not in value:
            _refuse(where, 'a target is <kind>:<name> (%s), not %s' % (KINDS['target'], json.dumps(value)[:80]))
    elif kind == 'targets':
        if not isinstance(value, list) or not value:
            _refuse(where, 'a list of one or more targets')
        for k, v in enumerate(value):
            check_field('%s[%d]' % (where, k), 'target', v)
    elif kind in ('xyz', 'size'):
        if (value is not None or kind == 'xyz') and not (isinstance(value, list) and len(value) == 3 and all(_number(v) for v in value)):
            _refuse(where, '[x, y, z]: three finite numbers' + (', or null' if kind == 'size' else ''))
    elif kind in ('number', 'degrees'):
        if not _number(value):
            _refuse(where, 'a finite number')
    elif kind == 'durability':
        from piece_durability import valid_durability
        if value != 'default' and not valid_durability(value):
            _refuse(where, KINDS['durability'])
    elif kind == 'bool':
        if not isinstance(value, bool):
            _refuse(where, 'true or false')
    elif kind == 'text':
        if not isinstance(value, str) or not value.strip():
            _refuse(where, 'text')
    elif kind == 'ref':
        if not isinstance(value, str) or not REF.fullmatch(value):
            _refuse(where, KINDS['ref'])
    elif kind == 'object':
        if not isinstance(value, dict):
            _refuse(where, 'a record ({...})')
    elif kind == 'list':
        if not isinstance(value, list) or not value:
            _refuse(where, 'a list of one or more items')
    elif kind == 'pair':
        if not (isinstance(value, list) and len(value) == 2 and all(_number(v) for v in value)):
            _refuse(where, '[a, b]: two finite numbers')
    elif kind == 'array':
        if not isinstance(value, list):
            _refuse(where, 'a list')
    elif kind == 'entries':
        if value is not None and not isinstance(value, list):
            _refuse(where, 'a list, or null')
    elif kind == 'material':
        mine = (isinstance(value, dict) and set(value) == {'asset', 'revision'} and isinstance(value['asset'], str)
                and isinstance(value['revision'], int) and not isinstance(value['revision'], bool))
        if value is not None and not mine and not (isinstance(value, str) and re.fullmatch(r'[A-Za-z0-9_][A-Za-z0-9_\-]*(\.[A-Za-z0-9_][A-Za-z0-9_\-]*){1,3}', value)):
            _refuse(where, KINDS['material'])
    elif kind == 'tile':
        if not (isinstance(value, list) and len(value) in (2, 3) and all(_number(v) for v in value)):
            _refuse(where, KINDS['tile'])
    elif kind == 'trims':
        other = (isinstance(value, dict) and set(value) == {'look', 'side'} and isinstance(value['look'], str)
                 and value['look'].strip() and value['side'] in ('A', 'B'))
        if value not in (None, 'none', 'A', 'B') and not other:
            _refuse(where, KINDS['trims'])


def check_change(where, change, op_name=None):
    """One change held to its operation's form: a known `op`, known fields of the right kinds, the fields it needs, one
    of each group of alternatives. Gives the operation's name."""
    if not isinstance(change, dict):
        _refuse(where, 'a change is a record {"op": ..., ...}')
    name = op_name or change.get('op')
    if name not in OPERATIONS:
        _refuse(where, 'no operation %s (they are: %s)' % (json.dumps(name), ', '.join(OPERATIONS)))
    op = OPERATIONS[name]
    for key, value in change.items():
        if key in ('op', 'note'):
            continue
        if key not in op.kinds:
            _refuse('%s.%s' % (where, key), '%s takes no field %r (it takes: %s)' % (name, key, ', '.join(op.kinds)))
        check_field('%s.%s' % (where, key), op.kinds[key], value)
    for key in op.required:
        if key not in change:
            _refuse(where, '%s needs %s' % (name, key))
    for group in op.one_of:
        given = [k for k in group if k in change]
        if len(given) != 1:
            _refuse(where, '%s takes exactly one of %s (given: %s)' % (name, ', '.join(group), ', '.join(given) or 'none'))
    if name == 'replace':
        for k, part in enumerate(change['with']):
            if isinstance(part, dict) and part.get('op', 'add') != 'add':
                _refuse('%s.with[%d]' % (where, k), 'what replaces is added: an add change (its op may be left out)')
            check_change('%s.with[%d]' % (where, k), {k2: v for k2, v in part.items() if k2 != 'op'} if isinstance(part, dict) else part, 'add')
    return name


def parse(value):
    """A change list (the JSON object) checked for its form: a ChangeList, or PatchError (code 'usage') naming the place
    of the first fault (`changes[2].to`)."""
    if not isinstance(value, dict):
        _refuse('the list', 'a change list is one JSON object')
    for key in value:
        if key not in TOP:
            _refuse(key, 'a change list has no field %r (it has: %s)' % (key, ', '.join(TOP)))
    if value.get('format') != FORMAT:
        _refuse('format', 'must be %s' % json.dumps(FORMAT))
    if value.get('version') != VERSION:
        _refuse('version', 'this mapmaker reads version %d of the change list, not %s' % (VERSION, json.dumps(value.get('version'))))
    if not isinstance(value.get('project'), str) or not PROJECT_ID.fullmatch(value['project']):
        _refuse('project', 'the project\'s id (mapmaker inspect <key> gives it)')
    copy = value.get('copy')
    if not isinstance(copy, dict) or set(copy) - {'sha256', 'revision'} or not SHA256.fullmatch(str(copy.get('sha256'))):
        _refuse('copy', '{"sha256": <the working copy\'s>, "revision": <n>}, as mapmaker inspect <key> gives them')
    if 'revision' in copy and not (isinstance(copy['revision'], int) and not isinstance(copy['revision'], bool)):
        _refuse('copy.revision', 'a whole number')
    if not isinstance(value.get('operation'), str) or not OPERATION_ID.fullmatch(value['operation']):
        _refuse('operation', 'a name for this list: a letter or digit, then letters, digits and . _ - (64 at most)')
    if value.get('snap', 'off') not in SNAP_STEPS:
        _refuse('snap', 'off, fine or tile (the editor\'s snap settings)')
    changes = value.get('changes')
    if not isinstance(changes, list) or not changes:
        _refuse('changes', 'a list of one or more changes')
    refs = set()
    for k, change in enumerate(changes):
        check_change('changes[%d]' % k, change)
        for part in [change] + (change.get('with') or [] if change.get('op') == 'replace' else []):
            ref = part.get('ref') if isinstance(part, dict) else None
            if ref is not None:
                if ref in refs:
                    _refuse('changes[%d].ref' % k, 'ref %s is given twice' % ref)
                refs.add(ref)
    return ChangeList(value)


def load(text):
    """A change list from its JSON text: ChangeList, or PatchError (usage)."""
    try:
        value = json.loads(text)
    except ValueError as error:
        raise PatchError('the change list is not JSON: %s' % error, 'usage')
    return parse(value)
