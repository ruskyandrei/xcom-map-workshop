"""Resolve destruction switches to the final actors of this placement, after all copies and clears.

A break group requests new actions on one owner. A normal copy only inherits actions pointing to
companions copied with it. Use source identity plus group membership or the transform of the instance,
never the closest effect. The staged actor name identifies both donor package and actor.
"""
from collections import defaultdict
import math
import re

import break_actions
import native_copy
import native_lights


PL = native_copy.PL
# A carried point may pick up rounding in a sequence of editor rotations. The pose check is a
# comparison only. It never changes the authored position or snaps a placement to a grid.
MATCH = 2.0


def donor_targets(p, actors, staged):
    """Keep the action slots from before staging cuts between the prop and the other lanes."""
    out = {}
    for name in actors:
        i = p.by_name[PL + name]
        if p.cls(i) not in native_copy.BREAKABLE:
            continue
        links = []
        for event in break_actions.read(p, i):
            target = event['target']
            if event['kind'] == 'remote' or target <= 0 or p.exports[target - 1]['outer'] != p.by_name[PL[:-1]]:
                continue
            original = p.name(target)[len(PL):]
            link = dict(state=event['state'], index=event['index'], name=original, source=staged.get(original))
            if event['kind'] == 'light':
                link.update(_lamp(p, target))
            links.append(link)
        if links:
            out[name] = links
    return out


def _lamp(p, actor):
    """A captured light is a portable recipe, without a home-map actor reference."""
    rec, raw = native_lights.raw_values(p, actor)
    return dict(location=raw['location'], lamp=rec['kind'], color=raw['color'], radius=raw['radius'])


def _source(p, copy, event):
    if copy.get('staged'):
        return next((x for x in copy.get('switchSources', [])
                     if x['state'] == event['state'] and x['index'] == event['index']), None)
    i = event['target']
    if i <= 0 or p.exports[i - 1]['outer'] != p.by_name[PL[:-1]]:
        return None
    name = p.name(i)[len(PL):]
    return dict(name=name, source=name, **(_lamp(p, i) if event['kind'] == 'light' else {}))


def _groups(st):
    return {name: i for i, group in enumerate(st.effect_copy_groups) for name in group}


def explicit_effects(st):
    """A copied group's own emitters supersede automatic carrying on just these placements."""
    sources = {row['name']: row['source'] for row in (st.effects or {}).get('copies', []) if not row.get('staged')}
    explicit = {}
    for group in st.effect_copy_groups:
        emitters = {sources[name] for name in group if name in sources}
        if emitters:
            explicit.update(dict.fromkeys(group, emitters))
    return explicit


def _match(parent, expected, candidates, groups):
    """A unique companion in the same direct group can have an adjusted pose. Otherwise
    require the actual transformed offset. Never borrow a member of a different placement."""
    own = groups.get(parent)
    same = [x for x in candidates if own is not None and groups.get(x['actor']) == own]
    if len(same) == 1:
        return same[0]
    # A copied stock lamp can have formed a new group with the prop alone, while an emitter
    # selected alongside it remains free. Require its original offset and a unique match.
    possible = same or [x for x in candidates if x['actor'] not in groups]
    matches = [x for x in possible if math.dist(expected, x['location']) <= MATCH]
    return matches[0] if len(matches) == 1 else None


def _position(p, original, copy, at):
    before = native_copy.placed_pose(p, original)
    rotation = copy.get('rotation') or before[1]
    after = (copy['location'], rotation, copy.get('sizeBy'))
    return native_copy.moved_pose(at, [0, 0, 0], before, after)[0]


def _starts_on(p, source, kind, row):
    """Respect the placed override first, then the source and its class default."""
    values = row.get('values') or {}
    if 'startsOn' in values:
        return values['startsOn']
    if kind == 'sound':
        return p.effective(source, 'bAutoPlay', p.cls(source) != 'AmbientSoundSimpleToggleable')
    component = p.effective(source, 'ParticleSystemComponent', 0)
    return component <= 0 or p.effective(component, 'bAutoActivate', True)


def _lamp_matches(added, old, at, label, groups):
    if added.get('from'):
        return added['from'] == old['source']
    if (added.get('template') or {}).get('kind') != old['lamp'] or math.dist(at, added['location']) > MATCH:
        return False
    if label in groups:
        return groups.get(added['name']) == groups[label]
    # A selection copied straight from a map can be ungrouped. Require the stock signature too.
    values = added['light']
    return values.get('color') == old['color'] and math.isclose(values.get('radius', 0), old['radius'], abs_tol=0.01)


def live_copies(p, st):
    """Resolve copied light targets before native_lights allocates their classes and GUIDs.
    A recipe requires the source's transformed point and either the same group or the
    original colour and radius. Explicit switches win."""
    adds = (st.lights or {}).get('adds') or []
    if not adds or not st.copies:
        return st.lights
    groups, live = _groups(st), set()
    explicit = {x['target'] for x in st.break_effects if x['kind'] == 'light'}
    for c in st.copies:
        i = p.by_name.get(PL + c['actor'])
        if not i or c.get('generated') or c.get('state') == 'destroyed' or p.cls(i) not in native_copy.BREAKABLE:
            continue
        label = c.get('label') or ''
        if label.startswith('move:'):
            continue
        for event in break_actions.read(p, i):
            if event['kind'] != 'light' or not event['enabled']:
                continue
            old = _source(p, c, event)
            if not old:
                continue
            at = _position(p, i, c, old['location'])
            possible = [dict(d, actor=d['name']) for d in adds if d['name'] not in explicit
                        and d.get('light', {}).get('enabled', True)
                        and _lamp_matches(d, old, at, label, groups)]
            lamp = _match(label, at, possible, groups)
            if lamp:
                live.add(lamp['name'])
                c.setdefault('switchLights', {})[event['state'] + str(event['index'])] = lamp['name']
    if live:
        return dict(st.lights, adds=[dict(d, breakable=True) if d['name'] in live else d for d in adds])
    return st.lights


class Targets:
    """Index only the actors this build kept. A move retains its effect's original export."""

    def __init__(self, st):
        self.p = st.p
        self.listed = set(native_copy.level_actors(st.p)) - st.gone()
        self.by_name, self.candidates = {}, defaultdict(list)
        self.groups = _groups(st)
        for kind, rows in [('effect', st.lane_effects), ('sound', st.lane_sounds)]:
            for row in rows:
                if row['how'] == 'copied':
                    self.by_name[kind, row['actor']] = row['export']
                    self.candidates[kind, row['source']].append(row)
        for row in st.effect_record:
            if row['how'] == 'copied':
                self.candidates['effect', row['effect']].append(
                    dict(actor=None, export=row['copy'], location=row['location']))
        for name, rec in (st.light_state or {}).get('after', {}).items():
            if rec['role'] == 'toggleable' and rec['actorIndex'] > len(self.p.exports):
                self.by_name['light', name] = rec['actorIndex']
        self.used_lights = set()
        self.owners = {}
        self.extra = defaultdict(list)
        for row in st.break_effects:
            kind, name, parent = row['kind'], row['target'], row['parent']
            target = self.by_name.get((kind, name))
            if not target and kind in ('sound', 'effect'):
                target = self.p.by_name.get(PL + name)
                if target not in self.listed:
                    target = None
            if not target:
                raise ValueError(f'{parent}: no placed {kind} {name} for Break together')
            if self.owners.setdefault(target, parent) != parent:
                raise ValueError(f'{name} has two Break together owners')
            self.extra[parent].append((kind, target, name))

    def match(self, c, original, event, old):
        kind, label = event['kind'], c.get('label')
        if kind == 'light':
            name = c.get('switchLights', {}).get(event['state'] + str(event['index']))
            return self.by_name.get((kind, name))
        choices = self.candidates[kind, old['source']]
        if not choices:
            return None
        source = self.p.by_name[PL + old['source']]
        at = _position(self.p, original, c, native_copy.placed_pose(self.p, source)[0])
        row = _match(label, at, choices, self.groups)
        return row['export'] if row and _starts_on(self.p, source, kind, row) else None


def _changes(st, targets, c, original, label):
    """Reconnect real copies. A moved prop continues to operate the original effects and scripts."""
    changes = {}
    moving = label.startswith('move:') and not c.get('staged')
    for event in break_actions.read(st.p, original):
        state, index, kind = event['state'], event['index'], event['kind']
        if state == 'DamagedEvents' and c.get('state') == 'damaged':
            continue
        if kind == 'remote':
            # A copied hologram must not switch the interference effect at its original
            # console. Never strip unrelated discovery or mission events from a prop.
            if not moving and re.fullmatch(r'Holo(?:Smash_)?\d+|FlareOff\d+', event['target'] or '', re.I):
                changes[state, index] = None
                st.switch_report.append(dict(parent=label, kind=kind, target=event['target'], how='detached script'))
            continue
        old = _source(st.p, c, event)
        if not old:
            continue
        target = event['target'] if moving and event['target'] in targets.listed else None
        if not moving:
            target = targets.match(c, original, event, old)
        if not moving and target and targets.owners.get(target, label) != label:
            target = None
        if not moving and target and kind == 'light' and event['enabled']:
            if target in targets.used_lights:
                target = None
            else:
                targets.used_lights.add(target)
        if moving and target == event['target']:
            continue
        changes[state, index] = target
        st.switch_report.append(dict(parent=label, kind=kind, target=old['name'], state=state,
                                     how='reconnected' if target else 'detached', export=target))
    return changes


def _write(st, targets, original, actor, label, changes):
    extras = targets.extra.pop(label, [])
    if not (changes or extras):
        return
    for kind, target, name in extras:
        st.switch_report.append(dict(parent=label, kind=kind, target=name, how='group', export=target))
    st.switches.append(break_actions.apply(st.g, st.p, original, actor, changes,
                                          [(kind, target) for kind, target, _ in extras]))


def apply(st):
    """Run after edits_in_place. Avoid rewriting untouched props, the source and staged templates."""
    if not (st.break_effects or st.made):
        return
    targets = Targets(st)
    for c, (original, actor, *_) in zip(st.made, st.poses):
        label = c.get('label') or c['actor']
        if c.get('state') == 'destroyed':
            continue
        if c.get('generated'):
            if (c['generated'].get('build') or {}).get('breaks'):
                _write(st, targets, original, actor, label, {})
            continue
        if st.p.cls(original) not in native_copy.BREAKABLE:
            continue
        _write(st, targets, original, actor, label, _changes(st, targets, c, original, label))
    for label in list(targets.extra):
        actor = st.p.by_name.get(PL + label)
        if actor not in targets.listed or st.p.cls(actor) not in native_copy.BREAKABLE:
            raise ValueError(f'Break together needs a placed breakable prop, missing {label}')
        _write(st, targets, actor, actor, label, {})


def verify(q, records):
    listed = set(native_copy.level_actors(q))
    for record in records:
        break_actions.verify(q, record)
        if record['actor'] not in listed or any(link['target'] not in listed for link in record['links']):
            raise ValueError(f"{q.name(record['actor'])} has a break action outside the level")
