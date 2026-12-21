"""The native edit: the contract between the compiler and the Build.

native_split(spec) takes the compiler's spec (compiler.compile_project) apart into what a patch would still do and
the native edit, the lanes the Build's copy tool (tools/bake/native_copy.py) makes in the variant map itself; what is
left for a patch is nothing for every project the compiler accepts today. It is a function of the spec alone.
NATIVE_CLASSES are the classes whose copies it puts in the map; the compiler reads them too (a component offset from
its actor is no matter for a copy made in the map).

It was moved out of compiler.py (review finding 23). The compiler names both again (compiler.native_split,
compiler.NATIVE_CLASSES), and what reads them reads them there: the Build (build.py), the tests, the examples'
generators, and the compile recorder (tests/compile_record.py), which records every native_split through
compiler.native_split. A new lane of the native edit is added in one change to the compiler's spec, native_split, the
copy tool and the Build (ARCHITECTURE.md).
"""
# Copies the editor's Build makes as new actors of the variant map (tools/bake/native_copy.py, baker step L4): every
# M1 class, linked in the map when they break together. A collectible's copy is a collectible, so it counts as
# mission loot as its original does (the copier's copy, XComMapEdDestructible, would not). The Build also takes the
# hidden pieces out of the map itself, so an M1 edit needs no patch. Fracturing pieces and physics props are made there
# too (9 November 2026): the copier has no recipe for either on its own.
NATIVE_CLASSES = ('XComLevelActor', 'XComOpacityFadeLevelActor', 'StaticMeshActor', 'XComDestructibleActor', 'XComCollectible',
                  'XComFracLevelActor', 'XComDecoFracLevelActor', 'KAsset')


def native_split(spec):
    """(patch spec, native edit): the spec without what the Build does in the variant map itself, and that as
    tools/bake/native_copy.py takes it: `copies` (actor, location, rotation, label, box, and breakGroup when the copy
    breaks with a group; a made wall whose face shows a side of another look its `faceDonors`, [{face, mesh, map,
    actor}]: tools/bake/wall_faces.py) of NATIVE_CLASSES, `breakOriginals` (the base map's pieces left in place that break with
    those groups, {name, group}) and `hides` (the exact hider's targets, {name, label, box}). A copy of an assembly
    (a car, a door, a ladder: always made in the map) also carries its `family` and `assembly`, and `assemblies` lists
    each assembly's grid move ({id, family, members, turns, translation}), `covers` the cover blocks (the spec's
    `covers` blocks: name, kind, location, rotation, size, heights, box, and breakGroup for a block that breaks with
    a group; the spec's `breakOriginals` object carries such a group's map pieces when the project has no copy),
    `hiddenLadders` the invisible ladders (the spec's `ladders` object: name, type, version, location, rotation,
    height, climb, ends), `buildings` the buildings made from nothing
    (id, name, kind, floors of boxes), `buildingEdits` the map's own buildings changed or deleted (id, actor, name, kind,
    deleted, moved, floors of boxes and volumes, old: each floor's volumes and their boxes as exported); a ladder copy
    carries its `ladder` ends
    ({foot, top} tiles), and `streamHides` ({stream: [actor]}) the streamed patches' pieces to take out of the
    variant's copies of them (a moved or deleted ladder's helpers, and Long War's hidden cover blocks
    whose pieces are all deleted or moved: cover_helpers.py, and the parts and rework areas of Long War's patch levels
    the project deletes), `dropPatches` (a cleared map, or its patch levels'
    part cleared) that the variant's
    records stream none of LWR's patch levels, `dropStreams` ([level]) the patch levels the project switches off, which
    they stream none of by name, `streamAreas` ({level: [{actor, centre, radius}]}) a patch level's rework areas placed
    and sized (tools/bake/stream_copy.py --areas), `streamScripts` ({level: {skip: [{id, entry, next}]}}) the changes of
    a patch level's script that go with a part the project deletes (the patch levels plan, rules 1 and 2; Part E
    writes them into the copy), `streamValues` ({stream: [{actor, values}]}) and `streamAdds` ({stream:
    [{name, source, location, rotation, values?}]}) a mission level's hold areas' and arrays' values and its arrays
    and reinforcement points added (the EXALT missions plan, Part F, and the EXALT stages plan: tools/bake/stream_copy.py
    --values, --adds), `streamWaves` ({stream: [{system, set, points}]}) the wave sets whose points' lists are written
    anew (the EXALT stages plan: stream_copy.py --waves), `streamRemoves` ({stream: [tag]}) the tags an added EXALT
    kind's level removes as it loads besides its own, the map's own landings' (KB-72: stream_copy.py --removes),
    `streamClears` ([stream]) the
    missions' levels the variant streams in
    which a clear of the triggers takes what only speaks (the Build copies each with it taken: kismet_talk, the fixes
    batch plan C2), `lights` the light edits (plan 9.5: deletes,
    changes, adds and the area lights the piece edits take along), and `effects`, `sounds` and `flares` the effects',
    sounds' and lens flares' lanes (each `moves`, `deletes`, `copies` and `values`; the effects and sounds plan, Part D),
    and `backgroundSound` the map's background sound ({op, cue, volume?, donor?, starter?}: tools/bake/native_sounds.py,
    a New map's missing op supplied by transplant.py from its starter's pinned template), and
    `breakAssets` the effects and sounds breaking models play ([{path, donor: {package}}]: tools/editor/model_breaking.py;
    the Build brings those the map lacks, tools/bake/transplant.py stage_edit), and
    `diagonalCover` the diagonal cover the project marks ({marks [{at, toward}], removed [at]}: tools/bake/native_copy.py
    diagonal_edit), and `kismetCuts` the deleted pieces the map's Kismet names, which it lets go of
    (tools/bake/kismet_cut.py), and `atmosphere` the map's fog and post-process members the project changes ({fog?,
    postProcess?}: tools/bake/native_world.py), and `sun` the project's time of day ({actor, component, rotation,
    color, brightness, directionChanged, sky: {actor, component, color, brightness, lowerColor, lowerBrightness} or
    null}: the map's dominant light and sky light set in place, tools/bake/native_lights.py apply_sun), and
    `floorListings` the map's own pieces, where they stand, listed with the building floor they stand in though they
    collide with nothing ({target, name, box}: tools/bake/native_copy.py list_forced; a copy asked the same carries
    `hidesWithFloor`; F-148), and `pieceStates` the map's own props built broken where they stand ({name, state}:
    tools/bake/prop_state.py; a copy built so carries its `state`), and `pieceDurability` the originals whose durability
    changes where they stand ({name, durability}; copies carry their own `durability`), and `skyranger` the map's one Skyranger ({shown,
    takenOut: [prefab], keep?, place?: {location, yaw}, flight?}: the grounded Skyrangers taken out, the one kept and
    its place set by hand, tools/bake/native_spawns.py; its place and flight go into the intro copy too, intro_copy.py;
    the Skyranger place plan), and a copy sized or mirrored its `sizeBy` ([x, y,
    z] over its donor's scale in its own axes, research/editor-contracts.md section 19: its clone's DrawScale3D is the
    donor's times it, native_copy.clone_assembly). A group with a
    copy of another class stays
    the copier's whole, with its base-map pieces. What is left for the patch, if anything, is built by patchtool; with
    nothing left the Build makes no patch."""
    out, natives, originals, hides, moves = dict(spec, objects=[]), [], [], [], []
    lights, covers, buildings, edits, piece_flags_, flag_ladders, piece_blasts = None, [], [], [], [], [], []
    piece_states = []
    piece_durability = []
    hidden_ladders = []
    floor_listings = []
    effect_lanes = {}
    stream_hides = out.pop('streamHides', None)
    stream_moves = out.pop('streamMoves', None)
    stream_values = out.pop('streamValues', None)
    stream_adds = out.pop('streamAdds', None)
    stream_waves = out.pop('streamWaves', None)
    stream_removes = out.pop('streamRemoves', None)
    level_landings = out.pop('levelLandings', None)
    council_landing = out.pop('councilLanding', None)
    council_rope = out.pop('councilRope', None)
    retag = out.pop('retag', None)
    drop_patches = out.pop('dropPatches', None)
    stream_areas = out.pop('streamAreas', None)
    stream_scripts = out.pop('streamScripts', None)
    drop_streams = out.pop('dropStreams', None)
    stream_clears = out.pop('streamClears', None)
    cleared, zones = out.pop('cleared', None), out.pop('landingZones', None)
    skyranger = out.pop('skyranger', None)
    spawn_rules = out.pop('spawnRules', None)
    carried = out.pop('carriedEffects', None)
    sound = out.pop('backgroundSound', None)
    break_assets = out.pop('breakAssets', None)
    diagonal = out.pop('diagonalCover', None)
    kismet_cuts = out.pop('kismetCuts', None)
    atmosphere = out.pop('atmosphere', None)
    sun = out.pop('sun', None)
    for obj in spec['objects']:
        if obj.get('type') == 'buildings':
            buildings += obj['buildings']
            continue
        if obj.get('type') == 'buildingEdits':
            edits += obj['edits']
            continue
        if obj.get('type') == 'covers':
            covers += obj['blocks']
            continue
        if obj.get('type') == 'ladders':
            hidden_ladders += obj['ladders']
            continue
        if obj.get('type') == 'pieceFlags':
            piece_flags_ += obj['pieces']
            flag_ladders += obj.get('ladders') or []
            continue
        if obj.get('type') == 'pieceBlasts':
            piece_blasts += [dict(name=e['name'], blasts=e['blasts'], **({'breaksFurther': True} if e.get('breaksFurther') else {}))
                             for e in obj['pieces']]
            continue
        if obj.get('type') == 'pieceStates':
            piece_states += [dict(name=e['name'], state=e['state']) for e in obj['pieces']]
            continue
        if obj.get('type') == 'pieceDurability':
            piece_durability += [dict(name=e['name'], durability=e['durability']) for e in obj['pieces']]
            continue
        if obj.get('type') == 'breakOriginals':
            originals += obj['originals']
            continue
        if obj.get('type') == 'floorListings':
            floor_listings += obj['pieces']
            continue
        if obj.get('type') == 'lights':
            lights = {k: obj[k] for k in ('deletes', 'changes', 'adds', 'area')}
            continue
        if obj.get('type') in ('effects', 'sounds', 'flares', 'spawns'):
            effect_lanes[obj['type']] = {k: obj.get(k) or [] for k in ('moves', 'deletes', 'copies', 'values')}
            continue
        if obj.get('type') == 'hide' and obj.get('exact'):
            boxes = obj.get('boxes') or [None] * len(obj['alsoHide'])
            labels = obj.get('labels') or obj['alsoHide']
            hides += [dict(name=n, label=l, box=b) for n, l, b in zip(obj['alsoHide'], labels, boxes)]
            continue
        if obj.get('type') != 'copy':
            out['objects'].append(obj)
            continue
        n = len(obj['from'])
        classes = obj.get('classes') or [None] * n
        groups = obj.get('breakGroups') or [0] * n
        walls = obj.get('wallGroups') or [0] * n
        walled = {w for w in walls if w}
        members = obj.get('assemblies') or [''] * n
        families = obj.get('families') or [''] * n
        ladders = obj.get('ladders') or [None] * n
        donors = obj.get('donors') or [None] * n
        untried = obj.get('untried') or [False] * n
        flags = obj.get('flags') or [None] * n
        generated = obj.get('generated') or [None] * n
        face_donors = obj.get('faceDonors') or [None] * n
        material_slots = obj.get('materialSlots') or [None] * n
        blasts = obj.get('blasts') or [None] * n
        further = obj.get('breaksFurther') or [False] * n
        listed = obj.get('hidesWithFloor') or [False] * n
        states = obj.get('states') or [None] * n
        durability = obj.get('durability') or [None] * n
        sizes = obj.get('sizes') or [None] * n
        # a piece of another map is always made in the map: nothing else can bring what it needs; so is a copy of a
        # class the Build has not been tried on (the patch's copier has no recipe for it either)
        # (and a copy with flags: only the writer sets them)
        # (and the pieces of a group that breaks with a made wall: the wall's columns list them in the map)
        # (and a broken copy of one of the map's fracturing pieces: only the writer paints its fragments out, E6)
        # (and a copy listed with its floor though it collides with nothing: only the writer lists it, F-148)
        # (and a prop built broken: only the writer writes its state, the broken props plan)
        # (and a piece sized or mirrored: only the writer sets its scale, the size tool plan)
        in_map = [classes[k] in NATIVE_CLASSES or bool(members[k]) or bool(donors[k]) or untried[k] or bool(flags[k])
                  or bool(generated[k]) or bool(blasts[k]) or bool(listed[k]) or bool(states[k]) or bool(sizes[k])
                  or durability[k] is not None or groups[k] in walled for k in range(n)]
        copier_groups = {groups[k] for k in range(n) if groups[k] and not in_map[k]}
        # Group membership is settled before partitioning. Preserve source order on both sides.
        keep, made = [], set()
        for k in range(n):
            if not in_map[k] or groups[k] in copier_groups:
                keep.append(k)
                continue
            if members[k]:
                made.add(members[k])
            natives.append(dict(actor=obj['from'][k], location=obj['poses'][k]['location'],
                                rotation=obj['poses'][k]['rotation'], label=obj['labels'][k], box=obj['boxes'][k],
                                **({'breakGroup': groups[k]} if groups[k] else {}),
                                **({'wallGroup': walls[k]} if walls[k] else {}),
                                **({'donor': donors[k]} if donors[k] else {}),
                                **({'untried': True} if untried[k] else {}),
                                **({'flags': flags[k]} if flags[k] else {}),
                                **({'generated': generated[k]} if generated[k] else {}),
                                **({'faceDonors': face_donors[k]} if face_donors[k] else {}),
                                **({'materialSlots': material_slots[k]} if material_slots[k] else {}),
                                **({'blasts': blasts[k]} if blasts[k] else {}),
                                **({'breaksFurther': True} if further[k] else {}),
                                **({'hidesWithFloor': True} if listed[k] else {}),
                                **({'state': states[k]} if states[k] else {}),
                                **({'durability': durability[k]} if durability[k] is not None else {}),
                                **({'sizeBy': sizes[k]} if sizes[k] else {}),
                                **({'family': families[k], 'assembly': members[k]} if members[k] else {}),
                                **({'ladder': ladders[k]} if ladders[k] else {})))
        moves += [m for m in obj.get('assemblyMoves') or [] if m['id'] in made]
        stay = [o for o in obj.get('breakOriginals') or [] if o['group'] in copier_groups]
        originals += [o for o in obj.get('breakOriginals') or [] if o['group'] not in copier_groups]
        if keep:
            rest = dict(obj)
            for f in ('from', 'poses', 'labels', 'boxes', 'classes', 'breakGroups', 'wallGroups', 'families', 'assemblies',
                      'ladders', 'donors', 'untried', 'flags', 'generated', 'faceDonors', 'materialSlots', 'blasts',
                      'breaksFurther',
                      'hidesWithFloor', 'states', 'durability', 'sizes'):
                if f in obj:
                    rest[f] = [obj[f][k] for k in keep]
            rest.pop('assemblyMoves', None)
            if 'breakOriginals' in obj:
                rest['breakOriginals'] = stay
                if not stay:
                    del rest['breakOriginals']
            rest['location'] = rest['poses'][0]['location']
            out['objects'].append(rest)
    native = dict(copies=natives, breakOriginals=originals, hides=hides)
    if lights:
        native['lights'] = lights
    if covers:
        native['covers'] = covers
    if hidden_ladders:
        native['hiddenLadders'] = hidden_ladders
    if piece_flags_:
        native['pieceFlags'] = piece_flags_
        if flag_ladders:
            native['pieceFlagLadders'] = flag_ladders
    if piece_blasts:
        native['pieceBlasts'] = piece_blasts
    if piece_states:
        native['pieceStates'] = piece_states
    if piece_durability:
        native['pieceDurability'] = piece_durability
    if floor_listings:
        native['floorListings'] = floor_listings
    if buildings:
        native['buildings'] = buildings
    if edits:
        native['buildingEdits'] = edits
    if moves:
        native['assemblies'] = moves
    if stream_hides:
        native['streamHides'] = stream_hides
    if stream_moves:
        native['streamMoves'] = stream_moves
    if stream_values:
        native['streamValues'] = stream_values
    if stream_adds:
        native['streamAdds'] = stream_adds
    if stream_waves:
        native['streamWaves'] = stream_waves
    if stream_removes:
        native['streamRemoves'] = stream_removes
    if level_landings:
        native['levelLandings'] = level_landings
    if council_landing:
        native['councilLanding'] = council_landing
    if council_rope:
        native['councilRope'] = council_rope
    if retag:
        native['retag'] = retag
    if drop_patches:
        native['dropPatches'] = True
    if stream_areas:
        native['streamAreas'] = stream_areas
    if stream_scripts:
        native['streamScripts'] = stream_scripts
    if drop_streams:
        native['dropStreams'] = list(drop_streams)
    if stream_clears:
        native['streamClears'] = stream_clears
    if cleared:
        native['cleared'] = cleared
    if zones is not None:
        native['landingZones'] = zones
    if skyranger:
        native['skyranger'] = skyranger
    if spawn_rules:
        native['spawnRules'] = spawn_rules
    if carried:
        native['carriedEffects'] = carried
    if sound:
        native['backgroundSound'] = sound
    if break_assets:
        native['breakAssets'] = break_assets
    if diagonal:
        native['diagonalCover'] = diagonal
    if kismet_cuts:
        native['kismetCuts'] = kismet_cuts
    if atmosphere:
        native['atmosphere'] = atmosphere
    if sun:
        native['sun'] = sun
    native.update(effect_lanes)
    return out, native
