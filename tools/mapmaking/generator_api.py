"""The generator's interface as the code has it: what `ctx`, `ctx.doc`, `ctx.sources` and a prefab of the generator's
own offer, each method with its signature and its docstring, read from the code itself (inspect), so no agent has to
probe it.

    mapmaker api                      every method and field, one line each: its signature and its first sentence
    mapmaker api paste at_tile        the methods whose name holds a word, each with its whole docstring
    mapmaker api d.piece sources      a word with a dot is an owner and a name; an owner's name alone gives all of it

OWNERS is the one listing: the skill's code samples are held to the same names (tests/test_skill_texts.py), so a
sample can ask only for what this command shows.
"""
import inspect

from command_results import Result

# Each owner of the interface: how a generator reaches it, the words that name it, and what it is. `hidden`: public
# methods that are the tools' own (the runner's, the measure's), not a generator's.
OWNERS = (
    dict(owner='ctx', shown='ctx', words=('ctx',), what='the generator\'s context (map_generator.Context): def generate(ctx)',
         module='map_generator', cls='Context', hidden=()),
    dict(owner='ctx.doc', shown='d', words=('d', 'doc', 'ctx.doc'), what='the project, starting from its saved base '
         '(map_doc.Doc): d = ctx.doc', module='map_doc', cls='Doc', hidden=('document',)),
    dict(owner='ctx.sources', shown='ctx.sources', words=('sources', 'ctx.sources'), what='pieces and looks by name, '
         'resolved and measured (piece_sources.Sources)', module='piece_sources', cls='Sources',
         hidden=('save', 'measure', 'lighter')),
    dict(owner='p', shown='p', words=('p',), what='a prefab of the generator\'s own (prefab_doc.Prefab): p = '
         'ctx.prefab(name, tiles)', module='prefab_doc', cls='Prefab', hidden=('document',)),
)

SCENE = {
    'objects': 'actor, actorClass, component, mesh, materials, location, rotation, scale, hidden, floors. Use ctx.scene.mesh(obj) for the name.',
    'meshes': 'Lookup by the object mesh key. Each mesh record has a name.',
    'effects': 'actor, component, kind, system, template, location, rotation, scale, startsOn, parameters, attachedTo.',
    'lights': 'actor, component, kind, role, location, rotation, direction, color, brightness, enabled, castShadows, channels.',
    'spawns': 'actor, kind, location, rotation, listed, values, links, box, landing.',
    'buildings': 'id, actor, name, isUfo, van, floors. Floors contain boxes, members and volumes.',
    'tileGrid': 'origin, dimensions, size, tiles (the game grid corner when available). World coordinates use game units. '
                'Tile indices start at zero. Use d.landing_location for centred landing zones.',
    'streams': 'Level names to records. Check kind, missionObjects, objects and waveSets where present.',
    'donors': 'Mission kind to donor record with stream, missionObjects, waveSets and landings.',
}


# ctx's own values (set by Context.__init__), with what each is
FIELDS = (
    ('doc', 'the project as a document (map_doc.Doc), starting from its saved base'),
    ('sources', 'the map\'s pieces and looks by name (piece_sources.Sources)'),
    ('scene', 'the base map\'s export (game_scene.Scene): .objs, .by, .by_mesh, .origin, .dimensions, .tile(), .box(). See mapmaker api scene for record fields'),
    ('seed', 'the run\'s seed (mapmaker generate <key> --seed <n>)'),
    ('rng', 'random.Random(seed): the only randomness a generator may use, so a run repeats'),
    ('out', 'this run\'s folder (pathlib.Path), for files of the generator\'s own'),
    ('key', 'the map\'s key (its folder under maps/)'),
    ('name', 'the project\'s name'),
    ('assets', 'the workspace\'s models (model_assets.Assets: .ids(), .model(id) its record and facts), which d.model and p.model place, '
               'and its saved looks (.look(id)), which d.wall and p.wall give a wall'),
)


def owner_class(entry):
    import importlib
    return getattr(importlib.import_module(entry['module']), entry['cls'])


def first_sentence(text):
    """A docstring's first sentence, its lines joined: up to the first full stop outside brackets that ends a word
    followed by a space or the end."""
    text = ' '.join((text or '').split())
    depth = 0
    for k, c in enumerate(text):
        if c in '([{':
            depth += 1
        elif c in ')]}':
            depth = max(0, depth - 1)
        elif c == '.' and depth == 0 and (k + 1 == len(text) or text[k + 1] == ' '):
            return text[:k + 1]
    return text


def signature(function):
    """A method's parameters as written, without `self`: '(source, x, y, z=0, ...)'."""
    sig = inspect.signature(function)
    params = list(sig.parameters.values())
    if params and params[0].name == 'self':
        params = params[1:]
    return str(sig.replace(parameters=params))


def listing():
    """Every method and field of the interface, in the owners' order and each owner's by name: [dict(owner, name,
    kind ('method' or 'field'), signature, doc, summary)]."""
    out = []
    for entry in OWNERS:
        cls = owner_class(entry)
        if entry['owner'] == 'ctx':
            for name, what in FIELDS:
                out.append(dict(owner='ctx', name=name, kind='field', signature='', doc=what, summary=what))
        for name, function in sorted(inspect.getmembers(cls, inspect.isfunction)):
            if name.startswith('_') or name in entry['hidden']:
                continue
            doc = inspect.getdoc(function) or ''
            out.append(dict(owner=entry['owner'], name=name, kind='method', signature=signature(function), doc=doc,
                            summary=first_sentence(doc)))
    return out


def names(owner):
    """The names (methods and fields) the listing gives an owner ('ctx', 'ctx.doc', 'ctx.sources', 'p')."""
    return {row['name'] for row in listing() if row['owner'] == owner}


def sample_owners():
    """{a name a code sample reaches the interface by: the owner's listing name}: d and ctx.doc, p, ctx, ctx.sources."""
    out = {}
    for entry in OWNERS:
        for word in entry['words'] + (entry['owner'],):
            if word not in ('doc', 'sources'):          # (words that name an owner on the command line, no variable)
                out[word] = entry['owner']
    return out


def owner_of_word(word):
    """The owner a word names (ctx, d, doc, ctx.doc, sources, ctx.sources, p), or None."""
    return next((e['owner'] for e in OWNERS if word.lower() in {w.lower() for w in e['words'] + (e['owner'],)}), None)


def wanted(row, words):
    """Whether a row of the listing answers one of `words`: a word that names an owner (ctx, d, sources, p) takes all
    of that owner; owner.name takes that owner's names holding `name`; any other word takes every name holding it,
    in any case."""
    for word in (w.lower() for w in words):
        owner = owner_of_word(word)
        if owner is not None:
            if owner == row['owner']:
                return True
            continue
        head, dot, tail = word.rpartition('.')
        if dot and owner_of_word(head):
            if owner_of_word(head) == row['owner'] and tail in row['name'].lower():
                return True
        elif word in row['name'].lower():
            return True
    return False


def shown_name(row):
    """A row's name as the skill writes it: d.piece, ctx.paste, ctx.sources.name, p.copy."""
    return '%s.%s' % (next(e['shown'] for e in OWNERS if e['owner'] == row['owner']), row['name'])


def run_api(args):
    rows = listing()
    result = Result('api', ' '.join(args.words) or None)
    if args.words and args.words[0].lower() in ('scene', 'ctx.scene', 'ctx.scene.s'):
        names = [w.casefold() for w in args.words[1:]]
        fields = {k: v for k, v in SCENE.items() if not names or any(w in (k + ' ' + v).casefold() for w in names)}
        result.data.update(methods=[r for r in rows if r['owner'] == 'ctx' and r['name'] == 'scene'], records=fields)
        result.summary = 'Common export fields vary by map and actor. Check optional keys with .get().\n' + '\n'.join(
            "ctx.scene.s[%r]  %s" % (k, v) for k, v in fields.items())
        if not fields:
            result.next = 'mapmaker api scene'
        return result
    if args.words:
        rows = [r for r in rows if wanted(r, args.words)]
    result.data['methods'] = rows
    if not rows:
        result.summary = 'No method or field of the generator\'s interface answers %s. Its names: %s.' % (
            ' '.join(args.words), ', '.join(shown_name(r) for r in listing()))
        result.next = 'mapmaker api (every one, a line each)'
        return result
    lines = []
    if args.words:
        for r in rows:
            lines.append('%s%s' % (shown_name(r), r['signature']) if r['kind'] == 'method' else '%s  (a value of ctx)' % shown_name(r))
            lines += ['    ' + line for line in (r['doc'] or '(no docstring)').splitlines()]
            lines.append('')
    else:
        for entry in OWNERS:
            lines.append('%s: %s' % (entry['shown'], entry['what']))
            for r in (r for r in rows if r['owner'] == entry['owner']):
                lines.append('  %s%s  %s' % (shown_name(r), r['signature'], r['summary']))
            lines.append('')
        lines.append('mapmaker api <word> ... gives each method whose name holds a word with its whole docstring.')
    result.summary = '\n'.join(lines).rstrip()
    return result


def add_commands(commands):
    p = commands.leaf('api', run_api, 'The generator\'s interface: ctx, ctx.doc, ctx.sources and a prefab\'s methods, '
                      'from the code', description=(
                          'What a generator can call, read from the code itself: the methods of ctx (map_generator.Context) '
                          'and its values, of ctx.doc (map_doc.Doc, d in the skill), of ctx.sources (piece_sources.Sources) '
                          'and of a prefab of the generator\'s own (prefab_doc.Prefab, p = ctx.prefab(name, tiles)), each '
                          'with its signature and docstring.\n'
                          '  mapmaker api                  every one, a line each: its signature and first sentence\n'
                          '  mapmaker api scene lights    common scene records and optional fields\n'
                          '  mapmaker api paste at_tile    those whose name holds a word, each with its whole docstring\n'
                          '  mapmaker api d.piece p        owner.name for one owner\'s; an owner alone for all of it\n'
                          '--json gives them as data (owner, name, kind, signature, doc, summary).'))
    p.add_argument('words', nargs='*', help='only the methods whose name holds a word (any case), each in full; an owner '
                   '(ctx, d, sources, p) for all of it, or owner.name')
