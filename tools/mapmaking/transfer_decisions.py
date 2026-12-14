"""What to do about a write to the user's editor that may have been cut short, decided from what it was to make and
what the editor holds now (project_patch.py's publish, put and recover, and prefab import and its recover). Nothing
here reads a file or asks a server: the caller observes, this decides, the caller acts.

A transfer is kept in the workspace before its first request (project_patch.py `Transfer`): what it was to send and
the last phase read back as made.

    prepared      kept; nothing sent is known to have been made
    first-saved   a publish's first save (the project without its picture) read back as made, at `revision`
    picture-kept  the picture read back by its hash, the project still at `revision`
    imported      a prefab's import read back as made, at `revision` (its preview not yet)

What the editor holds is observed whole before anything is decided: which store answers (the transfer's own projects
folder, another, or none), the document (absent only on a 404; one that could not be read is no answer), whether a
page keeps unsaved changes of it, whether it keeps the transfer's picture by its hash, and the picture it keeps as the
current one (a page's choice not saved yet is one).

A decision is one of:
    create    nothing of the transfer was made and the editor has no such project: the same first save, the same id,
              on revision 0
    resume    the editor holds exactly what the transfer made so far, on the revision it made: what is missing, from
              `start` ('picture' or 'final'; 'preview' for a prefab) on `revision`
    finalize  the editor holds exactly what the transfer was to make: nothing to send; its save becomes the baseline
    not-made  (a prefab) the import was never made: nothing to finish; it is previewed again
    stop      anything else (another save, a draft, another picture chosen, the project gone, no answer): nothing is
              sent; `status` and `code` say why
A resume or a create is made with the same conditions checked by the editor as it writes, so a change between this
decision and the write stops it there.
"""
from command_results import CONFLICT, OK, UNAVAILABLE

PREPARED, FIRST_SAVED, PICTURE_KEPT, IMPORTED = 'prepared', 'first-saved', 'picture-kept', 'imported'
PHASES = (PREPARED, FIRST_SAVED, PICTURE_KEPT, IMPORTED)

SERVER_KEYS = ('revision', 'savedAt', 'created')            # a project's: written by the server's save alone
PREFAB_SERVER_KEYS = SERVER_KEYS + ('schemaVersion',)       # a prefab's: an import stores the schema it writes


class Decision:
    def __init__(self, action, code, message, status=OK, start=None, revision=None):
        self.action, self.code, self.message, self.status, self.start, self.revision = action, code, message, status, start, revision

    @property
    def writes(self):
        """Whether carrying it out sends anything to the editor."""
        return self.action in ('create', 'resume')

    def as_dict(self):
        return dict(action=self.action, code=self.code, message=self.message, status=self.status, start=self.start,
                    revision=self.revision)

    def __repr__(self):
        return 'Decision(%s)' % ', '.join('%s=%r' % kv for kv in self.as_dict().items())


def stop(code, message, status=CONFLICT):
    return Decision('stop', code, message, status)


def same_project(a, b):
    """Whether two project documents hold the same project: every key compared, the server's own apart."""
    if not isinstance(a, dict) or not isinstance(b, dict): return False
    return {k: v for k, v in a.items() if k not in SERVER_KEYS} == {k: v for k, v in b.items() if k not in SERVER_KEYS}


def same_prefab(a, b):
    """Whether two prefab documents hold the same prefab: every key compared, the server's own and the schema an
    import writes apart."""
    if not isinstance(a, dict) or not isinstance(b, dict): return False
    return {k: v for k, v in a.items() if k not in PREFAB_SERVER_KEYS} == {k: v for k, v in b.items() if k not in PREFAB_SERVER_KEYS}


def _store(observed):
    """A stop when the store that answers is not the transfer's (or none answers), else None."""
    if observed.get('store') == 'none':
        return stop('no-editor', 'no editor answers there: nothing was sent, and the transfer is kept', UNAVAILABLE)
    if observed.get('store') == 'other':
        return stop('other-editor', 'the editor there keeps its projects elsewhere than the one the transfer was made to: '
                    'nothing was sent')
    return None


def decide_project(transfer, observed):
    """A project's transfer (publish or put) against the editor's project now.

    transfer: {kind: 'publish' | 'put', id, expected (the revision its first save was made on: 0 for a publish),
               phase, revision (the revision read back for its phase, or None), first (a publish's save without the
               picture, or None when it has no picture), final (the save it ends with), before (a put's baseline),
               picture (the SHA-256 of the picture it sends, or None), pictureBefore (the editor's kept current
               picture when it began, or None)}
    observed: {store: 'same' | 'other' | 'none', project (the document, None when the editor says there is none, or
               'unreadable'), drafts (how many drafts are kept), kept (whether the transfer's picture is kept by its
               hash), current (the SHA-256 of the kept current picture, or None)}
    """
    wrong = _store(observed)
    if wrong: return wrong
    doc = observed.get('project')
    if doc == 'unreadable':
        return stop('unreadable', 'the editor could not be asked for the project: nothing was sent, and the transfer is kept',
                    UNAVAILABLE)
    kind, picture = transfer['kind'], transfer.get('picture')
    if doc is None:
        if kind == 'publish' and transfer['phase'] == PREPARED:
            return Decision('create', 'absent', 'the editor has no project %s: the same first save can be sent again, on '
                            'revision 0' % transfer['id'], start='first', revision=0)
        return stop('gone', 'the editor no longer has the project %s that the transfer %s: it was deleted there, or this '
                    'is another store; it is never made anew without the user\'s word'
                    % (transfer['id'], 'made' if kind == 'publish' else 'updates'))
    if observed.get('drafts'):
        return stop('draft', 'a page of the editor keeps unsaved changes of the project: the user saves or discards them '
                    'there first')
    if same_project(doc, transfer['final']) and (picture is None or observed.get('kept')):
        return Decision('finalize', 'made', 'the editor holds the project as the transfer was to leave it (revision %s): '
                        'nothing is sent' % doc.get('revision'), revision=doc.get('revision'))
    if kind == 'publish':
        first = transfer.get('first')
        made_on = transfer.get('revision') if transfer['phase'] != PREPARED else transfer['expected'] + 1
        if first is not None and same_project(doc, first) and doc.get('revision') == made_on:
            if observed.get('current') not in (None, picture):
                return stop('picture-choice', 'the editor keeps another picture as the project\'s, not saved yet: the '
                            'user\'s choice is kept')
            return Decision('resume', 'first-saved', 'the editor holds the project\'s first save, exactly, at revision %s: '
                            'its picture %s and a save naming it on that revision finish it'
                            % (made_on, 'is kept already' if observed.get('kept') else 'is sent'),
                            start='final' if observed.get('kept') else 'picture', revision=made_on)
        return stop('moved', 'the editor\'s project is no longer what the transfer made (revision %s): a save made there '
                    'since is the user\'s' % doc.get('revision'))
    if doc.get('revision') == transfer['expected'] and same_project(doc, transfer.get('before')):
        if observed.get('current') not in (transfer.get('pictureBefore'), picture):
            return stop('picture-choice', 'the editor keeps another picture as the project\'s, not saved yet: the user\'s '
                        'choice is kept')
        return Decision('resume', 'unchanged', 'the editor\'s project is still the baseline (revision %s): the update was '
                        'not made, and can be sent again on that revision' % doc.get('revision'),
                        start='picture' if picture and not observed.get('kept') else 'final', revision=doc.get('revision'))
    return stop('moved', 'the editor\'s project is neither the baseline the update was made on nor the update (revision %s): '
                'a save made there since is the user\'s' % doc.get('revision'))


def decide_prefab(transfer, observed):
    """A prefab's import against the editor's library now. A prefab is never imported again here: what is left of an
    import that was made is its preview picture.

    transfer: {id, target: {revision (0: the library had none), picture (its preview's SHA-256, or None)}, phase
               (prepared or imported), revision (the imported revision read back, or None), document (what was
               imported), picture (the preview's SHA-256, or None)}
    observed: {store, prefab (the document, None when absent, or 'unreadable'), drafts, current (the kept preview's
               SHA-256, or None)}
    """
    wrong = _store(observed)
    if wrong: return wrong
    doc = observed.get('prefab')
    if doc == 'unreadable':
        return stop('unreadable', 'the editor could not be asked for the prefab: nothing was sent', UNAVAILABLE)
    target = transfer['target']
    if doc is None:
        if transfer['phase'] == PREPARED and not target.get('revision'):
            return Decision('not-made', 'not-made', 'the editor\'s library has no prefab %s: the import was not made, and '
                            'nothing of it is there' % transfer['id'])
        return stop('gone', 'the editor\'s library no longer has the prefab %s: deleted there since' % transfer['id'])
    if observed.get('drafts'):
        return stop('draft', 'a page of the editor keeps unsaved changes of the prefab: the user saves or discards them first')
    if same_prefab(doc, transfer['document']):
        if transfer.get('picture') is None or observed.get('current') == transfer['picture']:
            return Decision('finalize', 'made', 'the editor\'s library holds the prefab as it was imported (revision %s)%s: '
                            'nothing is sent' % (doc.get('revision'), ', with its preview' if transfer.get('picture') else ''),
                            revision=doc.get('revision'))
        made_on = transfer.get('revision') if transfer['phase'] == IMPORTED else target.get('revision', 0) + 1
        if doc.get('revision') != made_on:
            return stop('moved', 'the library\'s prefab was saved again since the import (revision %s, not %s): a new review '
                        'is needed' % (doc.get('revision'), made_on))
        if observed.get('current') != target.get('picture'):
            return stop('preview-changed', 'the library\'s preview of the prefab was changed since the review: a new review '
                        'is needed')
        return Decision('resume', 'imported', 'the editor\'s library holds the prefab as imported (revision %s), without '
                        'its preview: the preview alone is sent' % made_on, start='preview', revision=made_on)
    if transfer['phase'] == PREPARED and doc.get('revision') == target.get('revision'):
        return Decision('not-made', 'not-made', 'the library\'s prefab is still the one reviewed (revision %s): the import '
                        'was not made' % doc.get('revision'))
    return stop('moved', 'the library\'s prefab is not the one imported (revision %s): a save made there since is the '
                'user\'s' % doc.get('revision'))
