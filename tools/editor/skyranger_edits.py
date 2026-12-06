"""The map's one Skyranger (the Skyranger place plan, stage 1: S1, S2, S5 to S7, S9, S10), for the compiler.

The project's `skyranger` (schema 18; spawns.valid_skyranger): {location?, yaw?, flight?, shown?}, every key optional.
Where the Skyranger stands is spawns.skyranger_place's reckoning (S2): the place set by hand, else landing 1's grounded
Skyranger carried with the zone that holds that landing (or where the map has it), else the intro's flight place for
group 0 moved as the landing is. A record of another shape is left out (skyranger-shape) and the map builds as though
the project had none.

What the Build does with it, every project (S10: the Skyranger is hidden after the landing unless `shown`):
- **Hidden** (the default): every landing's grounded Skyranger is taken out of the map (`takenOut`, as a landing no
  zone holds is: native_spawns.take_out), and the intro's end unloads its level, which takes its ship away
  (intro_copy.name_levels). A built map then shows no Skyranger once the squad has landed, under Long War and plain
  Enemy Within alike.
- **Kept** (`shown: true`): landing 1's grounded Skyranger stays (`keep`), at the place set by hand where there is one
  (`place`: native_spawns.skyranger_move), else carried with its zone as before; every other landing's is taken out (D1:
  one ship for the map), and on a map of several landings the one kept joins each group's list in the map's script
  (native_spawns.share_skyranger, S7). The intro's end leaves its level loaded (intro_copy's --keep-ship), so the
  landed ship stays where it landed: under Long War, which removes the grounded one, the intro's ship is what stays.
- `place` also goes into every flight place of the dropship intro (intro_copy place_all) and `flight` behind each
  (set_flights).
- Stage 2 (F1 to F3): the flight lands at the zone the squad lands at. `chain` lists every zone but the one that holds
  landing 1 (whose flight lands at the Skyranger place): the box its squad is told by (spawns.squad_box), its flight
  place (spawns.zone_flight_place: the game's own layout behind it) and its flight where it has one of its own; the
  intro copy writes a chain of nodes in front of the map's case that picks among them by where the first soldier stands
  (tools/bake/intro_chain.py). Kept on the map, `end` is the Skyranger place, where the intro's end puts the ship that
  landed at a zone (F3).

Warnings, only for what can cause a problem in the game (S5), for a Skyranger kept on the map: its box meets pieces
(skyranger-blocked), or it stands over tiles soldiers can reach (skyranger-tiles: the grounded Skyranger is in the baked
tiles). Hidden, the same two are notes, as is the flight's path in meeting pieces (skyranger-flight: seen during the
landing only), from the flights the editor knows (tools/viewer/dropship_flights.json, Part A's read 5). A zone's flight
place meeting pieces is a note too (zone-flight-blocked: the ship is there during the landing only).

A SkyrangerEdits works for one Compiler, as the other families do. `lane` is the spec's `skyranger`, or None
(compiler.native_split hands it to the Build); `report` is the compile report's `skyranger`.
"""
import json
import math
from pathlib import Path

from compiler_tables import FLOOR_THICK, tile_corner, world_box
import spawns

FLIGHTS_FILE = Path(__file__).resolve().parents[1] / 'viewer' / 'dropship_flights.json'


def load_flights(path=FLIGHTS_FILE):
    """The flights the editor knows ({id: record}: dropship_flights.json's `flights`), or {} without the file."""
    try:
        data = json.loads(Path(path).read_text(encoding='utf-8'))
    except (OSError, ValueError):
        return {}
    return {f['id']: f for f in data.get('flights') or [] if isinstance(f, dict) and f.get('id')}


def overlaps(corners, box):
    """Whether a convex footprint (corners [x, y] in order) meets a box's ground rectangle [x0, x1, y0, y1, ...], by the
    separating axes of both."""
    rect = [(box[0], box[2]), (box[1], box[2]), (box[1], box[3]), (box[0], box[3])]
    for shape in (corners, rect):
        for k in range(len(shape)):
            (x0, y0), (x1, y1) = shape[k], shape[(k + 1) % len(shape)]
            nx, ny = y1 - y0, x0 - x1
            a = [nx * x + ny * y for x, y in corners]
            b = [nx * x + ny * y for x, y in rect]
            if max(a) < min(b) or max(b) < min(a):
                return False
    return True


def inside(corners, x, y):
    """Whether (x, y) lies inside a convex footprint (corners in order, either way round)."""
    signs = set()
    for k in range(len(corners)):
        (x0, y0), (x1, y1) = corners[k], corners[(k + 1) % len(corners)]
        c = (x1 - x0) * (y - y0) - (y1 - y0) * (x - x0)
        if abs(c) > 1e-9:
            signs.add(c > 0)
    return len(signs) <= 1


class SkyrangerEdits:
    def __init__(self, compiler):
        self.c = compiler
        self.sky = {}
        self.place = None
        self.lane = None
        self.report = None

    def read(self):
        """The project's `skyranger` held to its shape (left out whole otherwise: skyranger-shape)."""
        raw = self.c.doc.get('skyranger')
        if raw is None:
            self.sky = {}
        elif spawns.valid_skyranger(raw):
            self.sky = dict(raw)
        else:
            self.c.leave_out('skyranger-shape', '"skyranger" is not {location: [x, y, z], yaw, flight, shown}: it is '
                             'left out, and the Skyranger lands as it would with none', record='skyranger')
            self.sky = {}
        return self.sky

    def own(self):
        """The map's own landings (spawns.own_landings, as the landing zones family read them)."""
        return self.c.mission_edits.own_landings_found or []

    def check(self):
        """After the landing zones (their zones say where landing 1 is): the place, the lane, the warnings and notes."""
        sky = self.read()
        if self.c.map is None:
            return
        zones = self.c.mission_edits.zones
        self.place = spawns.skyranger_place(self.c.scene, zones, sky)
        shown = sky.get('shown') is True
        own = self.own()
        prefabs = []
        for o in own:
            prefab = ((o.get('landing') or {}).get('skyranger') or {}).get('prefab')
            if prefab and prefab not in prefabs:
                prefabs.append(prefab)
        keep = prefabs[0] if shown and prefabs and spawns.grounded_mesh((own[0] or {}).get('landing')) else None
        taken = [x for x in prefabs if x != keep]
        hand = self.place if self.place and self.place['how'] == 'hand' else None
        flight = sky.get('flight')
        intro = (self.c.scene.get('intro') or {}).get('places') or []
        base = next((x.get('flight') for x in intro if x.get('group') in (None, 0)), None)
        self.report = dict(shown=shown, flight=flight, baseFlight=base[-2:] if base and base[-2:].isdigit() else base,
                           **({'place': dict(location=[round(v, 3) for v in self.place['location']],
                                             yaw=int(round(self.place['yaw'])), how=self.place['how'])}
                              if self.place else {}),
                           takenOut=taken, **({'keep': keep} if keep else {}))
        # (with no zone of the map's, the map's landings play where they stand, and the zones missions land at alone
        # are the chain's)
        chain = self.chain(zones, own) if zones else self.chain(self.c.mission_edits.level_zones, [])
        end = dict(location=[round(v, 4) for v in self.place['location']], yaw=int(round(self.place['yaw']))) \
            if shown and chain and self.place else None
        if chain:
            self.report['chain'] = [dict(z) for z in chain]
        if end:
            self.report['end'] = dict(end)
        if taken or keep or hand or flight or shown or chain:
            self.lane = dict(shown=shown, takenOut=taken, **({'keep': keep} if keep else {}),
                             **({'place': dict(location=[round(v, 4) for v in hand['location']], yaw=int(round(hand['yaw'])))}
                                if hand else {}),
                             **({'flight': flight} if flight else {}),
                             **({'chain': chain} if chain else {}), **({'end': end} if end else {}))
        if taken:
            self.c.note('skyranger-out', "%s: the map's grounded Skyranger%s %s taken out of the map%s" % (
                'kept on the map' if shown else 'hidden after the landing', '' if len(taken) == 1 else 's',
                'is' if len(taken) == 1 else 'are', ', but landing 1\'s, which stays' if keep else
                ', and the intro\'s ship leaves when the squad is out'), prefabs=taken)
        if self.place:
            self.checks(shown)
        if chain:
            self.chain_checks(chain)

    def chain(self, zones, own):
        """Stage 2 (F1, F2): the zones the intro's flight lands behind, every one but the zone that holds landing 1
        (its squad falls through to the Skyranger place) and those no squad lands at: [dict(zone (its id), box,
        location, yaw, flight?)], a zone with no flight place (a map with no landing of its own, or neither a grounded
        Skyranger nor a flight place for group 0) left out."""
        slots = spawns.own_slots(zones, len(own)) if own else []
        first = slots[0] if slots else None
        out = []
        for k, z in enumerate(zones):
            # (a zone no squad lands at, with neither Long War's line nor a landing of the map's nor a mission's: none)
            if k == first or (k not in slots and z.get('lwr', True) is False and not spawns.zone_levels(z)):
                continue
            at = spawns.zone_flight_place(self.c.scene, z)
            if at is None:
                continue
            held = own[slots.index(k)] if k in slots else None
            spots = [s[0] for s in spawns.soldier_spots(z, held)]
            out.append(dict(zone=z['id'], box=[round(v, 3) for v in spawns.squad_box(spots)],
                            location=[round(v, 4) for v in at['location']], yaw=int(round(at['yaw'])),
                            **({'flight': z['flight']} if z.get('flight') else {})))
        return out

    def chain_checks(self, chain):
        """A zone's flight place meeting pieces: a note (zone-flight-blocked), the ship standing there during the
        landing only. Zones are numbered as the project lists them."""
        pieces = self.pieces()
        number = {z.get('id'): k + 1 for k, z in enumerate(self.c.doc.get('landingZones') or []) if isinstance(z, dict)}
        for c in chain:
            corners, (z0, z1) = spawns.skyranger_footprint(dict(location=c['location'], yaw=c['yaw']), self.box())
            met = self.met(pieces, corners, z0, z1)
            if met:
                self.c.note('zone-flight-blocked', "landing zone %d: the intro's flight lands in %s, seen during the "
                            "landing only" % (number[c['zone']], ', '.join(met[:6]) + (', ...' if len(met) > 6 else '')),
                            zones=[number[c['zone']]], pieces=met[:12])

    def box(self):
        """The ship's box about its pivot (middle, half sizes): its mesh's bounds where the map has the mesh."""
        own = self.own()
        mesh = spawns.grounded_mesh((own[0] or {}).get('landing')) if own else None
        if mesh:
            obj = next((o for o in self.c.scene.get('objects') or [] if o.get('actor') == mesh['path']
                        and o.get('mesh') in self.c.meshes), None)
            b = self.c.meshes[obj['mesh']]['bounds'] if obj else None
            if b and obj.get('scale') in (None, [1, 1, 1], [1.0, 1.0, 1.0]):
                return ((b[0], b[1], b[2]), (b[3], b[4], b[5]))
        return spawns.SKYRANGER_BOX

    def footprint(self):
        """The ship's box at the place: (corners, [z0, z1])."""
        return spawns.skyranger_footprint(self.place, self.box())

    def pieces(self):
        """[(box, who)]: the project's pieces and the map's that block, but the landings' own and their Skyrangers'."""
        landing = set()
        for o in self.own():
            for a in ((o.get('landing') or {}).get('actors') or []) + (((o.get('landing') or {}).get('skyranger') or {}).get('actors') or []):
                landing.add(str(a.get('path')).rsplit('.', 1)[-1])
        return [(c['box'], c['label'].split(':', 1)[-1]) for c in self.c.copies if c.get('box')] + \
               [(b, who) for b, who, _ in self.c.mission_edits.map_blockers() if who not in landing]

    @staticmethod
    def met(pieces, corners, z0, z1):
        """The names of the pieces (pieces()) that stand in the ship's box: taller than a floor, across its height."""
        return sorted({who for b, who in pieces if b[5] - b[4] > FLOOR_THICK and b[4] < z1 and b[5] > z0 + 8
                       and overlaps(corners, b)})

    def checks(self, shown):
        """S5: the ship's box meeting pieces, over tiles soldiers can reach, and (hidden) the flight's path meeting
        pieces: warnings for a Skyranger kept on the map, notes for a hidden one."""
        say = self.c.warn if shown else self.c.note
        corners, (z0, z1) = self.footprint()
        pieces = self.pieces()
        met = self.met(pieces, corners, z0, z1)
        words = 'kept on the map' if shown else 'hidden after the landing, seen during it'
        if met:
            say('skyranger-blocked', 'the Skyranger (%s) stands in %s: move it clear in the Landing zones view' % (
                words, ', '.join(met[:6]) + (', ...' if len(met) > 6 else '')), pieces=met[:12])
        grid = self.c.scene.get('tileGrid') or {}
        corner = tile_corner(grid)
        if corner:
            size = grid.get('size') or [96.0, 96.0, 64.0]
            level = int(math.floor((self.place['location'][2] + 1.0 - corner[2]) / size[2]))
            over = [t for t in self.c.floor_edits.floor_now() if t[2] == level and inside(
                corners, corner[0] + (t[0] + 0.5) * size[0], corner[1] + (t[1] + 0.5) * size[1])]
            if over:
                say('skyranger-tiles', 'the Skyranger (%s) stands over %d floor tile%s soldiers can reach%s' % (
                    words, len(over), '' if len(over) == 1 else 's',
                    ': the grounded Skyranger is in the tiles the Build makes, and soldiers can\'t stand there'
                    if shown else ''), tiles=len(over))
        if shown:
            return
        flight = self.lane_flight()
        path = (load_flights().get(flight) or {}).get('path') if flight else None
        if not path:
            return
        x, y, z = self.place['location']
        hit = set()
        for k in range(len(path) - 1):
            for s in range(5):
                f = s / 5.0
                p = [path[k][j] + (path[k + 1][j] - path[k][j]) * f for j in range(3)]
                v = spawns.turn(p, self.place['yaw'])
                px, py, pz = x + v[0], y + v[1], z + v[2]
                for b, who in pieces:
                    if b[0] <= px <= b[1] and b[2] <= py <= b[3] and b[4] <= pz <= b[5]:
                        hit.add(who)
        if hit:
            self.c.note('skyranger-flight', "the intro's flight %s comes in through %s: seen during the landing only" % (
                flight, ', '.join(sorted(hit)[:6]) + (', ...' if len(hit) > 6 else '')), pieces=sorted(hit)[:12])

    def lane_flight(self):
        """The flight the intro plays at the place: the project's, else the base map's own for group 0 ('01' to '08')."""
        if self.sky.get('flight'):
            return self.sky['flight']
        base = (self.report or {}).get('baseFlight')
        return base if base in spawns.FLIGHTS else None
