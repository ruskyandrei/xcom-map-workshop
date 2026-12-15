"""One writer for a file replaced whole: a project, a record, a picture, an index (KB-10).

A file the editor keeps is written to a temporary file beside it and then put in its place with one replace, so a
crash or a full disk never leaves it cut short. On Windows the replace is refused for a moment (a PermissionError)
while another program holds either file: a virus scanner, a backup or search indexer, an editor that has it open.
`replace` tries again through that moment, as the game install's records always did; before this module only they
did, and a project's Save could fail with "could not be written" where a second try a moment later would have worked.

  replace(temp, path)       os.replace, tried again while Windows refuses it; also for a file moved aside
  write_bytes(path, data)   the bytes written to a temporary file beside `path`, then replace; the temporary file
                            removed on a failure
  write_text(path, text)    the same for text, its line ends as they are in `text`
  write_once(path, make)    a file of a folder several writers fill with the same files: kept as it is when it is
                            there, else make()'s bytes written as write_bytes writes them (a donor map's library
                            pieces, whose files the page may be reading while another piece of that map is written)

A writer keeps what is its own around these: its lock, whether it flushes to the disk (`sync`), a read-back before
the replace (mapsini.write_checked), the temporary file's name where something else looks for it (the install's
change journal), and its error's words."""
import os
from pathlib import Path
import time
import uuid

# a replace that Windows refuses is tried this many times in all, PAUSE seconds apart (about a second): what the game
# install's ledger and config writers always waited
TRIES = 50
PAUSE = 0.02


def move_new(source, target):
    """Move a project file or directory to a free name. Never replace an existing destination."""
    for attempt in range(TRIES):
        try:
            # Windows rename refuses an existing target. POSIX rename would replace a file.
            if os.name != 'nt' and not source.is_dir():
                os.link(source, target)
                try: source.unlink()
                except OSError:
                    target.unlink()
                    raise
            else:
                if source != target and os.path.lexists(target): raise FileExistsError(str(target))
                os.rename(source, target)
            return
        except PermissionError:
            if attempt == TRIES - 1: raise
            time.sleep(PAUSE)


def replace(temp, path):
    """os.replace(temp, path), tried again while Windows refuses it with a PermissionError (another program holds one
    of the two files for a moment), the last refusal raised after TRIES tries. Any other error is raised at once.
    `temp` is left where it is when the replace fails: it may be a file moved aside, not a temporary one."""
    for attempt in range(TRIES):
        try:
            os.replace(temp, path)
            return
        except PermissionError:
            if attempt == TRIES - 1:
                raise
            time.sleep(PAUSE)


def write_bytes(path, data, temp=None, sync=False):
    """`path` given the bytes `data` whole: written to `temp` (by default `<name>.tmp` beside it), flushed to the disk
    too when `sync`, then put in its place with `replace`. On any failure the temporary file is removed and the error
    raised, and the file at `path` is as it was."""
    path = Path(path)
    temp = path.with_name(path.name + '.tmp') if temp is None else Path(temp)
    try:
        with open(temp, 'wb') as stream:
            stream.write(data)
            if sync:
                stream.flush()
                os.fsync(stream.fileno())
        replace(temp, path)
    except BaseException:
        try:
            temp.unlink(missing_ok=True)
        except OSError:
            pass
        raise


def write_text(path, text, temp=None, sync=False, encoding='utf-8'):
    """`path` given `text` whole, as write_bytes gives bytes: encoded with `encoding`, its line ends as they are in
    `text` (Windows' '\\r\\n' is never added)."""
    write_bytes(path, text.encode(encoding), temp=temp, sync=sync)


def write_once(path, make):
    """`path` kept as it is when a file is there, else given the bytes `make()` gives, whole (write_bytes, through a
    temporary file of its own name). For a folder that several writers fill with the same files while they may be
    read: written again in place, a file a reader had been given could be read cut short (a library piece's texture
    read by the page while another piece of its map was exported: "not a DDS file"). Gives whether it wrote."""
    path = Path(path)
    if path.is_file():
        return False
    write_bytes(path, make(), temp=path.with_name('%s.%s.part' % (path.name, uuid.uuid4().hex[:8])))
    return True
