"""The game bases a model's material slot is written on (the asset library plan, 8.3 and 8.4; F-430 to F-435, F-690 on):
each master of the game's, what an instance of it reads and draws, how the Build writes one (`copy`: the played control
copied, material_make.instance_data; `recipe`: written from names and values, material_recipe.py), what a map must hold
for it, and whether it is offered (OFFERED, the one table the game runs fill in, held to
research/evidence/asset-library-support.md by its test).

Every master is Firaxis's own (GEN_MaterialParents.Master_Materials, the same in every map that holds it, Long War
Rebalance changing none) and URB_Bar holds all five (MAP), so a map that lacks one has it brought from there by the
Build's staging (wall_faces.skin_donors), its compiled default textures with it (transplant's closure).

  base             draws                          reads (texture parameters, values)            the slot's kind
  PROP_Objects     masked: solid where its        Diffuse, Normal, Spc_Ems_Mpc_Opc (red shine,  opaque (the mask's
                   packed mask's alpha is past    green glow, alpha cut), EmsValue              alpha 1), or a cut-out
                   the master's 1/3                                                             by the mask's alpha
  PROP_DifOpc_Nrm  masked by the colour's alpha   Diffuse (alpha cut), Normal, SpcColor_SpcGloss  a cut-out; no glow
  PROP_DifEms_Nrm  opaque                         Diffuse (alpha the glow), Normal, EmsValue,   opaque, lighter: no
                                                  SpcColor_SpcGloss                             packed mask
  PROP_Glass       translucent (its program's     ReflectionMap (sampled by the view's           see-through; the
                   opacity a folded 0.1)          direction: the slot's tint as one colour)      picture is lost
  BLDG_Enterable   opaque, for fracturing pieces  Diffuse_Base, Normal_Base, SpcColor_SpcGloss  a made wall's
                   (its switches off)                                                           (groundwork, not a slot's)

A cut-out's threshold is folded into each master's compiled program (OpacityMaskClipValue unsaved: 1/3, F-434), so
the file's cutoff is honoured by the alpha written: it is mapped so that the cutoff falls on 1/3 (material_make.cut).

    plan(material, slot)    what a slot is built as: dict(base, route, draws, read (the file's alpha mode), built (the
                            mode as built), cutoff, backs, doubleSided, notes [{code, words}]); an alpha surface whose base
                            is not offered is built opaque on PROP_Objects with a note naming the base, never silently
    offered(key)            whether a game run passed (base, kind, route) or ('backs',) (OFFERED; TRYING for a trial
                            that builds the others)
    state()                 the table as it stands, in a few letters: what the geometry cache's entries are made under
                            (asset_model.entry_name), so a slot's row follows the table

A trial (the game run that judges a base, EXP-196) builds the bases not yet offered by naming them in TRYING, or in
the environment variable XMW_TRY_BASES (its keys `base/kind/route` or `backs`, `*` for all, split by commas), which the
Build's own tools read too, since they run apart from the process that compiles.
    serves(base, kind)      whether the base draws that kind (KINDS)
    choices(material)       the bases that serve a slot of the file's material, its default first
    needs(plans)            the masters and the control a model's slots need in the map: [(map, path)]
"""
MAP = 'URB_Bar'
MASTERS = 'GEN_MaterialParents.Master_Materials.'
CONTROL = 'ArcadeMachine.Materials.ArcadeMachine'     # material_control.MATERIAL
PM_METAL = 'PhysicalMaterials.PM_Metal'               # in XComGame.upk, loaded before any map (material_control)
THRESHOLD = 1.0 / 3.0       # every candidate master's cut-out threshold, folded into its program (F-434)
GLASS_OPACITY = 0.1         # folded into the default PROP_Glass program (F-692)
KINDS = ('opaque', 'cutout', 'glass')

# what each base is: its master, the parameters it reads (in the order an instance saves them) and the role of the
# texture each takes (material_make's), the values it takes, what it draws, its routes (the first the default), what
# it is for ('slot' a model's, 'made' a made piece's) and its master's count of ReferencedTextureGuids (an instance
# saves as many, zero: what a forecast sizes a recipe's instance by; held to the install by test_material_recipe)
BASES = {
    'PROP_Objects': dict(
        textures=(('Diffuse', 'Diffuse'), ('Spc_Ems_Mpc_Opc', 'Spc_Ems_Mpc_Opc'), ('Normal', 'Normal')),
        scalars=('EmsValue',), vectors=(), kinds=('opaque', 'cutout'), cut='Spc_Ems_Mpc_Opc', glow='mask',
        routes=('copy', 'recipe'), phys=PM_METAL, use='slot', guids=3),
    'PROP_DifOpc_Nrm': dict(
        textures=(('Diffuse', 'Diffuse'), ('Normal', 'Normal')),
        scalars=(), vectors=('SpcColor_SpcGloss',), kinds=('cutout',), cut='Diffuse', glow=None,
        routes=('recipe',), phys=PM_METAL, use='slot', guids=2),
    'PROP_DifEms_Nrm': dict(
        textures=(('Diffuse', 'Diffuse'), ('Normal', 'Normal')),
        scalars=('EmsValue',), vectors=('SpcColor_SpcGloss',), kinds=('opaque',), cut=None, glow='Diffuse',
        routes=('recipe',), phys=PM_METAL, use='slot', guids=2),
    'PROP_Glass': dict(
        textures=(('ReflectionMap', 'Tint'),),
        scalars=(), vectors=(), kinds=('glass',), cut=None, glow=None,
        routes=('recipe',), phys=None, use='slot', guids=1),
    'BLDG_Enterable': dict(
        textures=(('Diffuse_Base', 'Diffuse'), ('Normal_Base', 'Normal')),
        scalars=(), vectors=('SpcColor_SpcGloss',), kinds=('opaque',), cut=None, glow=None,
        routes=('recipe',), phys=PM_METAL, use='made', guids=2),
}
DEFAULT = dict(opaque='PROP_Objects', cutout='PROP_DifOpc_Nrm', glass='PROP_Glass')
FALLBACK = 'PROP_Objects'   # what a slot whose base is not offered is built on, opaque, with a note naming the base

# The one table the game runs fill in (the support table's rows of a material the Build writes): (base, kind drawn,
# route) -> (status, evidence), and ('backs',) for a slot's reversed faces. Only 'played' is offered; 'built' is built
# and checked offline. 'inconclusive' means a game run drew it but left the result in doubt.
OFFERED = {
    ('PROP_Objects', 'opaque', 'copy'): ('played', 'EXP-146, EXP-190 to EXP-192'),
    ('PROP_Objects', 'opaque', 'recipe'): ('played', 'EXP-196'),
    ('PROP_Objects', 'cutout', 'copy'): ('played', 'EXP-196'),
    ('PROP_DifOpc_Nrm', 'cutout', 'recipe'): ('played', 'EXP-196'),
    ('PROP_DifEms_Nrm', 'opaque', 'recipe'): ('played', 'EXP-196'),
    ('PROP_Glass', 'glass', 'recipe'): ('played', 'EXP-196 and EXP-209'),
    ('BLDG_Enterable', 'opaque', 'recipe'): ('built', 'EXP-196 drew it on made pieces by the trial; no Build path yet'),
    ('backs',): ('played', 'EXP-196'),
}
# a trial's own: the keys of OFFERED a private trial builds as if offered (('*',) any; (base, '*') any of a base), empty
# in every editor run: a trial sets it, or XMW_TRY_BASES, before it compiles (the module's notes)
TRYING = set()


def _from_environment():
    import os
    out = set()
    for word in (os.environ.get('XMW_TRY_BASES') or '').split(','):
        word = word.strip()
        if word:
            out.add(tuple(word.split('/')))
    return out


TRYING |= _from_environment()


def state():
    """The table as it stands (the module's notes): a digest of what is offered."""
    import hashlib
    import json
    played = sorted(list(k) for k, (s, _) in OFFERED.items() if s == 'played')
    return hashlib.sha256(json.dumps([played, sorted(list(k) for k in TRYING)]).encode()).hexdigest()[:16]


STATUS_WORDS = dict(built='built and checked offline, not yet drawn in the game',
                    inconclusive='unconfirmed after a game test', failed='failed in the game')


def master(base):
    return MASTERS + base


def offered(key):
    """Whether a key of OFFERED is offered (the module's notes): played in a game run, or tried by a trial."""
    if key in TRYING or ('*',) in TRYING or (key[0], '*') in TRYING:
        return True
    return OFFERED.get(key, ('untested', ''))[0] == 'played'


def status(key):
    return OFFERED.get(key, ('untested', ''))


def serves(base, kind):
    return base in BASES and kind in BASES[base]['kinds'] and BASES[base]['use'] == 'slot'


def kind_of(material):
    """The kind a file's material asks for: opaque, cutout (MASK) or glass (BLEND)."""
    alpha = (material or {}).get('alpha', 'OPAQUE')
    return dict(OPAQUE='opaque', MASK='cutout', BLEND='glass').get(alpha, 'opaque')


def choices(material):
    """The bases that serve a slot of `material` (a file's material, or None), its kind's default first."""
    kind = kind_of(material)
    first = DEFAULT[kind]
    return [first] + sorted(b for b in BASES if b != first and serves(b, kind))


def _route(base):
    """The route a base's instance is written by: its first (PROP_Objects' the played copy, every other's a recipe)."""
    return BASES[base]['routes'][0]


BUILT = dict(opaque='OPAQUE', cutout='MASK', glass='BLEND')


def plan(material, slot=None):
    """What the slot (its record `slot`: its `base` and `backs`) of the file's material `material` is built as (the
    module's notes)."""
    slot = slot or {}
    kind = kind_of(material)
    read = (material or {}).get('alpha', 'OPAQUE')
    cutoff = float((material or {}).get('cutoff', 0.5)) if read == 'MASK' else None
    double = bool((material or {}).get('doubleSided'))
    notes = []

    def say(code, words):
        notes.append(dict(code=code, words=words))
    asked = slot.get('base')
    if asked is not None and not serves(asked, kind):
        say('slot-base-kind', 'it names the base %s, which does not draw a %s: it is built on %s' % (
            asked, dict(opaque='solid surface', cutout='cut-out', glass='see-through surface')[kind], DEFAULT[kind]))
        asked = None
    base = asked or DEFAULT[kind]
    route = _route(base)
    draws = kind
    if not offered((base, kind, route)):
        state = status((base, kind, route))
        why = STATUS_WORDS.get(state[0], 'not drawn in the game yet')
        if kind == 'opaque':
            say('slot-base-unavailable', 'it names the base %s, which is %s (%s): it is built on %s' % (
                base, why, state[1] or 'the support table', FALLBACK))
        else:
            words = ('a cut-out (alpha mode MASK, cut at %g)' % cutoff if kind == 'cutout'
                     else 'see-through (alpha mode BLEND)')
            say('slot-opaque', 'it is %s and is built opaque on %s: its base %s is %s (%s), so the %s' % (
                words, FALLBACK, base, why, state[1] or 'the support table',
                dict(cutout='cut-away parts are drawn solid in their colour',
                     glass='glass is drawn solid in its colour')[kind]))
        base, route, draws = FALLBACK, _route(FALLBACK), 'opaque'
    backs = bool(slot.get('backs'))
    if backs and not offered(('backs',)):
        state = status(('backs',))
        say('slot-backs-unavailable', 'its backs are asked for, which are %s (%s): it is built from its front only'
            % (STATUS_WORDS.get(state[0], 'not drawn in the game yet'), state[1]))
        backs = False
    return dict(base=base, route=route, draws=draws, read=read, built=BUILT[draws], cutoff=cutoff,
                threshold=THRESHOLD if draws == 'cutout' else None, backs=backs, asked=slot.get('base'),
                doubleSided=double, notes=notes)


def recipe_length(base, scalars=(), vectors=(), phys=True):
    """The bytes of a recipe instance's data on `base` (material_recipe.instance_data's) with the scalar and vector
    parameters named and its textures: every tag and value has a fixed size, so a forecast sizes one without the map."""
    tag, fname, none, guid = 24, 8, 8, 16 + 8
    element = lambda value: tag + fname + tag + value + tag + guid + none  # noqa: E731
    out = 4
    for count, value in ((len(scalars), 4), (len(BASES[base]['textures']), 4), (len(vectors), 16 + 8)):
        if count:
            out += tag + 4 + count * element(value)
    if phys and BASES[base]['phys']:
        out += tag + 4
    out += tag + 4                                              # Parent
    out += tag + 4 + 16 * BASES[base]['guids']                  # ReferencedTextureGuids
    out += 2 * (tag + guid)                                     # ParentLightingGuid, LightingGuid
    return out + none


def needs(plans, map_name):
    """[(map, path)] what the slots' plans need brought into the map `map_name` from MAP: the control for a copy, each
    recipe's master (nothing where the map is MAP itself)."""
    if str(map_name).lower() == MAP.lower():
        return []
    out = []
    for p in plans:
        path = CONTROL if p['route'] == 'copy' else master(p['base'])
        if (MAP, path) not in out:
            out.append((MAP, path))
    return out


__all__ = ['BASES', 'BUILT', 'CONTROL', 'DEFAULT', 'FALLBACK', 'KINDS', 'MAP', 'MASTERS', 'OFFERED', 'PM_METAL',
           'THRESHOLD', 'TRYING', 'choices', 'kind_of', 'master', 'needs', 'offered', 'plan', 'recipe_length', 'serves',
           'state',
           'status']
