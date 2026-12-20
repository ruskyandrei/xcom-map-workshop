"""The references an asset of the workspace makes to other assets (a model's slots' materials from pictures and its
wreck, a saved look's materials), as an offer sends them to the user's library, and the content each side holds
judged through them (the asset library review's KB-184; contracts section 27c).

Each library numbers its own revisions: a material offered to the user's library is their revision 1 however many
revisions the workspace saved of it before, and their editor refuses a reference past its own revision. So a record
naming `{asset, revision}` is sent naming the user's revision wherever their library holds the very asset the
workspace's Build would take (its current revision there, matched by content digest, the asset's own references read
the same way): the reference names the same content on both sides, under each side's own number. Where their library
lacks it, or holds another content of that id, the reference is sent as it is.

What is sent is then another record than the workspace's, with another content digest (the digest covers the
revisions a record names), so every comparison of the two libraries takes both: the workspace's asset is the user's
when the user's digest is its own or that of the record as an offer would send it now (`same`).

    t = Translation(store, listing)        # the workspace's store, the user's library as /assets/library.json lists it
    sent, swapped = t.sent(kind, record)   # the record as an offer sends it, and [{kind, id, workspace, theirs, digest}]
    t.digest(kind, sent)                   # its content digest, as the user's library will hold it
    t.same(kind, aid, digest, ours)        # whether `digest`, an asset of the user's, is the workspace's `aid`
    kept, swapped = t.received(record)     # a record of the user's as a fetch keeps it: the way back

A fetch keeps the user's record whole, but for its references to assets the workspace holds as the user's library
does under another revision: those name the workspace's revision, for the workspace's store refuses a wreck named
past its own revision.

Nothing here writes or asks a server: the listing is read once by the caller.
"""
import copy

import paths
paths.use('viewer')
import asset_refs  # noqa: E402
import asset_store  # noqa: E402
from projects import ProjectError  # noqa: E402

# a reference's key in a record, and the kind of asset it names: a slot's or a look zone's `material`, a model's
# `breaks.wreck`
KEYS = dict(material='material', wreck='model')
LISTED = dict(model='models', material='materials', look='looks')       # the library listing's rows of each kind


def references(record):
    """[(the `{asset, revision}` dict as it is in `record`, the kind of asset it names)] of every reference to another
    asset the record makes, at any depth under its fields (not its bookkeeping or its files): changing a dict here
    changes `record`."""
    out = []

    def walk(value, key=None):
        if isinstance(value, dict):
            if key in KEYS and set(value) == {'asset', 'revision'}:
                if not asset_refs.reference_problem(value, KEYS[key]):
                    out.append((value, KEYS[key]))
                return
            for k, v in value.items():
                if k not in asset_store.BOOKKEEPING and k != 'files':
                    walk(v, k)
        elif isinstance(value, list):
            for v in value:
                walk(v)
    walk(record)
    return out


class Translation:
    """The workspace's assets (`store`, an asset_store.AssetStore) read against the user's library (`listing`: its
    rows by kind, each {id, revision, state, digest})."""

    def __init__(self, store, listing):
        self.store = store
        self.theirs = {}
        for kind, key in LISTED.items():
            for row in (listing or {}).get(key) or []:
                if isinstance(row, dict) and isinstance(row.get('id'), str):
                    self.theirs[(kind, row['id'])] = row
        self._equivalent = {}

    def row(self, kind, aid):
        """The user's library's row of `aid`, or None."""
        return self.theirs.get((kind, aid))

    def sent(self, kind, record):
        """(the record as an offer sends it: a copy, each reference naming the user's revision of the very asset the
        workspace holds; [{kind, id, workspace (the revision named here), theirs (the user's), digest (theirs)}] of
        each reference so changed)."""
        out = copy.deepcopy(record)
        swapped = []
        for ref, named in references(out):
            t = self.row(named, ref['asset'])
            if (t is None or t.get('state', 'ok') != 'ok' or not isinstance(t.get('revision'), int)
                    or isinstance(t.get('revision'), bool) or t['revision'] == ref['revision']
                    or t.get('digest') not in self.equivalent(named, ref['asset'])):
                continue
            swapped.append(dict(kind=named, id=ref['asset'], workspace=ref['revision'], theirs=t['revision'],
                                digest=t['digest']))
            ref['revision'] = t['revision']
        return out, swapped

    def received(self, record):
        """(a record of the user's as a fetch keeps it: a copy, each reference naming the workspace's revision of the
        very asset the user's library holds; [{kind, id, theirs (the revision it names), workspace, digest (theirs)}]
        of each reference so changed). The way back of `sent`: the workspace's store refuses a wreck named past its
        own revision."""
        out = copy.deepcopy(record)
        swapped = []
        for ref, named in references(out):
            t = self.row(named, ref['asset'])
            if t is None or t.get('state', 'ok') != 'ok':
                continue
            try:
                mine = self.store.capture(named, ref['asset'])
            except ProjectError:
                continue
            if mine[0]['revision'] == ref['revision'] or not self.same(named, ref['asset'], t.get('digest'), mine):
                continue
            swapped.append(dict(kind=named, id=ref['asset'], theirs=ref['revision'], workspace=mine[0]['revision'],
                                digest=t.get('digest')))
            ref['revision'] = mine[0]['revision']
        return out, swapped

    @staticmethod
    def digest(kind, record):
        """The content digest of `record` (asset_store.content_digest, its files by the SHA-256 the record names)."""
        return asset_store.content_digest(kind, record, {n: e['sha256'] for n, e in (record.get('files') or {}).items()})

    def equivalent(self, kind, aid):
        """{digests} that are the workspace's asset `aid` as the user's library would hold it: its own content digest,
        and that of its record as an offer sends it. Empty where the workspace has none (or can't read it)."""
        key = (kind, aid)
        if key not in self._equivalent:
            self._equivalent[key] = set()       # (while it is read: a reference back to itself finds its own digest only)
            try:
                record, _, digest = self.store.capture(kind, aid)
            except ProjectError:
                return self._equivalent[key]
            found = {digest}
            self._equivalent[key] = found
            sent, swapped = self.sent(kind, record)
            if swapped:
                found.add(self.digest(kind, sent))
        return self._equivalent[key]

    def same(self, kind, aid, digest, ours=None):
        """Whether `digest`, of an asset of the user's library, is the workspace's asset `aid` (`ours`: its capture,
        (record, files, digest), when read already): as it is here, or as an offer would send it now."""
        if not digest:
            return False
        if ours is None:
            return digest in self.equivalent(kind, aid)
        if ours[2] == digest:
            return True
        sent, swapped = self.sent(kind, ours[0])
        return bool(swapped) and self.digest(kind, sent) == digest


def unchanged_here(link, was, digest):
    """Whether the workspace's asset of content `digest` is as it was when the link tied it to the user's revision
    `was` (asset_transfers.tied): the digest tied, or the workspace's own the link kept beside it (an offer that sent
    its references as the user's)."""
    if was is None or not digest:
        return False
    return digest in (was.get('digest'), ((link or {}).get('workspace') or {}).get('digest'))


__all__ = ['KEYS', 'Translation', 'references', 'unchanged_here']
