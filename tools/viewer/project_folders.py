"""Explicit project-library operations. Paths in a request are checks against the store's listing, never file handles."""
import atomic_files
import pictures
import project_paths
from projects import FORBIDDEN, RESERVED, ProjectError, os_reason


def new_path(store, parent, name, current=None):
    if (not isinstance(name, str) or not name.strip() or name != name.strip() or name.endswith('.') or len(name) > 255
            or FORBIDDEN.search(name) or name.split('.')[0].strip().upper() in RESERVED
            or project_paths.reserved(name, parent == store.root) or name.casefold() == 'projects (root)'):
        raise ProjectError(400, 'Choose a valid folder name. The editor reserves .workshop, packs and Projects (root).')
    target = parent / name
    if name.casefold() in project_paths.occupied(parent) and (target != current or name == current.name):
        raise ProjectError(409, f'“{name}” is already in use. Choose another folder name.')
    return target


def _folder(store, request, apply):
    action, folder = request['action'], request.get('folder')
    if action == 'create':
        target = new_path(store, store.root, request.get('name'))
        if apply: target.mkdir(parents=True)
    else:
        if not folder: raise ProjectError(400, 'The Projects root cannot be renamed.')
        source = store.directory(folder)
        target = new_path(store, source.parent, request.get('name'), source)
        if apply: atomic_files.move_new(source, target)
    return dict(folder=target.relative_to(store.root).as_posix())


def _pair(store, item, row):
    """Recheck the actual bytes. Only carry the neighbouring picture named in those bytes."""
    if not row or item.get('path') != row['path'] or item.get('revision') != row['revision']:
        raise ProjectError(409, 'A selected project moved or changed. Refresh the project list.')
    doc, _, digest, path = store.capture(row['id'])
    if doc.get('revision') != item['revision'] or path.relative_to(store.root).as_posix() != item['path']:
        raise ProjectError(409, 'The project changed during the move. Refresh the project list.')
    files = [path]
    picture = pictures.beside(path)
    if pictures.named(doc) and project_paths.safe(store.root, picture) and picture.is_file():
        if pictures.sha256(picture.read_bytes()) == pictures.named(doc):
            files.append(picture)
    stamp = [digest, pictures.named(doc) if len(files) == 2 else None]
    if 'stamp' in item and item['stamp'] != stamp:
        raise ProjectError(409, f'“{row["path"]}” or its picture changed. It cannot be moved back safely.')
    return files, stamp


def _plan(store, items, remove):
    if not isinstance(items, list) or (not items and not remove):
        raise ProjectError(400, 'Supply the projects to move.')
    rows = {p['id']: p for p in store.list() if not p.get('error')}
    changes, reverse, seen, occupied = [], [], set(), {}
    for item in items:
        if not isinstance(item, dict): raise ProjectError(400, 'Expected a project with its path and revision.')
        key = store.check_id(item.get('id'))
        if key in seen: raise ProjectError(400, 'Select each project only once.')
        seen.add(key)
        row = rows.get(key)
        files, stamp = _pair(store, item, row)
        dest = store.directory(item.get('to'))
        if remove and (files[0].parent != remove or dest != store.root):
            raise ProjectError(409, 'Only the projects of this folder can move to the root when removing it.')
        if dest == files[0].parent: continue
        if dest not in occupied: occupied[dest] = project_paths.occupied(dest)
        for source in files:
            name = source.name.casefold()
            if name in occupied[dest]:
                raise ProjectError(409, f'“{source.name}” would collide in the destination. No files were moved.')
            occupied[dest].add(name)
            changes.append((source, dest / source.name))
        reverse.append(dict(id=key, path=(dest / files[0].name).relative_to(store.root).as_posix(),
                            revision=row['revision'], to=row['folder'], stamp=stamp))
    if remove:
        other = set(remove.iterdir()) - {p for p, _ in changes}
        if other:
            raise ProjectError(409, f'The folder also contains “{min(other).name}”. Move it out first or refresh the list.')
    return changes, reverse


def _perform(store, changes, remove):
    done = []
    try:
        for source, target in changes:
            if not project_paths.safe(store.root, source) or not project_paths.safe(store.root, target.parent):
                raise OSError('A file or folder changed during the move.')
            atomic_files.move_new(source, target)
            done.append((source, target))
        if remove: remove.rmdir()    # only an empty folder, even if something appeared after preflight
    except OSError as error:
        left = []
        for source, target in reversed(done):
            try:
                if not project_paths.safe(store.root, source.parent) or not project_paths.safe(store.root, target):
                    raise OSError('Folder changed.')
                atomic_files.move_new(target, source)
            except OSError:
                left.append(target.relative_to(store.root).as_posix())
        reason = 'Files still at their new paths: ' + ', '.join(left) if left else 'No files moved.'
        raise ProjectError(409, f'The move failed ({os_reason(error)}). {reason}', remaining=left) from None
    finally:
        store._scan()


def change(store, request):
    """Preview or apply a checked operation, including a reverse move returned by a previous operation."""
    if not isinstance(request, dict) or request.get('action') not in ('create', 'rename', 'remove', 'move'):
        raise ProjectError(400, 'Choose create, rename, remove or move.')
    apply = request.get('apply') is True
    with store.lock:
        try:
            store._scan(strict=True)
            if request['action'] in ('create', 'rename'):
                return _folder(store, request, apply)
            remove = None
            if request['action'] == 'remove':
                if not request.get('folder'): raise ProjectError(400, 'The Projects root cannot be removed.')
                remove = store.directory(request['folder'])
            changes, reverse = _plan(store, request.get('moves'), remove)
            if apply: _perform(store, changes, remove)
            return dict(count=len(reverse), undo=reverse if apply and not remove else [])
        except OSError as error:
            raise ProjectError(409, f'The folder operation failed: {os_reason(error)}.') from None
