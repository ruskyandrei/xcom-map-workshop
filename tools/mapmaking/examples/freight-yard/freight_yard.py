"""The freight yard: the map maker's worked example (README.md beside it says how it was made).

    Make a small freight yard at dusk with a workshop and a loading apron.
    Give the squad a sheltered route through the building and a faster exposed route outside.

The base is the game's train yard (URB_Trainyard) cleared to a grid of 30 by 30 tiles: its sky, its backdrop of
trains, sheds and the roundhouse stay; its play area comes back empty, without even ground. This generator lays the
rest. The hour is not the generator's: `mapmaker settings time yard 19:30` sets dusk once, on the cleared base, and
every generation keeps it. Places are given in tiles of the map's grid (i across, j down the overhead picture: the
grid's corner is tile 0, 0 at the top left), and the same tile numbers are the train yard's own, so a piece of the
train yard copied as its map has it (`d.like`) stands where the game put it.

    j  0 ......  buffer stops ........ fence ......................
       2 ...  flat car  forklift   fog pod   stockpile   (aliens) ..
       9 ...  on track  ladder up to the roof, workshop's back door
      10 ... boxcar    |  workshop (8 by 9 tiles)  | portable toilets, the open lane
      18 ...  on track |  front door at i 18       |
      23 ... lumber          the squad's landing (zone at i 24, j 28)
      29 ...... tracks run on past the bottom edge, wagons standing on them ........

Run it with `mapmaker generate yard examples\\freight-yard\\freight_yard.py` on a project made by
`mapmaker new URB_Trainyard "Freight Yard" 30 30 8 --key yard`, after the Freight Car prefab is saved (README).
"""
from freight_yard_kit import TILE, Plan, workshop_prefab

GROUND = 1.0        # the yard's laid ground has its top here: off the level line at 0 (the skill: ground.md)
APRON = 3.0         # the concrete apron's top, 2 over the yard's ground (two surfaces 0.6 or more apart)
YARD = 'URB_Trainyard'


def generate(ctx):
    d = ctx.doc
    plan = Plan(30, 30)

    def mid(i, j):
        """The middle of tile (i, j) in game units."""
        return d.x(i) + 48, d.y(j) + 48

    def yard(actor, di=0, dj=0, dz=0.0, tag=None):
        """A copy of one of the train yard's own pieces standing as the yard has it (its place, turn and tilt), moved
        by whole tiles: a grid piece stays on the grid, and pieces that stand together (a forklift and its pallets)
        stay together."""
        return d.like('%s:%s' % (YARD, actor), dx=di * TILE, dy=dj * TILE, dz=dz, tag=tag)

    def prop(name, i, j, deg=0, z=GROUND, cover='low', tag=None, prefer=YARD):
        """A loose piece of cover by its library name, its box's middle on tile (i, j) (a half tile on a two-tile
        piece's long axis), its bottom on the ground; taken in the plan."""
        span_i = 1 if i == int(i) else 2       # (a .5 is a two-tile piece's long axis)
        span_j = 1 if j == int(j) else 2
        i0, j0 = int(i - 0.5) if span_i == 2 else int(i), int(j - 0.5) if span_j == 2 else int(j)
        plan.take(tag or name, i0, j0, i0 + span_i - 1, j0 + span_j - 1, cover=cover)
        return d.at_tile(ctx.sources.name(name, prefer=prefer), i, j, z=z, deg=deg, tag=tag or name)

    # ---- the ground ------------------------------------------------------------------------------------------------
    # The clear took the train yard's ground planes (BigTerrainPlane_A) with the play area, leaving a hole 64 tiles
    # square round the grid where the rest of the map's ground still meets. One patch of the yard's own look fills it.
    yard_ground = ctx.sources.look('ground', 'Trainyard Ground')
    d.ground(yard_ground, 'patch', -3872, -3136, 0, 6144, 6144, z0=-6, z1=GROUND, tag='yard ground')
    # the loading apron: concrete from the tracks to past the right edge, from past the top edge to under the
    # workshop's back wall (a patch tucked a few units under the wall it meets)
    apron = ctx.sources.look('ground', 'Concrete B-Discolor BLEND')
    d.ground(apron, 'patch', d.x(13), d.y(-2), 0, 19 * 96, 12 * 96 + 8, z0=-4, z1=APRON, tag='apron')

    # ---- the workshop: a prefab the generator makes itself, pasted -------------------------------------------------
    workshop_prefab(ctx)
    W = (15, 9)     # the prefab's corner; the building stands one tile in, on tiles 16..23 by 10..18
    ctx.paste('Yard Workshop', d.x(W[0]), d.y(W[1]), 0)
    plan.take('workshop ladder', 19, 9)
    plan.take('portable toilet', 24, 12, cover='high')
    plan.take('portable toilet', 24, 15, cover='high')
    plan.take('crate by the workshop', 24, 18, cover='low')
    # each door and window keeps the tiles before it free, on both sides (placement.md: clearance)
    plan.keep_free([(18, 19), (18, 20), (18, 18), (18, 17), (21, 9), (21, 8), (21, 10), (21, 13), (21, 14), (19, 8),
                    (17, 9), (15, 14), (14, 14), (16, 14), (21, 19), (21, 20)], 'door, window or ladder approach')

    # ---- the rails: two sidings ending at the train yard's buffer stops, a third under the backdrop train ------------
    for actor in ('XComLevelActor_187', 'XComLevelActor_188', 'XComLevelActor_107'):     # tracks at i 5, 11 and -1.5
        yard(actor, dz=GROUND, tag='track')
        yard(actor, dj=32, dz=GROUND, tag='track')            # and on past the bottom edge
    plan.take('track', 3, 0, 6, 29)
    plan.take('track', 9, 0, 12, 29)
    # a flat car with three tarped loads (the train yard's own, moved by whole tiles), its deck 63 over the ground
    for actor in ('XComLevelActor_15', 'XComDestructibleActor_302', 'XComDestructibleActor_79', 'XComDestructibleActor_304'):
        yard(actor, di=-20, dj=-4, dz=-2, tag='flat car')
    # a boxcar of crates: a game building saved whole with `mapmaker prefab from-building` (README), its doors open;
    # its height 0 is the yard's ground, as the capture found it
    ctx.paste('Freight Car', d.x(3), d.y(12), 0)

    # ---- the apron: unloading the flat car -----------------------------------------------------------------------
    # the forklift carrying a pallet of drums away from the flat car, a second pallet behind it (as the train yard has
    # them); the load on the forks is grouped with the forklift to break together: a load never hangs in the air
    forklift = yard('XComDestructibleActor_104', di=7, dj=-24, dz=APRON, tag='forklift')[0]
    load = yard('XComDestructibleActor_260', di=7, dj=-24, dz=APRON, tag='forklift')[0]
    d.group([forklift, load], together=True)
    yard('XComDestructibleActor_129', di=7, dj=-24, dz=APRON, tag='drums by the forklift')
    plan.take('forklift', 13, 5, 16, 5, cover='high')
    plan.take('drums by the forklift', 13, 6, cover='low')
    # the abduction: a fog pod come down on the stockpile, its rubble, vapour and a victim (one site of the train
    # yard's, moved by whole tiles), and the green glow every pod site has
    site = [yard(a, di=-7, dj=-16, dz=APRON, tag='fog pod site')[0] for a in
            ('XComLevelActor_138', 'XComLevelActor_391', 'XComLevelActor_392', 'XComLevelActor_393', 'XComLevelActor_396',
             'KAsset_408')]
    for e in ctx.scene.s['effects']:
        if e['actor'].split('.')[-1] in ('Emitter_48', 'Emitter_49', 'Emitter_50', 'Emitter_51', 'Emitter_52', 'Emitter_667'):
            x, y, z = e['location']
            site.append(d.effect(YARD, e['actor'].split('.')[-1], x - 7 * 96, y - 16 * 96, z + APRON,
                                 deg=e['rotation'][1] * 360 / 65536, tag='fog pod site'))
    px, py = mid(18, 4)
    site.append(d.light(px, py, APRON + 170, (90, 255, 130), 1.4, 320, tag='fog pod site'))
    d.group(site)                       # one site, one group: it moves as one thing
    plan.take('fog pod', 18, 4, cover='high')
    plan.keep_free([(18, 2), (19, 2)], 'the victim by the pod')
    # the stockpile: two short rows with an aisle, goods waiting at the workshop's back wall
    prop('WoodenCrateStackBShortA', 20, 6, z=APRON, tag='stockpile')
    prop('WoodenPalletStack_A', 21, 6, z=APRON, tag='stockpile')
    prop('TarpedCrateB', 15.5, 2, deg=90, z=APRON, tag='stockpile')
    prop('woodenCrateA_A', 16, 9, z=APRON, cover='high', tag='crates at the back wall')
    prop('WoodenPalletStack_A', 23, 9, z=APRON, tag='pallets at the back wall')
    prop('BarrelMetalonPalletA', 25, 7, z=APRON, tag='drums on the apron')
    prop('WoodenCrateStackBTallB', 27, 4, z=APRON, cover='high', tag='crates by the fence')

    # ---- inside the workshop: tool chests along the wall facing the window, drawers to the room -------------------
    # (as the truck stop's garage stands them: turned 270 they face +x, their backs to a wall on their -x side)
    for name, j in (('toolChestTall', 15), ('toolChestShort', 16), ('toolChestShort', 17)):
        plan.take('tool chest', 16, j, cover='high' if name == 'toolChestTall' else 'low', indoors=True)
        d.piece(ctx.sources.name(name, prefer='URB_TruckStop_EWI'), d.x(16) + 52, mid(16, j)[1], 0, deg=270, tag='tool chest')

    # ---- the lane: the fast way up the right, exposed ---------------------------------------------------------------
    # nothing in the lane's middle stretch but the toilets against the workshop's wall: it is the quick way up, and seen
    prop('BarrelMetalonPalletA', 26, 21, tag='lane drums')

    # ---- the front of the workshop, the landing, the lumber yard --------------------------------------------------
    prop('ExplosiveGenerator_Small', 22, 20, deg=180, tag='generator')        # the workshop's generator and fuel
    prop('BarrelMetalGroupA', 23, 20, tag='generator')
    prop('WoodenCrateStackBTallB', 16, 21, cover='high', tag='crates by the front door')
    prop('LumberPile_F', 17, 25.5, tag='lumber')
    prop('LumberPile_F', 14, 22.5, deg=0, tag='lumber')
    prop('BarrelMetalGroupA', 20, 27, tag='drums by the landing')
    prop('LumberPile_F', 7.5, 24, deg=90, tag='lumber between the tracks')
    prop('BarrelMetalonPalletA', 8, 9, tag='drums between the tracks')
    prop('WoodenPalletStack_A', 14, 11, tag='pallets by the workshop')

    # ---- the landing: the squad comes in over the bottom edge, facing up the map ---------------------------------
    # (a zone's place is a tile's middle less one, 64 over the ground; 'south' puts the squad up the map from it)
    lx, ly = mid(24, 28)
    d.set('landingZones', [{'id': 'start-1', 'location': [lx - 1, ly - 1, 64 + GROUND], 'direction': 'south',
                            'kind': 'normal', 'ew': True}])
    plan.keep_free([(22, 26), (22, 24), (24, 25), (24, 23), (26, 26), (26, 24)], 'a soldier of the landing')

    # ---- the base's own alien pods and Meld points (the clear deleted them), moved into the new layout ------------
    # (`mapmaker scene left yard` lists them; d.move_base writes each move as the editor's own move does)
    for actor, (i, j) in (('XComAlienPod_Abduction_0', (15, 3)), ('XComAlienPod_Abduction_11', (22, 4)),
                          ('XComAlienPod_Abduction_2', (26, 8)), ('XComAlienPod_Abduction_23', (8, 5)),
                          ('XComAlienPod_Abduction_25', (8, 17)), ('XComAlienPod_Abduction_3', (22, 17)),
                          ('XComMeldContainerSpawnPoint_0', (2, 10)), ('XComMeldContainerSpawnPoint_1', (13, 19)),
                          ('XComMeldContainerSpawnPoint_2', (26, 11)), ('XComMeldContainerSpawnPoint_3', (17, 3))):
        x, y = mid(i, j)
        top = APRON if 13 <= i and j <= 9 else GROUND
        d.move_base(actor, x - 1, y - 1, top + 27)        # a moved pod stands 27 over a flat patch (missions.md)

    # ---- light: floodlight posts past the edges, as a yard has them -----------------------------------------------
    post = 'DLC1_2_CnfndLight:XComLevelActor_253'
    for i, j in ((30.9, 4.5), (30.9, 19.5), (8.0, -1.4)):
        x, y = d.x(i), d.y(j)
        d.group([d.piece(post, x, y, GROUND, tag='light post')[0], d.light(x, y, 560, WARM_LAMP, 3.0, 980, tag='light post')])

    # ---- the edges: a chain fence just past the top and right edges, containers behind it --------------------------
    fence = 'URB_Trainyard:XComLevelActor_207'          # 8 tiles of chain link, its pivot at its middle
    for k in range(2):                                  # along the top edge from i 14 to 30
        d.piece(fence, d.x(18 + 8 * k) + 10, d.y(0) - 10, GROUND, deg=0, tag='fence')
    for k in range(4):                                  # along the right edge from j 0 to 32
        d.piece(fence, d.x(30) + 10, d.y(4 + 8 * k) - 10, GROUND, deg=90, tag='fence')
    d.piece(fence, d.x(26) + 10, d.y(30) + 10, GROUND, deg=0, tag='fence')     # the bottom edge right of the landing
    box = 'URB_Trainyard:XComLevelActor_167'           # a shipping container, scenery past the grid
    for i, j, z in ((33, 9, 0), (33, 13, 0), (33, 9, 192), (36, 22, 0), (36, 26, 0)):
        d.piece(box, d.x(i), d.y(j), GROUND + z, deg=0, tag='container')
    # wagons standing on the sidings past the bottom edge, the train yard's own backdrop meshes
    d.piece('URB_Trainyard:StaticMeshActor_10', d.x(11), d.y(41), GROUND, deg=180, tag='wagon')     # a boxcar
    d.piece('URB_Trainyard:StaticMeshActor_16', d.x(5), d.y(46), GROUND, deg=180, tag='wagon')      # a hopper

    plan.report()

    # ---- what the play checks should prove ---------------------------------------------------------------------------
    ctx.intent(
        rooms=[{'name': 'workshop', 'tiles': [16, 14, 23, 18, 0]}, {'name': 'desk corner', 'tiles': [16, 10, 19, 13, 0]},
               {'name': 'office', 'tiles': [20, 10, 23, 13, 0]}],
        doors=[{'name': 'front door', 'a': [18, 19, 0], 'b': [18, 18, 0]},
               {'name': 'office door', 'a': [21, 14, 0], 'b': [21, 13, 0]},
               {'name': 'back door', 'a': [21, 10, 0], 'b': [21, 9, 0]}],
        # the two ways the brief asks for, each told by what it passes: the check gives each one's moves and cover
        routes=[{'name': 'landing to the workshop', 'from': 'landing', 'to': 'room:workshop'},
                {'name': 'the sheltered way, through the workshop and the office', 'from': 'landing',
                 'via': [[18, 19, 0], [21, 13, 0], [21, 9, 0]], 'to': {'tiles': [17, 2, 27, 8, 0]}},
                {'name': 'the exposed way, up the lane', 'from': 'landing', 'via': [[25, 15, 0]],
                 'to': {'tiles': [17, 2, 27, 8, 0]}}],
        sight=[{'name': 'the lane is seen from the apron', 'from': [25, 5, 0], 'to': [26, 17, 0], 'sees': True},
               {'name': 'the workshop is not', 'from': [25, 5, 0], 'to': [21, 17, 0], 'sees': False}],
        # the same two ways tile by tile: each tile a destination, each next one linked both ways, nothing drawn in it
        clearances=[{'name': 'the sheltered way: front door, workshop, office, back door',
                     'tiles': [[18, 19, 0], [18, 18, 0], [18, 17, 0], [18, 16, 0], [18, 15, 0], [19, 15, 0], [20, 15, 0],
                               [21, 15, 0], [21, 14, 0], [21, 13, 0], [21, 12, 0], [21, 11, 0], [21, 10, 0], [21, 9, 0]]},
                    {'name': 'the exposed lane', 'tiles': [[25, j, 0] for j in range(22, 7, -1)]}])


WARM_LAMP = (255, 196, 140)
