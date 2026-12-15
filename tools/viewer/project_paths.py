"""Which files and directories make up one project library. Relative names on the wire use '/' and '' is the root."""
import os
import stat


def linked(info):
    return stat.S_ISLNK(info.st_mode) or bool(getattr(info, 'st_file_attributes', 0) & stat.FILE_ATTRIBUTE_REPARSE_POINT)


def reserved(name, top=True):
    return name.casefold() == '.workshop' or (top and name.casefold() == 'packs')


def scan(root, *, flat=False, strict=False):
    """Return files, folder names (including empty ones) and warnings. Never follow a link into another tree."""
    files, folders, warnings = [], [], []
    def visit(parent):
        try:
            entries = sorted(parent.iterdir(), key=lambda p: p.name.casefold())
        except OSError as error:
            if isinstance(error, FileNotFoundError) and parent == root: return
            if strict: raise
            warnings.append(f'Could not read {parent.relative_to(root).as_posix()} ({error}).')
            return
        for path in entries:
            try:
                info = path.lstat()
            except OSError as error:
                if strict: raise
                warnings.append(f'Could not inspect {path.relative_to(root).as_posix()} ({error}).')
                continue
            if linked(info): continue
            if stat.S_ISDIR(info.st_mode):
                if not flat and not reserved(path.name, parent == root):
                    folders.append(path.relative_to(root).as_posix())
                    visit(path)
            elif stat.S_ISREG(info.st_mode) and path.suffix.lower() == '.json':
                files.append(path)

    visit(root)
    return files, folders, warnings


def location(root, path):
    return dict(folder='' if path.parent == root else path.parent.relative_to(root).as_posix(),
                path=path.relative_to(root).as_posix())


def safe(root, path):
    """Recheck the components of a cached path. A folder can have become a junction since the scan."""
    try:
        here = root
        for part in path.relative_to(root).parts:
            here /= part
            if linked(here.lstat()): return False
        return True
    except (OSError, ValueError):
        return False


def occupied(parent):
    return {name.casefold() for name in os.listdir(parent)} if parent.exists() else set()
