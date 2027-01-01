"""One-way links from a prop's damage events to the level's emitters, lights and ambient sounds.

Read effective source actions by their slot in the complete event array, including empty switch targets.
Apply changes to those slots in the *grown* actor. Its actions may already be clones, or actions made by
model_breaks. Preserve the rest of each event (in particular its time and turns), the order of unrelated
actions, and the source actor and shared archetypes. Recheck the arrays and the linked objects after writing.
"""
from collections import Counter
import hashlib
import struct

import light_factory
import model_breaks
import native_copy
import native_lights
import props as legacy_props


DESTROYED = 'DestroyedEvents'
STATES = (DESTROYED, 'DamagedEvents')
SWITCHES = {
    'effect': ('XComDestructibleActor_Action_ToggleEffect', 'Emitter'),
    'light': ('XComDestructibleActor_Action_ToggleLight', 'Light'),
    'sound': ('XcomDestructibleActor_Action_ToggleSoundCue', 'Sound'),
}
DESTROY_ACTOR = 'XComDestructibleActor_Action_DestroyActor'
REMOTE = 'XComDestructibleActor_Action_RemoteEvent'
ACTIONS = {cls: (kind, field) for kind, (cls, field) in SWITCHES.items()}
ACTIONS.update({REMOTE: ('remote', 'RemoteEvent'), DESTROY_ACTOR: ('effect', 'TargetActor')})
TARGETS = {
    'effect': ('Emitter',),
    'sound': ('AmbientSound', 'AmbientSoundSimple', 'AmbientSoundSimpleToggleable', 'AmbientSoundMovable'),
    'light': ('PointLight', 'PointLightMovable', 'PointLightToggleable',
              'SpotLight', 'SpotLightMovable', 'SpotLightToggleable'),
}


def read(p, actor, *, include_cleanup=False):
    """Effective switches and remote events. Indices count every event, even a row without an action.

    A DestroyActor with an empty slot can be a staged emitter whose target was cut during transplant.
    Leave actions naming other props out of the effect list. Only the writer needs the second
    action paired with a simple sound when a previously built prop becomes a donor.
    """
    out = []
    for state in STATES:
        for index, row in enumerate(p.structs(p.effective(actor, state))):
            action = row.get(('Action', 0), {}).get('value', 0)
            if action <= 0:
                continue
            cls = p.cls(action)
            if cls not in ACTIONS:
                continue
            kind, field = ACTIONS[cls]
            target = p.effective(action, field, '' if cls == REMOTE else 0)
            if cls == DESTROY_ACTOR and target and p.cls(target) != 'Emitter':
                if not include_cleanup or p.cls(target) != 'AmbientSoundSimple':
                    continue
                kind = 'removeSound'
            out.append(dict(kind=kind, target='' if target == 'None' else target, action=action,
                            state=state, index=index, enabled=p.effective(action, 'bEnabled', True) is not False))
    return out


def _target(g, actor, kind, target):
    if kind not in TARGETS or type(target) is not int or not 0 < target <= len(g.entries):
        raise ValueError(f'Invalid {kind} target {target!r} for break action')
    entry = g.entries[target - 1]
    if entry.outer != g.entries[actor - 1].outer or light_factory.class_of(g, entry.cls) not in TARGETS[kind]:
        raise ValueError(f'Break action target {target} must be a {kind} actor in the prop’s level')


def _new(g, actor, kind, target):
    """Use the same import, export and net object rules as the other actions on a generated model."""
    cls, field = (DESTROY_ACTOR, 'TargetActor') if kind == 'removeSound' else SWITCHES[kind]
    path = 'XComGame.' + cls
    found = model_breaks._imports(g, model_breaks._class_rows([path]))
    props = [(field, 'object', target)]
    if kind == 'sound':
        props.append(('bStopOnly', 'bool', True))
    return model_breaks._object(g, found[path], actor, cls, props, actor)


def _point(g, walker, actor, action, source, target, shared):
    """Retarget the grown action. An inherited or reused action needs a private instance for this event."""
    entry = g.entries[action - 1]
    cls = light_factory.class_of(g, entry.cls)
    if cls != walker.p.cls(source['action']):
        raise ValueError(f'Unexpected {cls} in {source["state"]} at {source["index"]}')
    private = entry.outer == actor and not shared
    if target is None and not private:
        return None
    # Switches have a plain object's net index, then tagged properties. Clear a dropped private
    # action's reference too, since the light exporter reads every action under the prop.
    data = g.export_data(action)
    field = ACTIONS[cls][1]
    if cls == REMOTE:
        if target is not None:
            raise ValueError('A remote event cannot be pointed at a level actor')
        kind, value = 'NameProperty', struct.pack('<ii', g.name('None'), 0)
    else:
        kind, value = 'ObjectProperty', struct.pack('<i', target or 0)
    data = native_lights.set_property(walker, g, data, 4, field, kind, None, value)
    if private:
        g.relocate(action, bytes(data))
        return action
    struct.pack_into('<i', data, 0, g.next_net_index(actor))
    return g.new_export(entry.cls, actor, cls, data, archetype=entry.get('<i', 20), flags=model_breaks.OBJECT_FLAGS)


def _rows(walker, data, start, original, state):
    """Raw event structs with the clone's own references, or the archetype's array if inherited."""
    tag = native_copy.find_prop(walker, data, start, len(data), state + '[0]')
    raw = data[tag[2]:tag[2] + tag[3]] if tag else walker.p.effective(original, state, bytes(4))
    if len(raw) < 4 or struct.unpack_from('<i', raw)[0] < 0:
        raise ValueError(f'Invalid {state} array')
    return [bytearray(raw[a:b]) for a, b in native_copy.struct_elements(walker, raw, 0, len(raw))]


def _sound_cleanup(g, walker, actor, state, pending, record):
    """A Simple actor can keep playing after ToggleSoundCue (EXP-271). Remove the actor too.
    Copy the switch event's timing. Leave the component, authored sound node and private cue intact.
    Ordinary AmbientSound actors stop with ToggleSoundCue alone.
    """
    out = []
    for target, row in pending.items():
        entry = g.entries[target - 1]
        if light_factory.class_of(g, entry.cls) != 'AmbientSoundSimple':
            continue
        # DestroyActor skips static or protected actors. Keep the game's Simple defaults
        # explicit on the instance, even for a prefab with an archetype of its own.
        data = g.export_data(target)
        start = legacy_props.props_start(data, dict(off=0, size=len(data), flags=entry.get('<Q', 24)), g.names)
        for flag in ('bStatic', 'bNoDelete'):
            data = native_lights.set_property(walker, g, data, start, flag, 'BoolProperty', None, bytes(1))
        if data != g.export_data(target):
            g.relocate(target, bytes(data))
        action = _new(g, actor, 'removeSound', target)
        out.append(native_lights.set_property(walker, g, bytearray(row), 0, 'Action', 'ObjectProperty', None,
                                              struct.pack('<i', action)))
        record.setdefault('soundCleanup', []).append(dict(state=state, target=target, action=action))
    return out


def _rewrite(g, walker, actor, rows, state, links, changes, additions, record):
    """Keep the event data around each changed Action reference. Append new events only on destruction."""
    uses = Counter(link['action'] for link in links.values())
    keep, on, pending = [], set(), {}
    for index, row in enumerate(rows):
        key = state, index
        link = links.get(key)
        if link and key in changes:
            at = walker.value(row, 0, len(row), 'Action[0]')
            if at is None:
                raise ValueError(f'Missing break action in {state} at {index}')
            action = struct.unpack_from('<i', row, at)[0]
            target = changes[key]
            if link['enabled'] and link['kind'] == 'sound' and ('sound', target) in on:
                target = None
            made = _point(g, walker, actor, action, link, target, uses[link['action']] > 1)
            if target is None:
                continue
            struct.pack_into('<i', row, at, made)
            link = dict(link, action=made, target=target, index=len(keep))
            record['links'].append(link)
        if link and link['enabled']:
            on.add((link['kind'], link['target']))
            if link['kind'] == 'sound' and (key in changes or ('sound', link['target']) in additions):
                pending[link['target']] = row
        keep.append(row)
    for kind, target in additions:
        if (kind, target) in on:
            continue
        on.add((kind, target))
        action = _new(g, actor, kind, target)
        record['links'].append(dict(kind=kind, target=target, action=action, state=state,
                                    index=len(keep), enabled=True))
        keep.append(model_breaks._events_value(g, [(0, action)])[4:])
        if kind == 'sound':
            pending[target] = keep[-1]
    keep.extend(_sound_cleanup(g, walker, actor, state, pending, record))
    return struct.pack('<i', len(keep)) + b''.join(keep)


def apply(g, p, original, actor, changes, additions):
    """Edit one original or copy. changes maps (state, index) to a new export or None to drop that event.
    additions is a list of (kind, export) pairs. Return the record for verify after the package is written.
    """
    walker = native_copy.Walker(p, g)
    start = native_lights.props_start(p, original)
    data = g.export_data(actor)
    record = dict(actor=actor, events={}, links=[])
    links = {(link['state'], link['index']): link for link in read(p, original, include_cleanup=True)}
    for key, target in changes.items():
        if key not in links:
            raise ValueError(f'No switch or remote event at {key} on {p.name(original)}')
        if target is not None:
            _target(g, actor, links[key]['kind'], target)
    additions = list(additions)
    for kind, target in additions:
        _target(g, actor, kind, target)
    # Rebuild a paired cleanup from the resulting switch. Leaving it untouched on a
    # second copy would remove the donor's sound as well as the copy's own.
    touched = {(k[0], links[k]['target']) for k in changes if links[k]['kind'] == 'sound'}
    touched.update((DESTROYED, t) for kind, t in additions if kind == 'sound')
    changes = dict(changes)
    for key, link in links.items():
        if link['kind'] == 'removeSound' and (key[0], link['target']) in touched:
            changes[key] = None
    for state in STATES:
        indices = [i for k, i in changes if k == state]
        extra = additions if state == DESTROYED else []
        if not indices and not extra:
            continue
        rows = _rows(walker, data, start, original, state)
        if indices and max(indices) >= len(rows):
            raise ValueError(f'Break action outside the current {state} list on {p.name(original)}')
        raw = _rewrite(g, walker, actor, rows, state, links, changes, extra, record)
        record['events'][state] = hashlib.sha256(raw).hexdigest()
        data = native_lights.set_property(walker, g, data, start, state, 'ArrayProperty', None, raw)
    if data != g.export_data(actor):
        g.relocate(actor, bytes(data))
    return record


def verify(q, record):
    """Check the final event arrays (including timing, omissions and order) and the actions they reach."""
    actor = record['actor']
    for state, digest in record['events'].items():
        if hashlib.sha256(q.own(actor, state, b'')).hexdigest() != digest:
            raise ValueError(f'{q.name(actor)} did not keep its {state} list')
    actual = {(r['state'], r['index']): r for r in read(q, actor)}
    for link in record['links']:
        if (actual.get((link['state'], link['index'])) != link or
                q.exports[link['action'] - 1]['outer'] != actor):
            raise ValueError(f'{q.name(actor)} did not keep its {link["kind"]} break action')
    for row in record.get('soundCleanup', []):
        action = row['action']
        if (q.cls(action) != DESTROY_ACTOR or q.exports[action - 1]['outer'] != actor
                or q.own(action, 'TargetActor') != row['target'] or q.cls(row['target']) != 'AmbientSoundSimple'
                or any(q.own(row['target'], flag) is not False for flag in ('bStatic', 'bNoDelete'))):
            raise ValueError(f'{q.name(actor)} did not keep its sound cleanup action')
