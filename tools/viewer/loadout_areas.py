"""LWR's squad selection screen takes the last digit after | as the Area of Operations.
The other localized entries are special cases, not selectable with a single digit.
"""
from pathlib import Path
import re


LABELS = ('Commercial District', 'Compound', 'Construction Site', 'Waterfront', 'Roadway',
          'Wilderness', 'Rural', 'Water Channel', 'Railway', 'Cemetery')
KEYS = tuple(label.lower().replace(' ', '-') for label in LABELS)
_ENTRY = re.compile(r'm_strLabelSimMission\[([0-9])\]\s*=\s*"([^"]+)"', re.I)


def choices(game):
    """Return the ten IDs and a preview from the local English text, never copied into a build."""
    rows = [dict(id=i, label=label, key=KEYS[i]) for i, label in enumerate(LABELS)]
    path = Path(game) / 'XEW/XComGame/Localization/INT/XComStrategyGame.int'
    try:
        data = path.read_bytes()
        source = data.decode('utf-16' if data.startswith((b'\xff\xfe', b'\xfe\xff')) else 'utf-8-sig')
    except (OSError, UnicodeError):
        return rows
    inside = False
    for line in source.splitlines():
        line = line.strip()
        if line.startswith('['):
            inside = line.lower() == '[xgchoosesquadui]'
        elif inside and (match := _ENTRY.fullmatch(line)):
            rows[int(match[1])]['text'] = match[2].replace('\\n', '\n')
    return rows
