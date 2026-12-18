"""The map's one Skyranger (the Skyranger place plan, stage 1: S1, S2, S5 to S7, S9, S10), for the compiler.

The project's `skyranger` (schema 18; spawns.valid_skyranger): {location?, yaw?, flight?, shown?, rope?}, every key optional.
With rope, the Build routes the map's dropship or fast-rope intro. Its frame follows the squad's starts at each
identifiable Long War evac, falling back to landing 1. The ordinary settings stay in the project for switching back.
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
- Stage 2 (F1 to F3): the flight lands at the zone Long War lands the squad at. `chain` lists every zone that lands by
  its Long War line with an evac (spawns.lands_by_line): the box round the evac volume Long War's mutator spawns for
  its line (spawns.volume_box, the line written LINE_LIFT higher), where its flight lands (the Skyranger place for the
  zone that holds landing 1; else spawns.zone_flight_place, the game's own layout behind it) and its flight where it
  has one of its own; the intro copy writes a chain of nodes in front of the map's case that reads where that volume
  stands (XCOM's Get Extraction Volume) and picks among them (tools/bake/intro_chain.py; F-356, EXP-131). A volume in
  no box (plain EW's own, a mission's own landing, the map's own lines, Hold the Line's) falls through to the case, as
  stage 1 has it. Kept on the map, `end` is the Skyranger place, where the intro's end puts the ship that landed at a
  zone (F3).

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
import map_identity
import map_sources
import mapsini
import outputnames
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
            self.c.leave_out('skyranger-shape', '"skyranger" is not {location: [x, y, z], yaw, flight, shown, rope}: it is '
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
        shown = sky.get('shown') is True
        own = self.own()
        prefabs = []
        for o in own:
            prefab = ((o.get('landing') or {}).get('skyranger') or {}).get('prefab')
            if prefab and prefab not in prefabs:
                prefabs.append(prefab)
        # and those by no landing (export 58's `skyrangers`: DLC1_1_LowFriends's, DEMO_SonOfFacemelt's), which go too
        for s in self.c.scene.get('skyrangers') or []:
            if s.get('prefab') and s['prefab'] not in prefabs:
                prefabs.append(s['prefab'])
        if sky.get('rope'):
            self.rope(zones, own, prefabs)
            return
        self.place = spawns.skyranger_place(self.c.scene, zones, sky)
        keep = prefabs[0] if shown and own and prefabs and spawns.grounded_mesh((own[0] or {}).get('landing')) else None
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
        # (with no zones of the project's, the map's own lines land the squad, as written: no chain)
        chain = self.chain(zones, own) if zones else []
        end = dict(location=[round(v, 4) for v in self.place['location']], yaw=int(round(self.place['yaw']))) \
            if shown and chain and self.place else None
        # (no end where every zone of the chain lands at the place already: zone 1's alone)
        if end and all(c['location'] == end['location'] and c['yaw'] == end['yaw'] for c in chain):
            end = None
        if chain:
            self.report['chain'] = [dict(z) for z in chain]
        if end:
            self.report['end'] = dict(end)
        if taken or keep or hand or flight or shown or chain or (self.c.doc.get('blankBase') and self.place):
            self.lane = dict(shown=shown, takenOut=taken, **({'keep': keep} if keep else {}),
                             **({'place': dict(location=[round(v, 4) for v in hand['location']], yaw=int(round(hand['yaw'])))}
                                if hand else {}),
                             **({'flight': flight} if flight else {}),
                             **({'chain': chain} if chain else {}), **({'end': end} if end else {}))
            # where the intro's ship lands (the Codex review): the place the editor draws, for the first group (the one
            # Long War plays, F-97) whatever the case, and for every group where it is set by hand or kept (one ship, D1)
            if self.place:
                self.lane['intro'] = dict(location=[round(v, 4) for v in self.place['location']],
                                          yaw=int(round(self.place['yaw'])), every=bool(hand or shown))
        if taken:
            self.c.note('skyranger-out', "%s: the map's grounded Skyranger%s %s taken out of the map%s" % (
                'kept on the map' if shown else 'hidden after the landing', '' if len(taken) == 1 else 's',
                'is' if len(taken) == 1 else 'are', ', but landing 1\'s, which stays' if keep else
                ', and the intro\'s ship leaves when the squad is out'), prefabs=taken)
        if self.place:
            self.checks(shown, keep)
        if chain:
            self.chain_checks(chain)

    def rope(self, zones, own, prefabs):
        """The fast-rope stream falls back to the first landing and follows identifiable Long War zones."""
        if not self.c.doc.get('blankBase') and not self.has_landing_intro():
            self.c.error('rope-intro', 'None of the selected missions uses a dropship or fast-rope intro. '
                         'Choose Map default in Landing zones.')
            return
        plan = self.rope_plan(zones, own)
        if not plan:
            return
        if self.c.stream_edits.unknown_exalt_landing():
            plan['keepFastRope'] = True
            self.c.note('rope-mission-landing', 'This export predates EXALT landing data. The original fast-rope '
                        'intro keeps its script. Prepare the map again to check which landing the mission uses.')
        self.lane = dict(shown=False, takenOut=prefabs, flight='rope', **plan)
        self.report = dict(self.lane)
        self.c.note('rope-intro', 'Rope follows the squad where a project zone has a distinct Long War evac. '
                    'Otherwise the scene plays at landing 1.')

    def rope_plan(self, zones, own):
        """The fallback squad frame and the frames distinguishable by Long War evac volumes."""
        landing = own[0]['landing'] if own else None
        bottom = ((self.c.scene.get('tileGrid') or {}).get('origin') or [None, None, None])[2]
        frame = spawns.frame_of(landing, bottom) if landing else None
        slots = spawns.own_slots(zones, len(own)) if zones else []
        if frame and slots:
            move = spawns.landing_move(landing, zones[slots[0]], bottom)
            if move:
                frame = spawns.rope_frame(zones[slots[0]])
        elif zones and not frame:
            frame = spawns.rope_frame(zones[0])
        if not frame:
            self.c.error('rope-landing', 'Rope needs a landing. Add a landing zone or choose Map default.')
            return
        at = dict(location=[round(v, 4) for v in frame[0]], yaw=int(round(frame[1])))
        chain = self.chain(zones, own, rope=at) if zones else []
        return dict(rope=at, **({'chain': chain} if chain else {}))

    def has_landing_intro(self):
        """The export omits CIN streams. Check the mission records when compiling against the install."""
        lib = self.c.library
        records = map_sources.records_of(getattr(lib, 'game', None), getattr(lib, 'imported', None), self.c.map)
        if not records:
            return True
        picked = map_identity.entries(records, self.c.mission_edits.missions_kept()[0])
        template = mapsini.slot_record(records, range(len(records)))
        return any(outputnames.intro_kind(name, self.c.map) in outputnames.LANDINGS
                   for e in picked for name in mapsini.slot_streams(records[e.get('record', template)]))

    def chain(self, zones, own, rope=None):
        """Stage 2 (F1, F2; F-356): the zones the intro's flight lands at by the evac volume Long War spawns for their
        lines, every zone that lands by its line (spawns.lands_by_line): [dict(zone (its id), box (spawns.volume_box),
        location, yaw, flight?)]. The zone that holds landing 1 lands at the Skyranger place with the Skyranger's flight
        (none of its own: the case's); another at its flight place (spawns.zone_flight_place) with its own flight, left
        out where it has none (a map with no landing of its own, or neither a grounded Skyranger nor a flight place for
        group 0). A zone whose box holds a volume plain EW plays, or another zone's volume (spawns.flight_clashes), is
        left out, noted: there the intro could not tell them (zone-flight-plain-ew, zone-flight-shared).
        Rope uses the squad frame instead of the ship's place and skips a frame reached by falling through."""
        slots = spawns.own_slots(zones, len(own)) if own else []
        first = slots[0] if slots else None
        # (landing 1's zone needs no entry where the intro has one place for the map: what falls through lands there;
        # on a map whose intro picks a place by the group it does, for in a Long War campaign the group follows the
        # map's play count, not the line the squad lands at: F-356)
        grouped = any(x.get('group') is not None for x in (self.c.scene.get('intro') or {}).get('places') or [])
        number = self.numbers()
        fallback = 'the rope scene plays at landing 1' if rope else 'it lands as the Skyranger place has it'
        out = []
        for k, z in enumerate(zones):
            if not spawns.lands_by_line(z):
                continue
            if rope:
                location, yaw = spawns.rope_frame(z)
                at, flight = dict(location=[round(v, 4) for v in location], yaw=yaw), None
                if at == rope:
                    continue
            elif k == first:
                if not self.place or not grouped:
                    continue
                at, flight = self.place, None
            else:
                at, flight = spawns.zone_flight_place(self.c.scene, z), z.get('flight')
                if at is None:
                    continue
            clash = spawns.flight_clashes(self.c.scene, zones, k)
            if clash['plain']:
                self.c.note('zone-flight-plain-ew', "landing zone %d: its evac volume under Long War stands where landing %s's "
                            "does under plain EW, so the intro can't tell them: %s"
                            % (number.get(z['id'], k + 1), ' and '.join(str(n) for n in clash['plain']), fallback),
                            zones=[number.get(z['id'], k + 1)])
                continue
            if clash['zones']:
                them = [number.get(zones[j]['id'], j + 1) for j in clash['zones']]
                self.c.note('zone-flight-shared', "landing zone %d: its evac volume under Long War stands where zone %s's "
                            "does, so the intro can't tell them: %s"
                            % (number.get(z['id'], k + 1), ' and '.join(str(n) for n in them), fallback),
                            zones=[number.get(z['id'], k + 1)] + them)
                continue
            out.append(dict(zone=z['id'], box=spawns.volume_box(z),
                            location=[round(v, 4) for v in at['location']], yaw=int(round(at['yaw'])),
                            **({'flight': flight} if flight else {})))
        return out

    def numbers(self):
        """{zone id: its number in the project's list}: the first zone of an id (a later one of the same id is left out
        as the landing zones family leaves it); an id that is no string names none (a malformed zone, the Codex
        review)."""
        out = {}
        for k, z in enumerate(self.c.doc.get('landingZones') or []):
            if isinstance(z, dict) and isinstance(z.get('id'), str):
                out.setdefault(z['id'], k + 1)
        return out

    def chain_checks(self, chain):
        """A zone's flight place meeting pieces: a note (zone-flight-blocked), the ship standing there during the
        landing only. Zones are numbered as the project lists them."""
        pieces = self.pieces()
        number = self.numbers()
        for c in chain:
            corners, (z0, z1) = spawns.skyranger_footprint(dict(location=c['location'], yaw=c['yaw']), self.box())
            met = self.met(pieces, corners, z0, z1)
            if met:
                self.c.note('zone-flight-blocked', "landing zone %d: the intro's flight lands in %s, seen during the "
                            "landing only" % (number.get(c['zone'], 0), ', '.join(met[:6]) + (', ...' if len(met) > 6 else '')),
                            zones=[number.get(c['zone'], 0)], pieces=met[:12])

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

    def checks(self, shown, keep=None):
        """S5: the ship's box meeting pieces, over tiles soldiers can reach, and (hidden) the flight's path meeting
        pieces: warnings for a Skyranger kept on the map, notes for a hidden one. The tiles are a warning only where a
        grounded Skyranger is kept (`keep`): the intro's ship, which stays on a map without one, is in no tile the
        Build makes (the Codex review)."""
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
            # (the map's floor tiles as the project leaves them, and the floor it adds: a cleared map's)
            added, _ = self.c.floor_edits.added_floors()
            floors = set(self.c.floor_edits.floor_now()) | set(added)
            over = [t for t in sorted(floors) if t[2] == level and inside(
                corners, corner[0] + (t[0] + 0.5) * size[0], corner[1] + (t[1] + 0.5) * size[1])]
            if over:
                blocks = shown and keep
                (self.c.warn if blocks else self.c.note)(
                    'skyranger-tiles', 'the Skyranger (%s) stands over %d floor tile%s soldiers can reach%s' % (
                        words, len(over), '' if len(over) == 1 else 's',
                        ': the grounded Skyranger is in the tiles the Build makes, and soldiers can\'t stand there'
                        if blocks else ': the ship that stays is the intro\'s, which is in no tile the Build makes'
                        if shown else ''), tiles=len(over))
        if shown:
            return
        flight = self.lane_flight()
        record = (load_flights().get(flight) or {}) if flight else {}
        path = record.get('path')
        if not path:
            return
        # (a cut of the flight's cameras: the ship is at the next point at once, flying none of the way between)
        cuts = set(record.get('breaks') or ())
        x, y, z = self.place['location']
        hit = set()
        for k in range(len(path) - 1):
            if k + 1 in cuts:
                continue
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
