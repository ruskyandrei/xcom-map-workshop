"""Requests to an editor server on this computer: a workspace's own test server, or, for the few commands that take
--editor, the editor the user keeps open (the agent map making plan, sections 5.1 and 5.5).

    client = EditorClient('http://127.0.0.1:8791')
    doc = client.get('/projects/<id>/project.json')
    client.put('/projects/<id>/project.json', {'expectedRevision': doc['revision'], 'document': changed})

Only a loopback address is asked, and a redirect is never followed: an answer that sends the request elsewhere is an
error. A refusal is an `EditorError` with the server's status and its own words; a server that does not answer is an
`EditorError` with status 0, which is no answer about what it holds (a project that could not be read is not a
project that is absent).
"""
import hashlib
import http.client
import json
from pathlib import Path
import time
import urllib.error
import urllib.request
from urllib.parse import quote, urlencode, urlsplit

MAIN = 'http://127.0.0.1:8768'      # the editor the user keeps open (AGENTS.md: one main server, on this port)
TEST_PORTS = range(8790, 8800)      # a workspace's own server takes one of these
LOOPBACK = ('127.0.0.1', 'localhost')


class EditorError(Exception):
    """The server refused (`status` its HTTP status, `body` its JSON answer or text) or did not answer (status 0)."""

    def __init__(self, status, message, body=None, method=None, path=None):
        super().__init__(message)
        self.status, self.message, self.body, self.method, self.path = status, message, body, method, path

    @property
    def conflict(self):
        return self.status == 409

    @property
    def missing(self):
        return self.status == 404

    @property
    def unanswered(self):
        return self.status == 0


class _NoRedirect(urllib.request.HTTPRedirectHandler):
    def redirect_request(self, req, fp, code, msg, headers, newurl):
        return None


def check_loopback(url):
    """The address as given, when it is plain HTTP to this computer with a port; ValueError otherwise."""
    parts = urlsplit(url)
    if parts.scheme != 'http' or parts.hostname not in LOOPBACK or not parts.port or parts.path not in ('', '/'):
        raise ValueError('%r is not an editor on this computer (http://127.0.0.1:<port>)' % (url,))
    return 'http://127.0.0.1:%d' % parts.port


class EditorClient:
    def __init__(self, base, timeout=60, opener=None):
        self.base = check_loopback(base)
        self.port = urlsplit(self.base).port
        self.timeout = timeout
        # (no proxy: a loopback request never leaves this computer; a test passes an opener of its own)
        self.opener = opener or urllib.request.build_opener(urllib.request.ProxyHandler({}), _NoRedirect)

    # ---- one request ----------------------------------------------------------------------------------------------
    def request(self, method, path, body=None, raw=None, kind='application/json', timeout=None, query=None):
        """The answer's bytes and content type. `body` is sent as JSON, `raw` as bytes of `kind`."""
        if not path.startswith('/'):
            raise ValueError('a path starts with /: %r' % (path,))
        url = self.base + path + ('?' + urlencode(query) if query else '')
        data = raw if raw is not None else None if body is None else json.dumps(body).encode('utf-8')
        req = urllib.request.Request(url, method=method, data=data, headers={'Content-Type': kind} if data is not None else {})
        try:
            with self.opener.open(req, timeout=timeout or self.timeout) as answer:
                return answer.read(), answer.headers.get('Content-Type', '')
        except urllib.error.HTTPError as error:
            raise self._refusal(error, method, path)
        except (urllib.error.URLError, OSError, TimeoutError) as error:
            raise self._unanswered(error, method, path)

    def _refusal(self, error, method, path):
        """The EditorError of an HTTP error answer: a redirect said as one (never followed), else the server's status and
        its own words."""
        text = error.read().decode('utf-8', errors='replace')
        try: parsed = json.loads(text)
        except ValueError: parsed = None
        if 300 <= error.code < 400:
            return EditorError(error.code, 'the editor at %s sent the request elsewhere (%s): not followed'
                               % (self.base, error.headers.get('Location')), parsed or text, method, path)
        message = parsed.get('error') if isinstance(parsed, dict) and isinstance(parsed.get('error'), str) else text[:400]
        return EditorError(error.code, message or 'HTTP %d' % error.code, parsed if parsed is not None else text, method, path)

    def _unanswered(self, error, method, path):
        return EditorError(0, 'no answer from the editor at %s (%s)' % (self.base, getattr(error, 'reason', error)), None, method, path)

    def download(self, path, target, digest, query=None, timeout=None, chunk=1 << 20):
        """GET `path` into the new file `target` as it comes, hashed on the way (a large file is never held whole): its
        SHA-256, which must be `digest`. Other bytes are a ValueError; a refusal, or no whole answer, an EditorError as
        for `request`; a file that can't be written here an OSError. Whatever stops it, the file is taken away again."""
        if not path.startswith('/'):
            raise ValueError('a path starts with /: %r' % (path,))
        url = self.base + path + ('?' + urlencode(query) if query else '')
        digester = hashlib.sha256()
        out = open(target, 'xb')            # (never a file that is there: that one is not this download's to take away)
        try:
            with out:
                try:
                    answer = self.opener.open(urllib.request.Request(url, method='GET'), timeout=timeout or self.timeout)
                except urllib.error.HTTPError as error:
                    raise self._refusal(error, 'GET', path)
                except (urllib.error.URLError, OSError, TimeoutError) as error:
                    raise self._unanswered(error, 'GET', path)
                with answer:
                    while True:
                        try: block = answer.read(chunk)
                        except (OSError, TimeoutError, http.client.HTTPException) as error:
                            raise self._unanswered(error, 'GET', path)
                        if not block: break
                        digester.update(block)
                        out.write(block)
            if digester.hexdigest() != digest:
                raise ValueError('the editor at %s sent other bytes for %s (%s) than the ones asked for (%s)'
                                 % (self.base, path, digester.hexdigest()[:12], digest[:12]))
        except BaseException:
            Path(target).unlink(missing_ok=True)
            raise
        return digest

    def json(self, method, path, body=None, **more):
        payload, _ = self.request(method, path, body, **more)
        try:
            return json.loads(payload)
        except ValueError:
            raise EditorError(0, 'the editor at %s answered %s %s with something that is not JSON' % (self.base, method, path),
                              payload[:200], method, path)

    def get(self, path, **more): return self.json('GET', path, **more)
    def put(self, path, body, **more): return self.json('PUT', path, body, **more)
    def post(self, path, body=None, **more): return self.json('POST', path, {} if body is None else body, **more)
    def delete(self, path, **more): return self.json('DELETE', path, **more)

    def bytes(self, path, **more):
        return self.request('GET', path, **more)[0]

    def put_bytes(self, path, data, kind='image/png', require=None, **more):
        """A raw upload; `require`: what must hold as the server keeps it (a conditional write, `save_project`)."""
        if require is not None:
            more['query'] = dict(more.get('query') or {}, require=json.dumps(require, sort_keys=True))
        return self.json('PUT', path, raw=data, kind=kind, **more)

    # ---- what the commands ask often ------------------------------------------------------------------------------
    def identity(self):
        """What says which editor this is: its name and version, its settings file, its game and its projects folder,
        and the conditions its writes check ({name, version, settingsFile, game, projects, conditions})."""
        setup = self.get('/setup.json', query={'checks': 0})
        projects = self.get('/projects.json')
        return dict(name=setup.get('name'), version=setup.get('version'), settingsFile=setup.get('settingsFile'),
                    game=(setup.get('game') or {}).get('folder'), gameKind=(setup.get('game') or {}).get('kind'),
                    projects=projects.get('folder'), conditions=projects.get('conditions') or [])

    def project(self, project_id):
        return self.get('/projects/%s/project.json' % quote(project_id, safe=''))

    def project_or_none(self, project_id):
        """The saved project, or None when the server says there is none of that id (any other failure is raised: a
        server that did not answer says nothing about absence)."""
        try:
            return self.project(project_id)
        except EditorError as error:
            if error.missing: return None
            raise

    def save_project(self, project_id, document, expected, require=None):
        """A save on revision `expected`. `require` ({revision, picture, drafts}): what else the server must find as it
        writes, checked in its store's lock and said back as `required` (a server whose project list names no
        `conditions` would not check it: ask `identity` first)."""
        body = {'expectedRevision': expected, 'document': document}
        if require is not None: body['require'] = require
        return self.put('/projects/%s/project.json' % quote(project_id, safe=''), body)

    def follow(self, path, done, timeout, every=1.0, progress=None, clock=time.monotonic, sleep=time.sleep):
        """GET `path` until `done(answer)` gives something true, which is returned with the last answer; a
        TimeoutError naming the last answer after `timeout` seconds. Waits are always bounded."""
        end = clock() + timeout
        last = None
        while True:
            last = self.get(path)
            result = done(last)
            if result: return result, last
            if progress: progress(last)
            if clock() >= end:
                raise TimeoutError('%s did not finish in %d seconds (last: %s)' % (path, timeout, json.dumps(last)[:300]))
            sleep(every)
