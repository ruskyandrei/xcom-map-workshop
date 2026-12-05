"""Invisible ladders added in a project (private/plans/todo/invisible-ladder-plan.md, stage L2), for the compiler.

An invisible ladder is an added piece made from the editor's own recipe, as a cover block is: `template` {kind:
'ladder', version: 1}, `ladder` {type: 'ladder' | 'pipe' | 'lift', height}, its `location` (the point on its foot floor
the climb's ends are counted from) and `rotation` (the way the soldier faces while climbing, toward the top). The Build
makes it a hidden XComLadder with its collision off on a box mesh of its height (tools/bake/hidden_ladders.py), whose
height the game reads as HEIGHT_OVER more than the record's (its mesh stands 14 over the height, its bounds grown by
1 each way).

ladder_add checks a record and queues its climb with the moved and copied ladders' (floor_edits.ladder_jobs): its ends
(floor_edits.ladder_ends, ladders.ends against the map's floor tiles and the floor the project's flat pieces give) are
worked out once every copy, cover block and the stage are known, with the warnings a ladder copy gets (ladder-climb,
ladder-new-floor). spec_object gives the spec's `ladders` object: each ladder's name, type, recipe version, pose,
height, its climb in storeys (foot tile to top tile, for its loops: native_copy.loops_by_storeys) and its ends (the
foot tile and the linked top tile the Build queues and rebuilds first), which compiler.native_split hands to the Build
as the native edit's `hiddenLadders` lane.

A LadderEdits works for one Compiler, as SpawnEdits does: it reads the pose (pose) and the floors family from it, and
says what it finds through its error, warn and note. What it shares with the compiler (STOREY, short, tidy) it takes
from compiler_tables, so it never imports the compiler.
"""
import math

# (compiler_tables puts tools/viewer and tools/bake on the path, for ladders and hidden_ladders)
from compiler_tables import STOREY, short, tidy
import hidden_ladders

LADDER_RECIPES = (1,)
LADDER_TYPES = ('ladder', 'pipe', 'lift')
LADDER_KEYS = ('type', 'height')
HEIGHT_OVER = hidden_ladders.HEIGHT_OVER     # the game's height (GetHeight) over the record's
# the most a record may hold: past the game's tallest maps (CBattleship's 15 levels), a height is no climb
LADDER_MAX = 32 * STOREY


class LadderEdits:
    def __init__(self, compiler):
        self.c = compiler
        self.paths = []         # the invisible ladders checked (ladder_add), their ends filled by the floors family
        self.members = set()    # their group member keys ('added|<output name>'), for the groups family

    def ladder_add(self, rec, where):
        """An invisible ladder's record checked, its pose taken, its climb queued with the ladder copies'
        (floor_edits.ladder_jobs), and its entity recorded. A record that can't be read is an error (nothing to build
        from); a height under a storey is a warning (its climb joins tiles of one level)."""
        out = rec['actor']
        name = short(out)
        template = rec['template']
        version = template.get('version')
        if set(template) != {'kind', 'version'} or isinstance(version, bool) or not isinstance(version, int) \
                or version not in LADDER_RECIPES:
            self.c.error('ladder-recipe', '%s is made from an invisible ladder recipe this compiler doesn\'t know (%r); '
                         'its versions are %s' % (name, template, list(LADDER_RECIPES)), **where)
            return
        if any(k in rec for k in ('from', 'components', 'light', 'prefab', 'partner', 'tinted', 'cover')):
            self.c.error('malformed', '%s is an invisible ladder: it copies no piece and has no light or cover values'
                         % name, **where)
            return
        if any(k in rec for k in ('state', 'blasts', 'breaksFurther', 'generated')):
            self.c.error('malformed', '%s is an invisible ladder: it has no state, blasts or numbers of a made piece'
                         % name, **where)
            return
        ladder = rec.get('ladder')
        height = ladder.get('height') if isinstance(ladder, dict) else None
        if not isinstance(ladder, dict) or set(ladder) != set(LADDER_KEYS) or ladder['type'] not in LADDER_TYPES \
                or isinstance(height, bool) or not isinstance(height, (int, float)) or not math.isfinite(height) \
                or not 0 < tidy(float(height), 3) <= LADDER_MAX:
            self.c.error('malformed', '%s: an invisible ladder has a type of %s and a height over 0 and up to %d units'
                         % (name, ' or '.join(LADDER_TYPES), LADDER_MAX), **where)
            return
        p = self.c.pose(rec, where)
        if not p:
            return
        loc, rot, rounding = p
        if rot[0] or rot[2]:
            # (the game's ladders stand upright: its link step takes the facing's tilt into the top's place, and the
            # climb is played upright whatever the actor's pitch or roll)
            self.c.note('ladder-upright', '%s is tilted (pitch %d, roll %d): an invisible ladder stands upright, so it is '
                        'built turned by its yaw alone' % (name, rot[0], rot[2]), **where)
        rot = [0, rot[1], 0]
        height = tidy(float(height), 3)
        if height < STOREY:
            # (the climb tells up from down by where the soldier starts against the ladder's place + 40, which needs
            # a height the game reads over 80: research/native/ladder-links.md, F-327)
            self.c.warn('ladder-short', '%s climbs %g units, under a storey: %s' % (
                name, height, 'the game takes a soldier at its foot to be at its top, so it plays the climb the wrong way'
                if height + HEIGHT_OVER <= 80 else 'the game may join its foot to a tile of its own level, where soldiers '
                'climb it in place of walking that step'), **where)
        game = height + HEIGHT_OVER
        lo, hi = hidden_ladders.mesh_box(height)
        yaw = rot[1] * 2 * math.pi / 65536
        fx, fy = math.cos(yaw), math.sin(yaw)
        corners = [(loc[0] + x * fx - y * fy, loc[1] + x * fy + y * fx) for x in (lo[0], hi[0]) for y in (lo[1], hi[1])]
        box = [min(c[0] for c in corners), max(c[0] for c in corners), min(c[1] for c in corners),
               max(c[1] for c in corners), loc[2], loc[2] + hi[2]]
        record = dict(name=name, label=name, type=ladder['type'], version=template['version'], location=loc,
                      rotation=rot, height=height, gameHeight=game, box=[tidy(v, 3) for v in box])
        self.paths.append(record)
        self.members.add('added|' + out)
        self.c.floor_edits.ladder_jobs.append((record, name, game, loc, rot, where))
        self.c.entities.append(dict(kind='add', entity=out, id=rec.get('id'), template=dict(template),
                                    ladder=dict(type=ladder['type'], height=height), actorClass='XComLadder',
                                    location=loc, rotation=rot, rotationRounding=tidy(rounding, 6),
                                    newBox=[tidy(v, 3) for v in box]))

    def spec_object(self):
        """The spec's `ladders` object (None for none): each ladder's name, type, version, location, rotation, height,
        climb (storeys from its foot tile to its top tile, None with no climb) and ends ({foot, top} tiles, or None),
        once the floors family has worked out its ends (floor_edits.ladder_climbs)."""
        if not self.paths:
            return None
        out = []
        for r in sorted(self.paths, key=lambda r: r['name']):
            ends = r.get('ladder')
            out.append(dict(name=r['name'], type=r['type'], version=r['version'], location=r['location'],
                            rotation=r['rotation'], height=r['height'],
                            climb=int(ends['top'][2]) - int(ends['foot'][2]) if ends else None,
                            ends=dict(foot=list(ends['foot']), top=list(ends['top'])) if ends else None))
        return dict(type='ladders', ladders=out)
