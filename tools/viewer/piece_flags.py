"""Piece flags: the five settings of a placed piece that decide how the game's tile build and its mouse use it, read
from a map package, and the property writes that set them (piece flags plan, research/native/piece-flags.md).

  Blocks walking   bAlwaysConsiderForCover (the cover interface's ConsiderForOccupancy)
  Gives cover      bIgnoreForCover, the other way round
  Blocks sight     VisibilityBlockingData.bBlockUnitVisibility
  Floor            bPathColliding and bCanStepUpOn
  Mouse picks it   bIgnoreFor3DCursorCollision, the other way round

These are settings, the inputs the game's filters read (research/native/cover-build.md, sections 2, 4 and 5); they are
not a prediction of the finished tiles. Geometry, collision, other pieces and the special traces still count:
- a prop (XComDestructibleActor and its children, doors among them) with bIgnoreForPathing is skipped by every world
  trace (the pathing, cover and sight sweeps) but not by the occupancy step: its walking can be half on, and turning
  any of those three on opens that gate, which can turn the others on too (`plan` keeps them as they were);
- a prop's sight has two routes: the world trace (gated) and, on a tile it is the floor of, the floor actor's own
  flag (not gated);
- a ladder is left out of occupancy and of the normal cover sweep by its class; the height test (trace type 2) counts
  a ladder, a door and a sturdy prop whatever their cover flag says;
- StaticMeshActor and KAsset are never counted for walking, cover or sight, and the mouse never picks them (they have
  no mouse interface); they can still be a floor;
- a door's mouse is never read (the pick tests XComInteractiveLevelActor apart); an open door never blocks, and a
  shut one with walking and sight off is walked and seen through (EXP-62);
- a piece that reaches less than 60 over the bottom of its level (`low_piece`) leaves its tiles only partly occupied
  and stays under the crossing sweep, so Blocks walking on it stops no one (EXP-62's hedge).

The class defaults are the game's own, read from its script packages (XComGame.upk, Engine.upk) beside the map when
they are there, else from CLASS_DEFAULTS, which holds what those packages save (read 16 November 2026).

`resolve` reads a placed actor's settings with where each came from (the actor, an archetype, the class, or assumed
where an archetype in another package can't be read). `roles` turns settings into the five roles' states, `plan` a
sparse request into the property writes (with the companion writes that keep the other roles as they were), and
`contract` is what the editor page needs to do the same (web/piece_flags.js mirrors `roles` and `plan`; the parity
cases in tests/piece_flag_cases.json hold both to one answer). `low_scenery` and `scenery_floor` say what the Build's
floor for low scenery (F-100) makes of a piece that collides with nothing, so the page, the compiler and the Build
read one rule: units stand on such a piece unless its Floor is turned off.
"""
import math
from pathlib import Path
import threading

ROLES = ('walking', 'cover', 'sight', 'floor', 'mouse')
TILE_ROLES = ('walking', 'cover', 'sight', 'floor')
LABELS = dict(walking='Blocks walking', cover='Gives cover', sight='Blocks sight', floor='Floor', mouse='Mouse picks it')

# The raw properties the roles read. bBlockUnitVisibility is a field of the struct VisibilityBlockingData.
PROPS = ('bAlwaysConsiderForCover', 'bIgnoreForCover', 'bBlockUnitVisibility', 'bPathColliding', 'bCanStepUpOn',
         'bIgnoreFor3DCursorCollision', 'bIgnoreForPathing', 'bInteractive', 'bIsValidDestination')
STRUCT_FIELDS = {'bBlockUnitVisibility': ('VisibilityBlockingData', 'VisibilityBlocking')}

# Each class the flags apply to, by the way the game reads them (research/native/piece-flags.md, section 2)
CLASSES = {'XComLevelActor': 'level', 'XComOpacityFadeLevelActor': 'level',
           'XComDestructibleActor': 'prop', 'XComCollectible': 'prop',
           'XComInteractiveLevelActor': 'door',
           'XComFracLevelActor': 'frac', 'XComDecoFracLevelActor': 'frac',
           'XComLadder': 'ladder',
           'StaticMeshActor': 'plain', 'KAsset': 'plain'}
# the properties each family reads (the export carries these)
FAMILY_PROPS = {
    'level': ('bAlwaysConsiderForCover', 'bIgnoreForCover', 'bBlockUnitVisibility', 'bPathColliding', 'bCanStepUpOn',
              'bIgnoreFor3DCursorCollision', 'bIsValidDestination'),
    'frac': ('bAlwaysConsiderForCover', 'bIgnoreForCover', 'bBlockUnitVisibility', 'bPathColliding', 'bCanStepUpOn',
             'bIgnoreFor3DCursorCollision', 'bIsValidDestination'),
    'ladder': ('bAlwaysConsiderForCover', 'bBlockUnitVisibility', 'bPathColliding', 'bCanStepUpOn',
               'bIgnoreFor3DCursorCollision', 'bIsValidDestination'),
    'prop': ('bAlwaysConsiderForCover', 'bIgnoreForCover', 'bBlockUnitVisibility', 'bPathColliding', 'bCanStepUpOn',
             'bIgnoreFor3DCursorCollision', 'bIgnoreForPathing', 'bInteractive', 'bIsValidDestination'),
    'door': ('bAlwaysConsiderForCover', 'bIgnoreForCover', 'bBlockUnitVisibility', 'bPathColliding', 'bCanStepUpOn',
             'bIgnoreForPathing', 'bIsValidDestination'),
    'plain': ('bPathColliding', 'bCanStepUpOn'),
}
GATED = ('prop', 'door')        # bIgnoreForPathing closes every world trace

_LEVEL = dict(bAlwaysConsiderForCover=True, bIgnoreForCover=False, bBlockUnitVisibility=True, bPathColliding=True,
              bCanStepUpOn=True, bIgnoreFor3DCursorCollision=False, bIsValidDestination=True)
_PROP = dict(_LEVEL, bPathColliding=False, bIgnoreForPathing=False, bInteractive=False)
# The class defaults as the game's script packages save them (XComGame.upk's Default__XCom..., Engine.upk's
# Default__Actor, Default__StaticMeshActor, Default__KAsset; read 16 November 2026), each with what it takes from
# its parent classes
CLASS_DEFAULTS = {
    'XComLevelActor': dict(_LEVEL),
    'XComOpacityFadeLevelActor': dict(_LEVEL),
    'XComDestructibleActor': dict(_PROP),
    'XComCollectible': dict(_PROP),
    'XComInteractiveLevelActor': dict(_PROP, bInteractive=True),
    'XComLadder': dict(_LEVEL, bPathColliding=False),
    'XComFracLevelActor': dict(_LEVEL, bPathColliding=False, bCanStepUpOn=False),
    'XComDecoFracLevelActor': dict(_LEVEL, bPathColliding=False, bCanStepUpOn=False),
    'StaticMeshActor': dict(bPathColliding=False, bCanStepUpOn=True),
    'KAsset': dict(bPathColliding=False, bCanStepUpOn=True),
}
SCRIPT_PACKAGES = ('XComGame', 'Engine', 'Core')

# What the Build does to a ground shape made from numbers (custom geometry plan, M6), as flags read it: a copy of a
# StaticMeshActor is made an XComLevelActor (frac_walls.RETYPED: the mouse never picks a static mesh actor, F-130),
# bPathColliding is written on a donor of these classes (native_copy.ground_collision, with bCollideActors on every
# donor: it collides), and the settings backdrop saves on itself are set as the game's ground saves them, where the
# donor saves them (written only where saved). A made wall, floor or ground has simple collision of its own whatever
# its donor's mesh has (frac_walls gives each made mesh its own BodySetup). test_piece_flags checks these against the
# Build's own.
MADE_GROUND = dict(retyped={'StaticMeshActor': 'XComLevelActor'},
                   always={'bPathColliding': dict(value=True, classes=['XComLevelActor'])},
                   saved={'bIgnoreForCover': False, 'bCanStepUpOn': True, 'bIsValidDestination': True})
# What the Build does to a made shape (made shells plan, 6.4): its copy retyped as a ground shape's, and its role's
# flags written always (native_copy.clone_copies through set_roles), the copy's own flags over them: a structure blocks
# walking, gives cover and blocks sight, is no floor (so no roof becomes a place to stand by accident) and is the
# mouse's; a shape with collision mode 'none' (scenery, whatever its role: it collides with nothing) blocks nothing;
# the ground role takes everything a made ground does, the settings ground_collision writes on its copy too
# (MADE_GROUND, shell_ground). A see-through skin (made shells plan, 6.4; a skin's `seeThrough`) turns its record's
# flags off over its role's: 'glass' is seen through (sight off), 'field' seen and walked through as the game's energy
# fields are (walking, cover, sight and mouse off: their XComOpacityFadeLevelActors save bAlwaysConsiderForCover false,
# bIgnoreForCover and bIgnoreFor3DCursorCollision true). web/piece_flags.js MADE_SHELL is the twin.
MADE_SHELL = dict(retyped={'StaticMeshActor': 'XComLevelActor'},
                  structure=dict(walking=True, cover=True, sight=True, floor=False, mouse=True),
                  scenery=dict(walking=False, cover=False, sight=False, floor=False, mouse=True),
                  ground=dict(walking=True, cover=True, sight=True, floor=True, mouse=True),
                  seeThrough=dict(glass=dict(sight=False), field=dict(walking=False, cover=False, sight=False, mouse=False)))
# What a placed model that breaks into a wreck takes over a structure's roles (F-776): a floor. Its actor keeps its
# flags when its mesh is swapped, so a wreck's top is a floor after the break only where the whole model's actor saves
# bPathColliding, as the game's own props that leave a wreck to stand on save it (F-892: a planter and air conditioners
# among them), and as the same wreck built broken is made. The whole model's top is then a floor too, as theirs is.
# web/piece_flags.js modelRoles and asset_view_rules.js rolesOf read it.
MODEL_WRECK = dict(floor=True)


def shell_collides(shell):
    """Whether a made shape collides: every collision mode but 'none' (made_shell.collision_mode; a mode left out is
    its role's default, which collides), whatever its role and its donor."""
    collision = shell.get('collision') if isinstance(shell, dict) else None
    return not (isinstance(collision, dict) and collision.get('mode') == 'none')


def shell_ground(shell):
    """Whether the Build makes a made shape's copy as a ground shape's (native_copy.ground_collision): the ground role,
    colliding."""
    shell = shell if isinstance(shell, dict) else {}
    return shell.get('role', 'structure') == 'ground' and shell_collides(shell)


def shell_roles(shell):
    """A made shape's role flags as the Build writes them (MADE_SHELL): its role's, one with no collision scenery's
    whatever its role, and a see-through skin's over them."""
    shell = shell if isinstance(shell, dict) else {}
    if not shell_collides(shell):
        out = dict(MADE_SHELL['scenery'])
    elif shell.get('role', 'structure') == 'ground':
        out = dict(MADE_SHELL['ground'])
    else:
        out = dict(MADE_SHELL['structure'])
    kinds = {s.get('seeThrough') for s in shell.get('skins') or [] if isinstance(s, dict)}
    for kind in ('glass', 'field'):
        if kind in kinds:
            out.update(MADE_SHELL['seeThrough'][kind])
    return out

def model_collides(model):
    """Whether a placed model collides: every collision mode of its asset but 'none' (the asset library plan, 6.5)."""
    collision = model.get('collision') if isinstance(model, dict) else None
    return not (isinstance(collision, dict) and collision.get('mode') == 'none')


def model_leaves_wreck(model):
    """Whether a model's record breaks into a wreck (its `breaks` names one: asset_breaks.wreck_of's test)."""
    b = model.get('breaks') if isinstance(model, dict) else None
    return isinstance(b, dict) and isinstance(b.get('wreck'), dict)


def model_roles(model):
    """A placed model's role flags as the Build writes them (the asset library plan, 6.6): a structure's (MADE_SHELL:
    it blocks walking and sight, gives cover, takes mouse hits and is no floor), scenery's where its collision mode is
    'none', with a floor where it collides and breaks into a wreck (MODEL_WRECK, F-776), and its asset's own `flags`
    over them; the placement's flags go over these, as any copy's do. `model` is the asset's record (asset_store's:
    its collision, flags and breaks), or None: a structure's."""
    model = model if isinstance(model, dict) else {}
    out = dict(MADE_SHELL['structure'] if model_collides(model) else MADE_SHELL['scenery'])
    if model_collides(model) and model_leaves_wreck(model):
        out.update(MODEL_WRECK)
    out.update({k: bool(v) for k, v in (model.get('flags') or {}).items() if k in out})
    return out


# Why a role is not a setting of a class (the panel greys the row with it)
NOT_READ = {
    ('plain', 'walking'): 'the game never counts a %s for walking: its tile build reads only XCOM\'s level pieces',
    ('plain', 'cover'): 'the game never counts a %s for cover: its tile build reads only XCOM\'s level pieces',
    ('plain', 'sight'): 'the game never counts a %s for sight: its tile build reads only XCOM\'s level pieces',
    ('plain', 'mouse'): 'the mouse never picks a %s: it has no mouse interface',
    ('door', 'mouse'): 'the mouse never reads this setting on a door: it tests doors apart, for using them',
    ('ladder', 'cover'): 'a ladder never gives cover by the game\'s normal cover test, whatever this says; its height '
                         'test counts a ladder all the same',
}
# Limits the panel names under a row that is a setting (what the setting does not decide)
LIMITS = {
    'ladder-occupancy': 'a ladder never occupies a tile: this sets only whether the pathing sweep meets it',
    'door-state': 'an open door never blocks; with this off it doesn\'t block when shut either',
    'height-test': 'the cover height test still counts a door or a sturdy prop whatever this says',
    'stops-floor': 'it saves bCanStepUpOn off with bPathColliding on: the game finds no floor for a tile whose middle '
                   'is under it, so units can\'t enter that tile whatever Blocks walking says. Turn Floor off to open '
                   'the tile: units then enter it, and stand on the piece\'s top where it is low enough to step '
                   'onto',
    'sight-floor': 'on a tile it is the floor of, the floor\'s own flag still blocks sight upward',
    'interactive': 'an interactive prop is never cover by the game\'s normal test (it saves bInteractive)',
    'gate': 'it saves bIgnoreForPathing: every pathing, cover and sight sweep passes it by; the occupancy step does not',
    'no-collision': 'it collides with nothing, so no trace meets it: the setting takes effect only if it gets collision',
    'no-collision-walking': 'collision is off. It may close tiles and still let units through. '
                            'Use a Blocker to stop movement. Shots, cover and sight checks pass through',
    'no-body-setup': 'its mesh has no simple collision (BodySetup): the pathing, cover and sight sweeps pass through it',
    'destination': 'it saves bIsValidDestination off: a unit may not end its move on it',
    'assumed': 'part of it comes from an archetype in another package that could not be read: the class default is '
               'assumed',
    'low': 'it is too low to stop anyone: it reaches less than 60 over the bottom of its level, so its tiles are only '
           'partly occupied and units walk into them',
    'scenery-floor': 'it collides with nothing, but the Build gives it collision as low scenery in the tile grid (as a '
                     'map\'s backdrop ground needs): units stand on it and its other settings take effect. Off, it keeps '
                     'none and units walk through it',
    'scenery-floor-off': 'it collides with nothing and keeps so: units walk through it. On, the Build gives it collision '
                         'as low scenery and units stand on it',
}
# The Build's floor for low scenery (F-100: tools/bake/native_copy.py make_walkable, shell.py scenery_to_walk): a level
# piece that collides with nothing and is no taller than SCENERY_LOW gets collision and bPathColliding where the Build
# reaches it, so units stand on it. It reaches a copy or a moved piece in the tile grid, and the map's own piece past
# its far sides on a grid the project grows (the backdrop's ground planes and pavements, saved with their collision
# off). A piece no taller than this is low enough to be ground, a pavement or a stain. The piece's Floor off (a
# project's explicit request) keeps it as the map has it.
SCENERY_LOW = 32.0
SCENERY_CLASSES = ('XComLevelActor',)
# How high a piece must reach to stop units (research/native/cover-build.md, the occupancy step; EXP-62): the tile
# build's upper occupancy box starts 60 over the bottom of a level (64 high, counted from the tiles' corner). A piece
# reaching less leaves its tile partly occupied with its floor kept, and stays under the crossing sweep (64 over the
# floor), so units walk in. A piece's level is the one its bottom (plus a little, for a mesh sunk into the floor) is in.
LEVEL = 64.0
STOPS_FROM = 60.0


def low_piece(box, corner_z):
    """Whether a piece with the world box [x0, x1, y0, y1, z0, z1] is too low to stop units on a map whose tiles are
    counted from the height corner_z (compiler.tile_corner); None when either is unknown. web/piece_flags.js lowPiece
    is the twin."""
    if not box or corner_z is None:
        return None
    bottom = corner_z + LEVEL * math.floor((box[4] + 8 - corner_z) / LEVEL)
    return box[5] - bottom < STOPS_FROM


def low_scenery(cls, collides, box):
    """Whether the Build's floor for low scenery gives a piece collision where it reaches it (SCENERY_LOW, F-100): a
    level actor (SCENERY_CLASSES) that collides with nothing (`collides` False: the export's record, the Build's
    collides), its world box [x0, x1, y0, y1, z0, z1] at most SCENERY_LOW high. Whether its place is reached is the
    caller's (a copy in the tile grid; the map's own piece past its far sides on a grown grid). web/piece_flags.js
    lowScenery is the twin."""
    return cls in SCENERY_CLASSES and collides is False and bool(box) and box[5] - box[4] <= SCENERY_LOW


def scenery_floor(raw, request):
    """(raw, collides, state) a piece the Build's floor for low scenery reaches (low_scenery, in a place it reaches) is
    planned on for the request {role: bool}: with its Floor not turned off, as make_walkable leaves it (bPathColliding
    on, and it collides: state 'on'); with Floor off, as the map has it (it collides with nothing: state 'off').
    web/piece_flags.js sceneryFloor is the twin."""
    if (request or {}).get('floor') is False:
        return dict(raw), False, 'off'
    return dict(raw, bPathColliding=True), True, 'on'


def family_of(cls):
    """The family a class reads its flags by, or None for a class the flags don't apply to (a volume, a light)."""
    return CLASSES.get(cls)


def kind_words(cls):
    return {'StaticMeshActor': 'static mesh actor', 'KAsset': 'physics prop (KAsset)'}.get(cls, cls)


# ---------------------------------------------------------------- roles

def _bool(raw, prop):
    v = raw.get(prop)
    return None if v is None else bool(v)


def roles(cls, raw, facts=None):
    """{role: dict(state, value, why?, limits?)} for a class and its settings `raw` ({property: True/False/None}, None
    unknown). state is 'on', 'off', 'partial' (the routes a role has disagree: a prop's occupancy on and its pathing
    sweep off), 'closed' (the Floor's alone: bPathColliding on with bCanStepUpOn off, which is no floor and takes the
    floor from the tile whose middle is under the piece, F-363), 'unknown' (an input is unknown) or 'n/a' (the class
    has no such setting: `why` says so). value is True/False (False for closed), None for partial, unknown and n/a. `facts` (optional): dict(collides, bodySetup, assumed: [property])
    adds the limits that geometry and provenance put on a role, low (low_piece) the low piece's on walking, and
    sceneryFloor (scenery_floor's state: 'on', 'off') the Build's floor for low scenery's on Floor."""
    family = family_of(cls)
    facts = facts or {}
    out = {}
    if family is None:
        return {r: dict(state='n/a', value=None, why='the flags are not a setting of a %s' % cls) for r in ROLES}

    def state(v):
        return 'unknown' if v is None else ('on' if v else 'off')

    gate = _bool(raw, 'bIgnoreForPathing') if family in GATED else False
    occupancy = _bool(raw, 'bAlwaysConsiderForCover')
    floor_flag, step = _bool(raw, 'bPathColliding'), _bool(raw, 'bCanStepUpOn')
    floor = None if floor_flag is None or (floor_flag and step is None) else bool(floor_flag and step)
    for role in ROLES:
        if (family, role) in NOT_READ:
            out[role] = dict(state='n/a', value=None, why=NOT_READ[family, role] % kind_words(cls)
                             if '%s' in NOT_READ[family, role] else NOT_READ[family, role])
    if family == 'prop' and _bool(raw, 'bInteractive'):
        # (read from the prop's ShouldIgnoreForCover variant; which field it tests is taken from the field order)
        out['cover'] = dict(state='n/a', value=None, why=LIMITS['interactive'])
    if 'walking' not in out:
        if family in GATED:
            if occupancy is False:
                v = False
            elif occupancy is None or gate is None:
                v = None
            else:
                v = 'partial' if gate else True
        else:
            v = occupancy
        out['walking'] = dict(state='partial', value=None) if v == 'partial' else dict(state=state(v), value=v)
    if 'cover' not in out:
        ignore = _bool(raw, 'bIgnoreForCover')
        v = None if ignore is None else not ignore
        if family in GATED and v and gate is not False:
            v = None if gate is None else False
        out['cover'] = dict(state=state(v), value=v)
    if 'sight' not in out:
        block = _bool(raw, 'bBlockUnitVisibility')
        v = block
        if family in GATED and block:
            if gate is None:
                v = None
            elif gate:
                # the world trace passes it; the floor route (its own tile's upward bit) still reads the flag
                v = None if floor is None else ('partial' if floor else False)
        out['sight'] = dict(state='partial', value=None) if v == 'partial' else dict(state=state(v), value=v)
    out['floor'] = dict(state='closed' if floor_flag and step is False else state(floor), value=floor)
    if 'mouse' not in out:
        ignore = _bool(raw, 'bIgnoreFor3DCursorCollision')
        out['mouse'] = dict(state=state(None if ignore is None else not ignore),
                            value=None if ignore is None else not ignore)
    # the limits a setting leaves to other things
    limits = {r: [] for r in ROLES}
    if family == 'ladder':
        limits['walking'].append('ladder-occupancy')
    if family == 'door':
        for r in TILE_ROLES:
            limits[r].append('door-state')
        limits['cover'].append('height-test')
    if family == 'prop':
        limits['cover'].append('height-test')
    if family in GATED and gate:
        for r in ('walking', 'cover', 'sight'):
            limits[r].append('gate')
        if out['sight']['state'] == 'partial':
            limits['sight'].append('sight-floor')
    if floor_flag and step is False:
        limits['floor'].append('stops-floor')
    if out['floor']['value'] and raw.get('bIsValidDestination') is False:
        limits['floor'].append('destination')
    if facts.get('sceneryFloor') == 'on':
        limits['floor'].append('scenery-floor')
    if facts.get('collides') is False:
        # the occupancy step reads no collision switch (fills_tiles): walking keeps its effect, the rest have none (Floor
        # off on low scenery the Build would give collision: it keeps none)
        for r in ROLES:
            if r != 'walking' or family not in OCCUPYING:
                limits[r].append('scenery-floor-off' if r == 'floor' and facts.get('sceneryFloor') == 'off'
                                 else 'no-collision')
        if family in OCCUPYING:
            limits['walking'].append('no-body-setup' if facts.get('bodySetup') is False else 'no-collision-walking')
            if facts.get('low') and out['walking']['state'] in ('on', 'partial'):
                limits['walking'].append('low')
    else:
        if facts.get('bodySetup') is False:
            for r in ('walking', 'cover', 'sight'):
                limits[r].append('no-body-setup')
        if facts.get('low') and out['walking']['state'] in ('on', 'partial'):
            limits['walking'].append('low')
    assumed = set(facts.get('assumed') or ())
    for r in ROLES:
        if out[r]['state'] != 'n/a' and assumed & set(ROLE_INPUTS[r]):
            limits[r].append('assumed')
        if limits[r] and out[r]['state'] != 'n/a':
            out[r]['limits'] = limits[r]
    return out


# what each role's value is read from (for provenance: a role is assumed when one of these is)
ROLE_INPUTS = dict(walking=('bAlwaysConsiderForCover', 'bIgnoreForPathing'),
                   cover=('bIgnoreForCover', 'bIgnoreForPathing', 'bInteractive'),
                   sight=('bBlockUnitVisibility', 'bIgnoreForPathing', 'bPathColliding', 'bCanStepUpOn'),
                   floor=('bPathColliding', 'bCanStepUpOn'),
                   mouse=('bIgnoreFor3DCursorCollision',))


def states(cls, raw):
    """{role: state} (roles' short form)."""
    return {r: v['state'] for r, v in roles(cls, raw).items()}


# ---------------------------------------------------------------- writes

def decorative_static(cls, flags):
    """Only an explicit request to turn *all* roles off on a plain static copy also disables physical collision.
    Floor off alone changes the tile's floor test, not the donor's other collision behaviour."""
    return cls == 'StaticMeshActor' and all((flags or {}).get(role) is False for role in ROLES)


def primary_writes(role, want):
    """The property writes that set one role (before any companion): [(property, value)]."""
    if role == 'walking':
        return [('bAlwaysConsiderForCover', bool(want))]
    if role == 'cover':
        return [('bIgnoreForCover', not want)]
    if role == 'sight':
        return [('bBlockUnitVisibility', bool(want))]
    if role == 'floor':
        return [('bPathColliding', True), ('bCanStepUpOn', True)] if want else [('bPathColliding', False)]
    if role == 'mouse':
        return [('bIgnoreFor3DCursorCollision', not want)]
    raise ValueError('no role %r' % role)


def plan(cls, raw, request, assumed=()):
    """What a sparse request ({role: bool}) does to a piece of class `cls` with settings `raw`: dict(
      after: {role: state} once written,
      before: {role: state},
      writes: [(property, value)], the properties to write, in PROPS order (only those that change, or that are
              assumed and so written to make them certain),
      companions: [role], the roles not asked for that are written so they stay as they were (a prop's gate opened),
      unsupported: {role: why} asked of a role the class doesn't have (nothing written for it),
      conflicts: {role: why} roles that opening a prop's gate would change and that can't be kept: the request needs
              an explicit value for each before it can be made (nothing is written while there is one),
      unmet: {role: why} asked for and not reached (an unknown input),
      tiles: whether the tiles change (any of walking, cover, sight, floor changes state; the mouse alone doesn't))."""
    family = family_of(cls)
    before = states(cls, raw)
    out = dict(before=before, after=dict(before), writes=[], companions=[], effects=[], unsupported={}, conflicts={},
               unmet={}, tiles=False)
    if family is None:
        out['unsupported'] = {r: 'the flags are not a setting of a %s' % cls for r in request}
        return out
    asked = {}
    described = None
    for role, want in request.items():
        if role not in ROLES or not isinstance(want, bool):
            out['unsupported'][role] = 'not a setting of a piece'
        elif before[role] == 'n/a':
            described = described or roles(cls, raw)
            out['unsupported'][role] = described[role]['why']
        else:
            asked[role] = want
    writes = {}
    for role, want in asked.items():
        for prop, value in primary_writes(role, want):
            writes[prop] = value
    gate = raw.get('bIgnoreForPathing') if family in GATED else False
    opened = family in GATED and gate is not False and any(asked.get(r) for r in ('walking', 'cover', 'sight'))
    if opened:
        writes['bIgnoreForPathing'] = False
    # the roles not asked for that the writes change: kept as they were by a companion write where one keeps them
    # (cover and sight have a flag of their own each, independent of the rest; a half-on role has none)
    for role in ROLES:
        if role in asked:
            continue
        now = states(cls, dict(raw, **writes))[role]
        if now != before[role] and before[role] in ('on', 'off') and role in ('cover', 'sight'):
            for prop, value in primary_writes(role, before[role] == 'on'):
                writes[prop] = value
            out['companions'].append(role)
    after = states(cls, dict(raw, **writes))
    for role in ROLES:
        if role in asked or after[role] == before[role]:
            continue
        if role == 'sight' and not opened and 'floor' in asked:
            # a gated prop's sight is then its floor's own flag alone (no world trace meets it): it follows the floor
            out['effects'].append(role)
            continue
        out['conflicts'][role] = '%s is %s now, and %s opens the prop\'s pathing gate (bIgnoreForPathing), which turns ' \
                                 'it %s: set %s too' % (LABELS[role], 'partly on' if before[role] == 'partial' else before[role],
                                                        ' and '.join(LABELS[r] for r in asked if asked[r] and r in TILE_ROLES),
                                                        after[role], LABELS[role])
    if out['conflicts']:
        return out
    for role, want in asked.items():
        if after[role] != ('on' if want else 'off'):
            out['unmet'][role] = '%s is %s after the writes (an input is unknown)' % (LABELS[role], after[role])
    assumed = set(assumed)
    out['writes'] = [(prop, writes[prop]) for prop in PROPS
                     if prop in writes and (raw.get(prop) is None or bool(raw.get(prop)) != writes[prop] or prop in assumed)]
    out['after'] = after
    out['tiles'] = any(after[r] != before[r] for r in TILE_ROLES)
    return out


def normalize(cls, raw, request, baseline_assumed=(), collides=True):
    """The smallest part of a request that makes the same after-state (what a project saves): a role asked for its
    present known value is dropped unless the after-state needs it (a companion that keeps it as it was); one whose
    value is assumed is kept (it is written to make it certain), and so is an explicit Floor off on a piece that
    collides with nothing (the Build's automatic floor for low scenery, F-100, must not turn it on)."""
    full = plan(cls, raw, request, baseline_assumed)
    if full['conflicts'] or full['unsupported']:
        return dict(request)
    keep = dict(request)
    before = states(cls, raw)
    assumed = set(baseline_assumed)
    for role in list(request):
        if before[role] != ('on' if request[role] else 'off') or assumed & set(ROLE_INPUTS[role]):
            continue
        if role == 'floor' and request[role] is False and collides is False:
            continue
        trial = {r: v for r, v in keep.items() if r != role}
        p = plan(cls, raw, trial, baseline_assumed)
        if not p['conflicts'] and p['after'] == full['after']:
            keep = trial
    return keep


# ---------------------------------------------------------------- reading a package

class ScriptDefaults:
    """The game's class defaults, from its script packages in the folder a map is in (CookedPCConsole), loaded once per
    folder: {class: {property: value}} for the properties of PROPS, with what each class takes from its parents."""
    _lock = threading.Lock()
    _done = {}

    @classmethod
    def of(cls, folder):
        """The folder's script packages, or None when they can't be read now. A failure is not kept (review finding
        31): a package missing or held open for a moment is read again the next time, not taken as gone for the
        server's life."""
        folder = Path(folder)
        with cls._lock:
            if folder not in cls._done:
                found = cls._read(folder)
                if found is None:
                    return None
                cls._done[folder] = found
            return cls._done[folder]

    @classmethod
    def near(cls, p):
        """The script packages for the package `p`: its own folder's (a map of the install), else those of the folder
        it reads the game's texture caches from (`p.caches`: a map of the library of imported maps reads the install's,
        map_sources.caches_elsewhere), else None."""
        found = cls.of(Path(p.path).parent)
        if found is None and getattr(p, 'caches', None):
            found = cls.of(p.caches)
        return found

    @staticmethod
    def _read(folder):
        import struct
        from package import Package, FormatError
        packages = {}
        for name in SCRIPT_PACKAGES:
            path = folder / (name + '.upk')
            if not path.is_file():
                return None
            try:
                packages[name] = Package(path)
            except (OSError, ValueError, FormatError, struct.error, IndexError, KeyError):
                return None
        return packages


def _struct_field(p, raw, field):
    """(found, value) of a bool field in a struct's tagged bytes."""
    from package import Reader, FormatError
    if not isinstance(raw, (bytes, bytearray)):
        return False, None
    try:
        tags = p.tagged(Reader(bytes(raw)))
    except (FormatError, ValueError, IndexError):
        return True, None       # saved, but can't be read: unknown
    item = tags.get((field, 0))
    return (True, bool(item['value'])) if item is not None else (False, None)


def _own(p, index, prop):
    """(found, value) of one of PROPS saved by an export itself (a struct's field only where the struct saves it)."""
    if prop in STRUCT_FIELDS:
        struct_name = STRUCT_FIELDS[prop][0]
        item = p.properties(index)[0].get((struct_name, 0))
        if item is None:
            return False, None
        return _struct_field(p, item['value'], prop)
    item = p.properties(index)[0].get((prop, 0))
    if item is None:
        return False, None
    return True, bool(item['value'])


def _script_chain(packages, path):
    """[(package, export)] of a Default__ object and the defaults it takes from (its archetypes), in the script
    packages; [] when it isn't there."""
    out, seen = [], set()
    while path:
        pkg, _, rest = path.partition('.')
        p = packages.get(pkg)
        index = p.by_name.get(rest) if p else None
        if not index or (pkg, index) in seen:
            break
        seen.add((pkg, index))
        out.append((p, index))
        arch = p.exports[index - 1]['arch']
        if not arch:
            break
        name = p.name(arch)
        path = name if arch < 0 else '%s.%s' % (pkg, name)
    return out


def resolve(p, actor):
    """A placed actor's settings: dict(cls, family, raw: {property: value or None}, source: {property: where it came
    from}) for the family's properties (FAMILY_PROPS). source is 'actor' (saved by the actor), 'archetype' (an
    archetype in the map), 'class' (the class's default, read from the game's script packages), 'table' (the class's
    default as CLASS_DEFAULTS holds it, where the script packages can't be read), or 'assumed' (an archetype in another
    package that the map doesn't carry: the class's default is assumed). A value is None where none can be found."""
    cls = p.cls(actor)
    family = family_of(cls)
    out = dict(cls=cls, family=family, raw={}, source={})
    if family is None:
        return out
    wanted = list(FAMILY_PROPS[family])
    found = {}
    unresolved = False
    index, seen = actor, set()
    chain = []
    while index > 0 and index not in seen:
        seen.add(index)
        chain.append(index)
        index = p.exports[index - 1]['arch']
    for k, i in enumerate(chain):
        for prop in wanted:
            if prop in found:
                continue
            ok, value = _own(p, i, prop)
            if ok:
                found[prop] = (value, 'actor' if k == 0 else 'archetype')
    # the rest from the class defaults: an import archetype of the script packages (Default__X), else the class
    scripts = ScriptDefaults.near(p)
    tail = index if index < 0 else 0
    default_path = None
    if tail < 0:
        name = p.name(tail)
        if name.split('.')[0] in SCRIPT_PACKAGES and name.split('.')[-1].startswith('Default__'):
            default_path = name
        else:
            unresolved = True
    last_cls = p.cls(chain[-1]) if chain else cls
    if default_path is None:
        package = 'Engine' if last_cls in ('StaticMeshActor', 'KAsset') else 'XComGame'
        default_path = '%s.Default__%s' % (package, last_cls)
    missing = [prop for prop in wanted if prop not in found]
    if missing and scripts:
        for sp, si in _script_chain(scripts, default_path):
            for prop in list(missing):
                ok, value = _own(sp, si, prop)
                if ok:
                    found[prop] = (value, 'assumed' if unresolved else 'class')
                    missing.remove(prop)
        # a property no default saves keeps its type's zero (a bool: false)
        for prop in missing:
            found[prop] = (False, 'assumed' if unresolved else 'class')
        missing = []
    table = CLASS_DEFAULTS.get(last_cls) or CLASS_DEFAULTS.get(cls) or {}
    for prop in missing:
        found[prop] = (table.get(prop, False), 'assumed' if unresolved else 'table')
    for prop in wanted:
        value, source = found[prop]
        out['raw'][prop] = value
        out['source'][prop] = source
    return out


def collides(p, actor):
    """Whether an actor collides: bCollideActors, and CollideActors on one of the mesh components under it that draws
    a mesh. The one rule of the export (its `collides` record), the flags and the Build (tools/bake/native_copy.py:
    a piece that can't touch the game's tiles, a sky dome, seeds none)."""
    if p.effective(actor, 'bCollideActors', True) is False:
        return False

    def under(i):
        for c in p.children.get(i, []):
            yield c
            yield from under(c)
    return any(p.effective(c, 'CollideActors', True) is not False for c in under(actor)
               if (p.cls(c) == 'SkeletalMeshComponent' and (p.effective(c, 'SkeletalMesh', 0) or 0) > 0)
               or (p.cls(c) in ('StaticMeshComponent', 'FracturedStaticMeshComponent', 'XComMapEdMeshComponent')
                   and (p.effective(c, 'StaticMesh', 0) or 0) > 0))


# the families whose pieces the tile build's occupancy step counts (research/native/cover-build.md, section 2): a level
# piece and its children, a prop among them, and a fracturing piece; never a ladder (left out by its class), a door
# (its own virtual decides), a static mesh actor or a KAsset (no cover interface)
OCCUPYING = ('level', 'prop', 'frac')


def fills_tiles(p, actor, walking=None):
    """Whether the game's tile build fills tiles with the actor's mesh though it may collide with nothing (KB-43,
    F-270): the occupancy step reads no collision switch, so a piece of a family it counts (OCCUPYING) with Blocks
    walking on (its own setting, or `walking`, a copy's request) and static meshes with simple collision (a BodySetup)
    occupies the tiles that collision meets. The world traces (cover, the pathing and sight sweeps), the floor line and
    the mouse meet only a piece that collides (collides): in a tactical save of a cleared LAbductor_FarmOutskirts, copies
    of its corn (bCollideActors and CollideActors off) left their tiles fully occupied with no floor, and the tiles
    beside them took no cover and no blocking bit toward them."""
    if family_of(p.cls(actor)) not in OCCUPYING:
        return False
    if walking is None:
        walking = resolve(p, actor)['raw'].get('bAlwaysConsiderForCover')
    return walking is not False and body_setup(p, actor) is True


def van_building(listed, parts):
    """Whether a building whose floors list `listed` (a set of actors) is the van's own whose parts are `parts` (all of
    them): more than half of what it lists is among them. A van's building lists its parts and whatever else stands in
    its floor volumes (on Bar, a skid mark under one); a car parked in a building is a small part of that building's
    pieces. The one rule of the compiler and the Build (tools/bake/native_copy.py van_buildings; review finding 55),
    and of the page (floors.js vanOwnBuilding), with van_building_cases.json."""
    return bool(listed) and len(listed & set(parts)) * 2 > len(listed)


def van_building_fate(core, deleted, moved):
    """What the Build makes of a van's own building (van_building) when the van's pieces `deleted` are taken out and
    those `moved` are moved by the van's move (the broken props and car parts plan, S22): it follows the van's cab,
    `core[0]`, whatever becomes of its other parts. 'gone' when the cab is deleted, or moved apart from the rest of its
    core (`core`: the cab and its glass, which the editor always moves together; moved apart, the cab is a piece of its
    own); 'moved' when the whole core is moved, the copy of the van carrying a copy of it; else 'stays'. The one rule
    of the Build (tools/bake/native_copy.py van_buildings) and the page (floors.js vanBuildingFate), with
    van_building_cases.json."""
    cab = core[0]
    if cab in deleted:
        return 'gone'
    if cab in moved:
        return 'moved' if all(c in moved for c in core) else 'gone'
    return 'stays'


def body_setup(p, actor):
    """Whether the actor's static meshes have simple collision (a BodySetup): True when every one has, False when one
    hasn't, None for an actor with no static mesh (a skeletal one: its collision is read another way) or a mesh in
    another package."""
    import collision
    seen = None

    def under(i):
        for c in p.children.get(i, []):
            yield c
            yield from under(c)
    for c in under(actor):
        if p.cls(c) not in ('StaticMeshComponent', 'FracturedStaticMeshComponent', 'XComMapEdMeshComponent'):
            continue
        mesh = p.effective(c, 'StaticMesh', 0) or 0
        if mesh < 0:
            return None
        if mesh == 0:
            continue
        try:
            has = bool(collision.body_setup(p, mesh))
        except (ValueError, IndexError):
            return None
        if not has:
            return False
        seen = True
    return seen


def describe(p, actor):
    """What the export carries of an actor's flags (each of its components carries the same): dict(family, raw:
    {property: [value, source]}, roles: {role: state}, collides, bodySetup), or None for a class the flags don't apply
    to. Only the family's properties are listed. The record's roles are a summary in on, off, partial, unknown and n/a,
    as the exports made so far hold them: a Floor that closes its tile (roles' 'closed', F-363) is 'off' there, and
    whoever plans a piece's flags reads `raw`."""
    r = resolve(p, actor)
    if r['family'] is None:
        return None
    facts = dict(collides=collides(p, actor), bodySetup=body_setup(p, actor),
                 assumed=[k for k, v in r['source'].items() if v == 'assumed'])
    rs = roles(r['cls'], r['raw'], facts)
    return dict(family=r['family'], raw={k: [r['raw'][k], r['source'][k]] for k in FAMILY_PROPS[r['family']]},
                roles={k: 'off' if v['state'] == 'closed' else v['state'] for k, v in rs.items()},
                collides=facts['collides'], bodySetup=facts['bodySetup'])


def raw_of(record):
    """(raw values, assumed properties) from an export's record (describe's)."""
    raw = {k: v[0] for k, v in (record.get('raw') or {}).items()}
    assumed = [k for k, v in (record.get('raw') or {}).items() if v[1] == 'assumed']
    return raw, assumed


def made_settings(cls, raw, source, kind, shell=None):
    """(class, raw, source) of a piece made from numbers (generated kind `kind`: fracWall, fracSlab, ground, shell) on a donor of
    class `cls` with the settings `raw` and where each came from (`source`, resolve's), as the Build makes it. A wall's
    or floor's are its donor's. A ground shape takes the class MADE_GROUND gives it: retyped, what the donor saves
    itself (or an archetype of the map gives) keeps its value and the rest is the new class's default (a cooked map's
    static mesh actors have no archetype, so the class's default object gives the rest: bPathColliding on); then the
    Build's writes (source 'build'). A made shape (`shell`, its numbers) is retyped the same, and takes those writes
    where the Build makes it as a ground shape (shell_ground: the ground role, colliding), so that its flags are
    planned on what ground_collision left (an explicit Floor off was lost on the donor's bPathColliding). web/piece_flags.js
    madeSettings is the twin."""
    raw, source = dict(raw), dict(source)
    if kind not in ('ground', 'shell', 'model'):
        return cls, raw, source
    # (a made shape is retyped as a ground shape is, and its role's flags then planned on that: MADE_SHELL)
    new = (MADE_GROUND if kind == 'ground' else MADE_SHELL)['retyped'].get(cls, cls)
    family = family_of(new)
    if family is None:
        return new, {}, {}
    table = CLASS_DEFAULTS.get(new, {})
    out_raw, out_source = {}, {}
    for prop in FAMILY_PROPS[family]:
        if prop in raw and (new == cls or source.get(prop) in ('actor', 'archetype')):
            out_raw[prop], out_source[prop] = raw[prop], source.get(prop, 'class')
        else:
            out_raw[prop], out_source[prop] = table.get(prop, False), 'assumed' if source.get(prop) == 'assumed' else 'table'
    if kind == 'model' or (kind == 'shell' and not shell_ground(shell)):
        # (a placed model is a structure's copy, never a ground shape's: the asset library plan, 6.6)
        return new, out_raw, out_source
    for prop, w in MADE_GROUND['always'].items():
        if cls in w['classes'] and prop in out_raw:
            out_raw[prop], out_source[prop] = w['value'], 'build'
    for prop, value in MADE_GROUND['saved'].items():
        if out_source.get(prop) == 'actor':
            out_raw[prop], out_source[prop] = value, 'build'
    return new, out_raw, out_source


def made(cls, record, kind, shell=None):
    """(class, record) of a piece made from numbers on a donor whose export record (describe's) is `record`:
    made_settings' class and settings, its roles from them, simple collision of its own, and a ground shape collides.
    A made shape (`shell`, its numbers) has its role's flags (shell_roles) written on those settings first, as the Build
    writes them, and collides as its collision mode says (shell_collides); a placed model (kind 'model', `shell` its
    asset's record) the same with model_roles and model_collides. web/piece_flags.js made is the twin."""
    raw = {k: v[0] for k, v in (record.get('raw') or {}).items()}
    source = {k: v[1] for k, v in (record.get('raw') or {}).items()}
    new, raw, source = made_settings(cls, raw, source, kind, shell)
    if kind in ('shell', 'model') and family_of(new) is not None:
        wanted = model_roles(shell) if kind == 'model' else shell_roles(shell)
        written = plan(new, raw, wanted, [k for k, v in source.items() if v == 'assumed'])
        for prop, value in written['writes']:
            if prop in raw:
                raw[prop], source[prop] = bool(value), 'build'
    collides_ = (True if kind == 'ground' else shell_collides(shell) if kind == 'shell'
                 else model_collides(shell) if kind == 'model' else record.get('collides'))
    facts = dict(collides=collides_, bodySetup=True, assumed=[k for k, v in source.items() if v == 'assumed'])
    out = dict(record, family=family_of(new), raw={k: [raw[k], source[k]] for k in raw}, collides=collides_, bodySetup=True)
    if family_of(new) is not None:
        out['roles'] = {k: v['state'] for k, v in roles(new, raw, facts).items()}
    return new, out


def contract():
    """What the editor page needs to read and plan flags as this module does (web/piece_flags.js)."""
    return dict(version=CONTRACT_VERSION, roles=list(ROLES), tileRoles=list(TILE_ROLES), labels=LABELS,
                classes=CLASSES, familyProps={k: list(v) for k, v in FAMILY_PROPS.items()}, gated=list(GATED),
                occupying=list(OCCUPYING),
                notRead={'%s|%s' % k: v for k, v in NOT_READ.items()}, limits=LIMITS,
                roleInputs={k: list(v) for k, v in ROLE_INPUTS.items()}, props=list(PROPS),
                kindWords={'StaticMeshActor': 'static mesh actor', 'KAsset': 'physics prop (KAsset)'},
                level=LEVEL, stopsFrom=STOPS_FROM, classDefaults=CLASS_DEFAULTS, madeGround=MADE_GROUND, madeShell=MADE_SHELL,
                modelWreck=MODEL_WRECK,
                sceneryLow=SCENERY_LOW, sceneryClasses=list(SCENERY_CLASSES))


CONTRACT_VERSION = 1
