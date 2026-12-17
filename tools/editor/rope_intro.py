"""Give a dropship mission a fast-rope intro, keeping any separate mission-level landing.

The stock fast-rope case for Police Station puts its rig just off its six soldier starts
(F-328). Move that case with the squad's frame, preserving the rig's offset and yaw. A
Long War evac volume that identifies a zone selects its own copy of that same action
(F-356). The moved case remains the fallback when the volume identifies no zone.
"""
import json
import struct
import sys

import mapsini
import outputnames
import spawns


DROPSHIP, FASTROPE = outputnames.INTROS[:2]
DONOR = 'URB_PoliceStation'
FRAME = [[2352.0, -44.0, 0.0], 16384]     # Police Station's data recovery landing


def replaces(skyranger, kind, compiled=False):
    """Only convert a dropship record. An EXALT landing keeps its own fast-rope case."""
    if kind != DROPSHIP or not isinstance(skyranger, dict):
        return False
    # Name checks see the project document. The package stage sees the compiler's resolved frame.
    if compiled:
        return skyranger.get('flight') == 'rope'
    return skyranger.get('rope') is True and spawns.valid_skyranger(skyranger)


def copy_name(variant, records, own):
    """Keep separate files for a map's own landing and a mission level's different landing."""
    native = {FASTROPE.casefold()}
    if own:
        native.add(outputnames.copy_name(FASTROPE, own).casefold())
    mixed = any(s.casefold() in native for r in records for s in mapsini.slot_streams(r))
    return outputnames.copy_name(outputnames.ROPE_INTRO if mixed else FASTROPE, variant)


def chain_for(src, zones, error):
    """Resolve the compiler's squad frames to rig positions using the installed cinematic."""
    import kismet_links
    try:
        anchors = kismet_links.intro_anchors(str(src))
    except (OSError, ValueError, struct.error) as problem:
        raise error('Cannot read the fast-rope rig from %s.upk: %s' % (FASTROPE, problem)) from None
    donor = next((a for name, places in anchors.items() if name.casefold() == DONOR.casefold()
                  for a in places if a['group'] in (None, 0)), None)
    if not donor or not donor['flight']:
        raise error('No fast-rope flight for %s in %s.upk.' % (DONOR, FASTROPE))
    chain = []
    for zone in zones:
        frame = dict(old=FRAME, new=[zone['location'], zone['yaw']])
        location, rotation = spawns.follow(frame, donor['location'], donor['rotation'])
        chain.append(dict(zone=zone['zone'], box=zone['box'], location=location, yaw=rotation[1], event=donor['flight']))
    return chain


def write(build, cooked_dir, stream, tool, error, *, plan=None, copy=None):
    """Use the same switch, move and end writers as a moved mission-level landing."""
    plan = plan or build.skyranger
    landing = plan.get('rope')
    if not landing:
        raise error('Fast-rope needs a landing for the squad. Check Landing zones.')
    copy = copy or build.copy_name(stream)
    dst = cooked_dir / (copy + '.upk')
    report = build.work / ('intro-copy-%s.json' % stream)
    moves = build.work / ('landing-moves-%s.json' % stream)
    frame = dict(old=FRAME, new=[landing['location'], landing['yaw']])
    moves.write_text(json.dumps([dict(index=0, frame=frame, level=True)]) + '\n', encoding='utf-8', newline='\n')
    src = build.stream_file(FASTROPE)
    args = [sys.executable, '-B', '-u', tool, src, dst, DONOR, build.variant, '--report', report, '--landing-moves', moves]
    zones = plan.get('chain')
    if zones:
        path = build.work / 'rope-chain.json'
        path.write_text(json.dumps(chain_for(src, zones, error)) + '\n', encoding='utf-8', newline='\n')
        args += ['--chain', path]
    build.tool(None, args, build.work / 'logs' / ('intro-copy-%s.log' % stream))
    made = json.loads(report.read_text(encoding='utf-8')) if report.is_file() else {}
    if not dst.is_file() or not made.get('moved') or made.get('notFound'):
        raise error('No usable fast-rope landing for %s in %s.upk.' % (DONOR, FASTROPE))
    chain = made.get('chain') or []
    if zones and (not chain or any(len(row.get('zones') or []) != len(zones) for row in chain)):
        raise error('Could not route the fast-rope intro to the selected landing zones.')
    build.stage('intro', stream=stream, donor=DONOR, moved=made['moved'], levels=made.get('levels') or [],
                **({'chain': chain} if chain else {}))
    return copy
