"""Published build sizes. Count the files the builder writes, excluding work folders and unrelated files.

A package carries the last measurements for its other lighting, compression and paint settings.
The current size comes from disk, including the manifest itself, after publication.
"""
from pathlib import Path

import installs
import settings


def installed_files(folder, manifest):
    """The install set, largest first, including intros, patches and other streams."""
    return sorted(((src.stat().st_size, name) for name, src in installs.package_members(Path(folder), manifest)), reverse=True)


def measure(folder, manifest, files=None):
    """Use the same file set as Install. A missing or incomplete build has no measured total."""
    if not isinstance(manifest.get('files'), dict):
        return {}
    folder = Path(folder)
    try:
        files = installed_files(folder, manifest) if files is None else files
        main = f"{settings.COOKED}/{manifest.get('variant') or folder.name}.upk"
        main_bytes = next((size for size, name in files if name == main), None)
        if main_bytes is None:
            return {}
        packages = sum(size for size, _ in files)
        metadata = (folder / 'manifest.json').stat().st_size
        readme = folder / 'README.txt'
        if readme.is_file():
            metadata += readme.stat().st_size
    except (OSError, installs.InstallError):
        return {}
    return dict(folderBytes=packages + metadata, packageBytes=packages, mainBytes=main_bytes,
                packageCount=len(files), metadataBytes=metadata)


def history(manifest):
    """Only numeric measurements and actual booleans, one per mode, from a previous manifest."""
    rows = manifest.get('previousSizes')
    if not isinstance(rows, list):
        return []
    seen, valid = set(), []
    for row in rows[:8]:
        if not isinstance(row, dict):
            continue
        mode = {k: row.get(k) for k in ('quick', 'compact', 'paint256')}
        sizes = {k: row.get(k) for k in ('revision', 'folderBytes', 'packageBytes')}
        if (all(type(v) is bool for v in mode.values()) and tuple(mode.values()) not in seen
                and all(type(v) is int and v >= 0 for v in sizes.values())
                and sizes['folderBytes'] >= sizes['packageBytes'] > 0):
            valid.append(dict(mode, **sizes))
            seen.add(tuple(mode.values()))
    return valid


def previous(folder, manifest, quick, options):
    """Remember an older package before replacing it. Absent flags on old builds mean off."""
    if not manifest:
        return []
    current = dict(quick=quick, compact=bool(options.get('compact')), paint256=bool(options.get('paint256')))
    rows = history(manifest)
    old = manifest.get('packageOptions') or {}
    revision = manifest['project'].get('revision')
    if isinstance(old, dict) and type(revision) is int and manifest.get('compressed'):
        size = measure(folder, manifest)
        if size:
            rows.insert(0, dict(quick=bool(manifest.get('quick')), compact=old.get('compact') is True,
                                paint256=old.get('paint256') is True, revision=revision,
                                folderBytes=size['folderBytes'], packageBytes=size['packageBytes']))
    return [r for r in rows if any(r[k] != v for k, v in current.items())][:8]
