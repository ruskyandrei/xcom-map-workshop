"""A model that breaks, set up in the editor (browser_smoke.py --only breaking; the asset library plan, 32.1; mock design
7A; stage B2). On the Bar, three models are made from the run's fixture model (browser_models.FIXTURE) through the
page's own routes: the model under test, a model to be its wreck and one that breaks itself. In the asset view's
Breaking section: the pop-over of models, its refusals said and not picked (this model, one that breaks itself), the
wreck picked from it, its cards the library's models only (never a material); hit points typed (a wrong number
refused, the old one kept); the effect and blast lists holding only the presets the server offers, no other named, no
row at all for a kind none of whose presets is offered; a record naming a preset this editor does not offer, that name
in its own row alone with what the Build does with it, changed to None there; a blast's ring on the stage and its warning, burns first
ticked off and on; the baked shadow set to None and back; Play; the Wreck view (Shift+K): the wreck drawn, the whole
model as an outline or faint, the tiles and cover of the wreck and of the whole model, the wreck moved by the view's
gizmo with Snap off (nothing rounded) and Snap on (its steps), undone, sized by its handle; saved and opened again; the
model that is now a wreck told it can't break. In the map: the model placed from the Models tab, its Model section
naming its presets, its Durability row (Default with the asset's hit points), its ring while picked, Show the wreck and
back; a model that stays whole saying so and opening its asset. In the prefab builder: placed, Show the wreck. Where a
game install is set: the project saved and built quick, and the built map read back (the actor's class, its toughness,
the wreck's mesh and offset, the blast's actions, its baked shadow).

The small blast's true reach (stage B3, check_small): a model one tile across and one three tiles across, each set to
the small blast; its ring and tiles in the asset view, and round a placement of each at scale 1 and 2 in the map, held
to the Build's request (the project saved and compiled by the compiler itself over the run's scratch library and cache:
its footprint, the blast's place and radius break_presets.placed_blasts gives).

A placement built broken (stage B3, check_built_broken): the placed model picked and Break (B) pressed, its record
starting destroyed, drawn as its wreck at the asset's offset with no ring, the Damage section saying it; undone, and
Repair; a model that stays whole told why it can't start broken, nothing changed; and in the prefab builder the same.

A wreck in the same file (stage B3, check_pair): a .glb holding a crate and a top-level Crate_wreck chosen through the
Assets side's Import: the window's Wreck row offers A model and its wreck (the rows above it the whole half's) or One
model (the whole file's), and Import as the pair makes both, the whole one leaving the other; its Reimport from a new
pair file offers This model and its wreck, and saves both, the model pointing at its wreck's new revision.

The run's server holds the fixture model in its scratch assets folder (browser_smoke.py ALL_RUNS: assets=True); a
server without it skips the check. Every model it makes is named after the run, so it runs again on the same server."""
import json
import math
import sys
import time
from pathlib import Path

from browser_common import open_damage, open_viewer, set_snap, skip, type_project_name
from browser_walls import key

HERE = Path(__file__).resolve().parent
MODELS = """() => [...viewer.roots.values()].filter(r => !r.userData.deleted && r.userData.source.added?.generated?.kind === 'model')
  .map(r => [r.userData.source.id, r.userData.source.added.generated.model.asset])"""


def info(page):
    return page.evaluate('() => viewer.assetView.info()')


def breaking(page):
    return page.evaluate('() => viewer.assetView.info().breaking')


def make_models(page, fixture, stamp):
    """The model under test, its wreck to be and a model that breaks itself, each a copy of the fixture made through the
    page's routes: {subject, wreck, breaker} ids, and their names."""
    made = {}
    for role, name in (('subject', f'Breaking crate {stamp}'), ('wreck', f'Crate wreck {stamp}'), ('breaker', f'Fuel drum {stamp}')):
        made[role] = page.evaluate("""([fixture, name]) => fetch(`/assets/models/${fixture}/duplicate`, { method: 'POST',
            headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) }).then(r => r.json()).then(j => j.id)""", [fixture, name])
        made[role + 'Name'] = name
        # (a copy of a fixture another run set to break starts whole: its break taken away through the same route)
        record = page.evaluate("id => fetch(`/assets/models/${id}.json`, { cache: 'no-store' }).then(r => r.json())", made[role])
        if record.get('breaks'):
            page.evaluate("""([id, revision]) => fetch(`/assets/models/${id}.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
                body: JSON.stringify({ expectedRevision: revision, changes: { breaks: null } }) })""", [made[role], record['revision']])
    saved = page.evaluate("""async id => { const r = await (await fetch(`/assets/models/${id}.json`, { cache: 'no-store' })).json();
        return (await fetch(`/assets/models/${id}.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ expectedRevision: r.revision, changes: { breaks: { hitPoints: 30 } } }) })).status; }""", made['breaker'])
    # (the revisions now: the wreck's, which the pop-over names)
    made['wreckRevision'] = page.evaluate("id => fetch(`/assets/models/${id}.json`, { cache: 'no-store' }).then(r => r.json()).then(r => r.revision)", made['wreck'])
    assert saved == 200, saved
    return made


def open_model(page, aid):
    page.evaluate(f"() => viewer.assetView.open({aid!r})")
    page.wait_for_function(f"() => viewer.assetView.info()?.id === {aid!r}", timeout=60000)


def open_fold(page):
    if not breaking(page)['open']:
        page.locator('#assetPanel .breakfold summary').click()
    page.wait_for_function("() => { const b = viewer.assetView.info().breaking; return b.open && b.choices; }", timeout=30000)


def fold_value(page):
    return page.locator('#assetPanel .breakfold summary .foldval').inner_text()


def not_named(page, rows):
    """Nothing in the Breaking section names a preset this editor does not offer, or says one waits on anything."""
    text = page.locator('#assetPanel .breakfold').inner_text()
    for r in rows:
        label = r.get('label') or r['name'].capitalize()
        assert label not in text, (label, text)
    for words in ('untried', 'not available', 'game run', 'yet'):
        assert words not in text.lower(), (words, text)


def check_left_out(page, m):
    """A record naming a preset this editor does not offer (a newer editor's, a trial's): that name in its row alone,
    with what the Build does with it, changed to None from there."""
    choices = page.evaluate(f"() => fetch('/assets/models/{m['breaker']}/breaks.json', {{ cache: 'no-store' }}).then(r => r.json())")
    left = next((('effect', r) for r in choices['effects'] if not r['offered']), None) or next((('blast', r) for r in choices['blasts'] if not r['offered']), None)
    # (every preset is offered since stage B3: a name of a newer editor's, which this one does not know, stands for it)
    kind, row = left or ('effect', dict(name='lightning', label='Lightning'))
    status = page.evaluate("""async ([id, kind, name]) => { const r = await (await fetch(`/assets/models/${id}.json`, { cache: 'no-store' })).json();
        return (await fetch(`/assets/models/${id}.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ expectedRevision: r.revision, changes: { breaks: { ...r.breaks, [kind]: name } } }) })).status; }""", [m['breaker'], kind, row['name']])
    assert status == 200, status
    open_model(page, m['breaker'])
    open_fold(page)
    text = page.locator('#assetPanel .breakfold').inner_text()
    assert f"{row['label']} is not {'a blast' if kind == 'blast' else 'an effect'} this editor offers: the Build leaves it out" in text, text
    assert row['name'] not in fold_value(page), fold_value(page)          # (named in its row alone)
    if kind == 'effect':
        assert page.locator('#assetPanel select.breakeffect').input_value() == row['name']
        page.locator('#assetPanel select.breakeffect').select_option('')
    else:
        assert page.locator(f'#assetPanel .blastseg button[data-blast="{row["name"]}"]').is_disabled()
        page.locator('#assetPanel .blastseg button[data-blast=""]').click()
    page.wait_for_function(f"() => !({kind!r} in viewer.assetView.info().breaking.breaks)", timeout=10000)
    assert row['label'] not in page.locator('#assetPanel .breakfold').inner_text()
    key(page, 'Control+z')
    page.wait_for_function("() => !viewer.assetView.info().dirty", timeout=10000)
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)


def check_fold(page, m):
    """The Breaking section of the model under test: its wreck picked, its hit points, effect, blast and baked shadow."""
    open_model(page, m['subject'])
    open_fold(page)
    assert fold_value(page) == 'stays whole', fold_value(page)
    # the pop-over: this model and one that breaks itself dimmed with the store's reason, not picked
    page.locator('#assetPanel select.breakleft').select_option('wreck')
    page.wait_for_function(f"() => document.querySelectorAll('.wreckpop .minicard').length >= 3", timeout=30000)
    cards = {c['id']: c for c in breaking(page)['popover']['cards']}
    # (models only: the cards are the library's models, and a material made from pictures is never one of them)
    listed = page.evaluate("() => Promise.all([fetch('/assets/models.json', { cache: 'no-store' }).then(r => r.json()), "
                           "fetch('/assets/materials.json', { cache: 'no-store' }).then(r => r.ok ? r.json() : { materials: [] })])")
    assert set(cards) == {r['id'] for r in listed[0]['models']}, (sorted(cards), sorted(r['id'] for r in listed[0]['models']))
    assert not {r['id'] for r in listed[1].get('materials', [])} - {r['id'] for r in listed[0]['models']} & set(cards)
    assert cards[m['subject']]['off'] and cards[m['subject']]['small'] == 'this model', cards
    assert cards[m['breaker']]['off'] and cards[m['breaker']]['small'] == 'breaks itself', cards
    assert not cards[m['wreck']]['off'], cards
    assert 'set ' in page.locator(f'.wreckpop .minicard[data-id="{m["breaker"]}"]').get_attribute('title')        # (the remedy)
    assert page.locator(f'.wreckpop .minicard[data-id="{m["breaker"]}"]').is_disabled()
    assert page.locator(f'.wreckpop .minicard[data-id="{m["subject"]}"]').is_disabled()
    page.locator('.wreckpop .wrecksearch').fill(m['wreckName'].lower())
    page.wait_for_function("() => document.querySelectorAll('.wreckpop .minicard').length === 1", timeout=10000)
    page.locator(f'.wreckpop .minicard[data-id="{m["wreck"]}"]').click()
    page.wait_for_function("() => !viewer.assetView.info().breaking.popover", timeout=10000)
    assert page.locator('#assetPanel select.breakleft').input_value() == 'wreck'
    b = breaking(page)['breaks']
    assert b == dict(hitPoints=90, wreck=dict(asset=m['wreck'], revision=m['wreckRevision'])), b
    page.wait_for_function("() => viewer.assetView.info().breaking.check?.ok", timeout=30000)
    assert fold_value(page).startswith('a wreck · 90 HP'), fold_value(page)
    assert info(page)['dirty']
    # hit points: a wrong number refused, the old one kept
    hp = page.locator('#assetPanel .hpinput')
    hp.fill('40'); hp.press('Enter')
    page.wait_for_function("() => viewer.assetView.info().breaking.breaks.hitPoints === 40", timeout=10000)
    page.locator('#assetPanel .hpinput').fill('0'); page.locator('#assetPanel .hpinput').press('Enter')
    page.wait_for_timeout(200)
    assert breaking(page)['breaks']['hitPoints'] == 40
    assert 'whole number' in page.locator('#dragHint').inner_text()
    # the effect: only the presets offered listed (no row at all while none is), none other named anywhere
    effects = breaking(page)['choices']['effects']
    offered = [r['name'] for r in effects if r['offered']]
    options = page.evaluate("() => [...document.querySelectorAll('#assetPanel select.breakeffect option')].map(o => [o.value, o.disabled])")
    assert [v for v, _ in options] == ([''] + offered if offered else []), (options, offered)
    not_named(page, [r for r in effects if not r['offered']])
    if offered:
        page.locator('#assetPanel select.breakeffect').select_option(offered[0])
        page.wait_for_function(f"() => viewer.assetView.info().breaking.breaks.effect === {offered[0]!r}", timeout=10000)
    # the blast: only the offered presets as buttons; its ring and its warning; burns first
    blasts = breaking(page)['choices']['blasts']
    shown = page.evaluate("() => [...document.querySelectorAll('#assetPanel .blastseg button')].map(b => b.dataset.blast)")
    offered_blasts = [r['name'] for r in blasts if r['offered']]
    assert shown == ([''] + offered_blasts if offered_blasts else []), shown
    not_named(page, [r for r in blasts if not r['offered']])
    # (the car's, two rings, where it is offered: the small one is check_small's)
    blast = 'car' if 'car' in offered_blasts else next(iter(offered_blasts), None)
    if blast is None:
        return skip('breaking', 'no blast preset is offered: its ring and warning')
    page.locator(f'#assetPanel .blastseg button[data-blast="{blast}"]').click()
    page.wait_for_function(f"() => viewer.assetView.info().breaking.ring && viewer.assetView.info().breaking.breaks.blast === {blast!r}", timeout=10000)
    ring = breaking(page)['ring']
    assert len(ring['rings']) >= 1 and ring['tiles'] > 0, ring
    assert page.locator('#assetPanel .flagsask.blast').inner_text().startswith('It blasts when it breaks'), page.locator('#assetPanel .flagsask.blast').inner_text()
    # (the resting line, once the choice's notice has gone)
    page.wait_for_function("() => document.querySelector('#dragHint').textContent.includes('ring on the tiles')", timeout=15000)
    tick = page.locator('#assetPanel .breakfold label.check', has_text='Burns first').locator('input')
    first = tick.is_checked()
    tick.click()
    page.wait_for_function(f"() => viewer.assetView.info().breaking.breaks.burnsFirst === {str(not first).lower()}", timeout=10000)
    page.locator('#assetPanel .breakfold label.check', has_text='Burns first').locator('input').click()
    page.wait_for_function("() => !('burnsFirst' in viewer.assetView.info().breaking.breaks)", timeout=10000)
    # the baked shadow: None, said in a line, then Kept, then None to keep
    page.locator('#assetPanel .breakfold .seg button', has_text='None').last.click()
    page.wait_for_function("() => viewer.assetView.info().breaking.breaks.bakedShadow === 'none'", timeout=10000)
    assert 'No baked shadow before or after breaking.' in page.locator('#assetPanel .breakfold').inner_text()
    page.locator('#assetPanel .breakfold .seg button', has_text='Kept').click()
    page.wait_for_function("() => !('bakedShadow' in viewer.assetView.info().breaking.breaks)", timeout=10000)
    page.locator('#assetPanel .breakfold .seg button', has_text='None').last.click()
    page.wait_for_function("() => viewer.assetView.info().breaking.breaks.bakedShadow === 'none'", timeout=10000)
    # Play: the model gone and its wreck in its place while it plays, then back
    key(page, 'Space')
    page.wait_for_function("() => viewer.assetView.info().breaking.play?.broke", timeout=10000)
    assert breaking(page)['wreckView']['shown']
    page.wait_for_function("() => !viewer.assetView.info().breaking.play", timeout=15000)
    assert not breaking(page)['wreckView']['shown']
    return blast


def drag(page, at, dx, dy):
    x, y = at
    page.mouse.move(x, y); page.wait_for_timeout(150)
    page.mouse.down(); page.mouse.move(x + dx, y + dy, steps=8); page.mouse.up()
    page.wait_for_timeout(200)


def check_wreck_view(page):
    """The Wreck view: the wreck drawn, the outline, both tiles; the offset moved Snap off and on, undone, sized."""
    key(page, 'Shift+K')
    page.wait_for_function("() => viewer.assetView.info().breaking.wreckView.on && viewer.assetView.info().breaking.wreckView.drawn", timeout=30000)
    assert page.evaluate("() => !document.querySelector('#editWreck').hidden && document.querySelector('#editWreck').classList.contains('on')")
    page.wait_for_function("() => document.querySelector('#dragHint').textContent.includes('Wreck view')", timeout=15000)
    wv = breaking(page)['wreckView']
    assert wv['outline'] and wv['shown'] and not breaking(page)['ring'], wv
    page.wait_for_function("() => viewer.assetView.info().breaking.wreckView.tilesDrawn === 'wreck'", timeout=60000)
    assert 'Wreck' in page.locator('#assetPanel .wreckcounts').inner_text()
    assert page.locator('#assetPanel .playbreak').is_disabled()
    # the Views list's switches: the whole model's tiles, then the wreck's; the whole model faint, then an outline
    page.locator('#viewsButton').click()
    page.locator('#wreckTilesOf button[data-of="whole"]').click()
    page.wait_for_function("() => viewer.assetView.info().breaking.wreckView.tilesDrawn === 'whole'", timeout=60000)
    page.locator('#wreckTilesOf button[data-of="wreck"]').click()
    page.wait_for_function("() => viewer.assetView.info().breaking.wreckView.tilesDrawn === 'wreck'", timeout=60000)
    page.locator('#wreckOutline').uncheck()
    page.wait_for_function("() => !viewer.assetView.info().breaking.wreckView.outline && viewer.assetView.info().faint > 0", timeout=10000)
    page.locator('#wreckOutline').check()
    page.wait_for_function("() => viewer.assetView.info().breaking.wreckView.outline", timeout=10000)
    page.locator('#viewsButton').click()
    # moved by the gizmo with Snap off: as dragged, nothing rounded
    set_snap(page, 'off')
    key(page, 'g')
    drag(page, page.evaluate('() => viewer.assetView.breaking.wreck.gizmoPoint()'), 47, 5)
    moved = breaking(page)['wreckView']['offset']['move']
    assert any(abs(v) > 1 for v in moved), moved
    assert any(abs(v - round(v)) > 1e-6 for v in moved), moved
    assert breaking(page)['breaks']['wreckOffset']['move'] == moved
    # with Snap on: in its steps across and up
    set_snap(page, 'fine')
    drag(page, page.evaluate('() => viewer.assetView.breaking.wreck.gizmoPoint()'), -61, 9)
    stepped = breaking(page)['wreckView']['offset']['move']
    delta = [b - a for a, b in zip(moved, stepped)]
    assert any(abs(d) > 1 for d in delta) and all(abs(d / 24 - round(d / 24)) < 1e-6 for d in delta), delta
    # undone: back to where Snap off left it
    key(page, 'Control+z')
    page.wait_for_function("was => viewer.assetView.info().breaking.wreckView.offset.move.every((v, i) => Math.abs(v - was[i]) < 1e-9)", arg=moved, timeout=10000)
    # sized by its handle (H), one factor, about its pivot (Snap off: as dragged)
    set_snap(page, 'off')
    key(page, 'h')
    page.wait_for_function("() => viewer.assetView.info().breaking.wreckView.sizing", timeout=10000)
    at = page.evaluate('() => viewer.assetView.breaking.wreck.handlePoint()')
    assert at, 'the size handle is in sight'
    # (and drawn, frame after frame: not put aside with the map's things, F-819)
    page.wait_for_timeout(300)
    assert breaking(page)['wreckView']['handleShown'], 'the size handle is drawn'
    drag(page, at, 70, -10)
    size = breaking(page)['wreckView']['offset']['size']
    assert size != 1 and abs(size * 1000 - round(size * 1000)) > 1e-6, size
    assert breaking(page)['breaks']['wreckOffset']['size'] == size
    key(page, 'Shift+N')
    page.wait_for_function("() => !viewer.assetView.info().breaking.wreckView.on", timeout=10000)
    return dict(move=moved, size=size)


def check_saved(page, m, blast, offset):
    """Saved, read back from the library and opened again; the model that is now a wreck told it can't break."""
    key(page, 'Control+s')
    page.wait_for_function("() => !viewer.assetView.info().dirty", timeout=30000)
    record = page.evaluate("id => fetch(`/assets/models/${id}.json`, { cache: 'no-store' }).then(r => r.json())", m['subject'])
    b = record['breaks']
    assert b['hitPoints'] == 40 and b['wreck']['asset'] == m['wreck'] and b['blast'] == blast and b['bakedShadow'] == 'none', b
    assert b['wreckOffset']['move'] == offset['move'] and b['wreckOffset']['size'] == offset['size'], b
    assert 'casts no baked shadow' in ' '.join(record['breaksWords'])
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    open_model(page, m['subject'])
    assert breaking(page)['breaks'] == b
    # the wreck's own asset: it is a wreck now, so it may not break, and the section says so before any save
    open_model(page, m['wreck'])
    open_fold(page)
    assert page.evaluate("() => [...document.querySelectorAll('#assetPanel select.breakleft option')].map(o => o.disabled)") == [False, True, True]
    assert 'It is the wreck of' in page.locator('#assetPanel .breakfold .flagsask').first.inner_text()
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    return b


def place(page, name, at):
    page.evaluate("() => { viewer.showPieces(true); viewer.setLibraryScope('models'); }")
    page.wait_for_function("() => document.querySelectorAll('#modelList .libitem').length > 0", timeout=60000)
    before = len(page.evaluate(MODELS))
    page.locator('#modelList .libitem', has_text=name).click()
    page.wait_for_function("() => viewer.placing()?.fromList", timeout=60000)
    box = page.locator('#viewport > canvas').bounding_box()
    x, y = box['x'] + box['width'] * at[0], box['y'] + box['height'] * at[1]
    page.mouse.move(x, y); page.wait_for_timeout(250); page.mouse.click(x, y)
    page.wait_for_function(f"() => ({MODELS})().length === {before + 1}", timeout=60000)
    key(page, 'Escape')
    page.wait_for_function('() => viewer.modelsReady()', timeout=60000)


def check_placed(page, m, b, blast, builder=False):
    """A placement of the model under test: its words, its Durability row, its ring while picked, Show the wreck."""
    placed = dict((asset, pid) for pid, asset in page.evaluate(MODELS))
    piece = placed[m['subject']]
    page.evaluate('id => viewer.select(id)', piece)
    page.wait_for_function("() => !document.querySelector('#modelBreak').hidden", timeout=20000)
    page.wait_for_function(f"() => document.querySelector('#modelBreak').textContent.includes('Blast: {blast}')", timeout=20000)
    words = page.locator('#modelBreak').inner_text()
    assert 'Breaks at 40 HP' in words and m['wreckName'] in words, words
    if b.get('effect'):
        assert f"Effect: {b['effect']}" in words, words
    open_damage(page)
    assert page.locator('#durabilityMode').is_visible()
    assert page.locator('#durabilityMode option').first.inner_text() == 'Default (40 HP)'
    assert "Default is the asset's hit points" in page.locator('#durabilityNote').inner_text()
    page.wait_for_function(f"id => viewer.modelWreck.info().rings.some(r => r.id === id && r.blast === {blast!r})", arg=piece, timeout=20000)
    page.locator('#modelWreck').click()
    page.wait_for_function("id => viewer.modelWreck.info().shown.some(s => s.id === id)", arg=piece, timeout=30000)
    assert page.evaluate("id => viewer.roots.get(id).userData.parts.every(p => !p.visible)", piece)
    assert page.locator('#modelWreck').inner_text() == 'Hide the wreck'
    shown = next(s for s in page.evaluate('() => viewer.modelWreck.info()')['shown'] if s['id'] == piece)
    # (the asset's offset in the root's frame: its move on the page's x and z, its size the scale)
    mx = shown['matrix']
    assert abs(mx[12] - b['wreckOffset']['move'][0]) < 1e-3 and abs(mx[14] - b['wreckOffset']['move'][1]) < 1e-3, mx
    assert abs(math.hypot(mx[0], mx[1], mx[2]) - b['wreckOffset']['size']) < 1e-3, mx
    page.locator('#modelWreck').click()
    page.wait_for_function("id => !viewer.modelWreck.info().shown.some(s => s.id === id)", arg=piece, timeout=10000)
    assert page.evaluate("id => viewer.roots.get(id).userData.parts.every(p => p.visible)", piece)
    page.evaluate('() => viewer.select(null)')
    page.wait_for_function("() => !viewer.modelWreck.info().rings.length", timeout=10000)
    if builder:
        return piece
    # Models that stay whole keep the source action visible alongside the placement.
    whole = placed[m['wreck']]
    page.evaluate('id => viewer.select(id)', whole)
    page.locator('#modelOpen').wait_for()
    assert 'Stays whole' in page.locator('#modelBreak').inner_text()
    assert 'all placements' in page.locator('#modelSharing').inner_text()
    assert page.locator('#durabilityOpen').is_hidden()
    page.locator('#modelOpen').click()
    page.wait_for_function(f"() => viewer.assetView.info()?.id === {m['wreck']!r}", timeout=60000)
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    return piece


def check_build(page, m, blast, b, stamp):
    """Where a game install is set: the project saved, built quick, and its built map read back."""
    sys.path.insert(0, str(HERE.parent))
    from settings import load_settings
    if not load_settings().get('game'):
        return skip('breaking', 'the quick Build read back: needs a game install in the settings')
    key(page, 'Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Smoke breaking {stamp}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('() => viewer.project()?.revision === 1 && !viewer.project().dirty', timeout=60000)
    pid = page.evaluate('viewer.project().id')
    from browser_models import wait_build
    package = wait_build(page, pid, True, None, timeout=1200)
    report = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", pid)
    path = read_back_path(report)
    if path is None:
        return skip('breaking', f'the quick Build\'s package was not found to read back ({sorted(package)})')
    wreck = page.evaluate("id => fetch(`/assets/models/${id}.json`, { cache: 'no-store' }).then(r => r.json())", m['wreck'])
    read_back(path, m, blast, b, wreck)


def read_back_path(report):
    """The built map's package, as the project's build.json names it (its folder and files: the map's own, not the
    drop-ship intro's), or None."""
    pkg = report.get('package') or {}
    folder = Path(pkg['folder']) if pkg.get('folder') else None
    for name in pkg.get('files') or []:
        if folder and name.lower().endswith('.upk') and not name.startswith('CIN_'):
            found = sorted(folder.rglob(name))
            if found:
                return found[0]
    return None


def read_back(path, m, blast, b, wreck):
    """The built map's breaking model, set up only through the page: an XComDestructibleActor of its own toughness at the
    asset's hit points, its component casting no static shadow (its baked shadow None), its wreck the wreck's mesh made
    at the model's offset (the variant model_breaks names from it: not the wreck's mesh pivot on pivot), and the blast's
    actions (its explosion, its two radial damages, the burning turn)."""
    for folder in (HERE.parents[1] / 'bake', HERE.parents[1], HERE.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import paths  # noqa: F401
    import made_model
    import model_breaks
    import model_wrecks
    from package import Package
    q = Package(str(path))
    stem = made_model.mesh_name(m['subject'], 'x').rsplit('_', 1)[0]
    ours = []
    for i in range(len(q.exports)):
        if q.cls(i + 1) != 'XComDestructibleActor':
            continue
        try:
            d = model_breaks.describe(q, i + 1)
        except Exception:
            continue        # (a game prop this reader does not follow)
        if (d.get('mesh') or '').split('.')[-1].startswith(stem + '_'):
            ours.append(d)
    assert len(ours) == 1, [d.get('mesh') for d in ours]
    d = ours[0]
    assert d['class'] == 'XComDestructibleActor' and d['toughness']['health'] == b['hitPoints'] and not d['toughness']['invincible'], d['toughness']
    assert d['staticShadow'] is False, d['staticShadow']
    offset = model_wrecks.offset_of(b)
    variant = made_model.variant_key(model_wrecks.offset_digest(wreck['digest'], offset), [1.0, 1.0, 1.0],
                                     wreck['collision']['mode'], wreck['light']['density'])
    plain = made_model.variant_key(wreck['digest'], [1.0, 1.0, 1.0], wreck['collision']['mode'], wreck['light']['density'])
    swapped = [n for ev in d['destroyed'] for n in ev.get('meshes') or []]
    assert len(swapped) == 1 and swapped[0].split('.')[-1].startswith(made_model.mesh_name(m['wreck'], variant)), (swapped, offset)
    assert not swapped[0].split('.')[-1].startswith(made_model.mesh_name(m['wreck'], plain))
    kinds = [e['cls'] for e in d['destroyed']]
    damage = [e['properties'] for e in d['destroyed'] if e['cls'] == 'RadialDamage']
    assert 'PlayEffectCue' in kinds and damage and all(x['DamageRadius'] > 0 and x['DamageAmount'] > 0 for x in damage), d['destroyed']
    import break_presets
    if break_presets.burns(blast, b.get('burnsFirst')):
        assert any(e['cls'] == 'DamageOverTime' for e in d['damaged']), d['damaged']
    return d


def scratch_folders(ctx):
    """(the run's scratch assets folder, its cache) as its settings name them (browser_smoke.py --all writes them beside
    the run's picture), or None."""
    folder = Path(ctx.args.screenshot).parent if ctx.args.screenshot else None
    settings = folder / 'settings.json' if folder else None
    if not settings or not settings.is_file():
        return None
    got = json.loads(settings.read_text(encoding='utf-8'))
    return (Path(got['assets']), Path(got['cache'])) if got.get('assets') and got.get('cache') else None


def requests_of(doc, assets, cache):
    """{actor: the Build's request of a breaking placement's first cut (model_breaks.check's)} of the project `doc`, as
    the compiler makes it over the scratch library `assets` and the export of its map in `cache`."""
    for folder in (HERE.parents[1] / 'editor', HERE.parents[1] / 'bake', HERE.parents[1], HERE.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import tempfile
    import asset_pins
    import compiler
    from asset_store import AssetStore
    scene_path, scene = compiler.find_export(cache, doc)
    with tempfile.TemporaryDirectory(prefix='breaking-pins-') as pins_folder:
        pins = asset_pins.capture(AssetStore(assets), doc, Path(pins_folder))
        pins.cache = cache
        spec, report = compiler.compile_project(doc, scene, assets=pins)
    assert spec is not None, report.get('errors')
    out = {}
    for o in spec['objects']:
        if o['type'] != 'copy':
            continue
        for label, gen in zip(o['labels'], o.get('generated') or []):
            if gen and gen.get('kind') == 'model' and gen['build'].get('breaks', {}).get('blast'):
                out[label] = gen['build']['breaks']
    return out


def check_small(ctx, fixture, stamp):
    """The small blast's ring in the asset view and round placements of a model one tile across and one three tiles
    across, at scale 1 and 2, against the Build's request (the module's notes)."""
    errors = []
    page = open_viewer(ctx.browser, ctx.page.url, errors)
    try:
        choices = page.evaluate(f"() => fetch('/assets/models/{fixture}/breaks.json', {{ cache: 'no-store' }}).then(r => r.json())")
        small = next((r for r in choices['blasts'] if r['name'] == 'small'), None)
        if not small or not small['offered']:
            return skip('breaking', 'the small blast\'s ring against the Build: it is not offered')
        made = {}
        for role, factor in (('one', 1), ('three', 3)):
            name = f'Small blast {role} {stamp}'
            aid = page.evaluate("""([fixture, name]) => fetch(`/assets/models/${fixture}/duplicate`, { method: 'POST',
                headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) }).then(r => r.json()).then(j => j.id)""", [fixture, name])
            status = page.evaluate("""async ([id, factor]) => { const r = await (await fetch(`/assets/models/${id}.json`, { cache: 'no-store' })).json();
                return (await fetch(`/assets/models/${id}.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
                  body: JSON.stringify({ expectedRevision: r.revision, changes: { size: (r.size ?? 1) * factor, breaks: { hitPoints: 10, blast: 'small' } } }) })).status; }""", [aid, factor])
            assert status == 200, status
            made[role] = dict(id=aid, name=name)
        # the asset view: its ring from the model's own box, at its own size
        for role, m in made.items():
            open_model(page, m['id'])
            open_fold(page)
            page.wait_for_function("() => viewer.assetView.info().breaking.ring && viewer.assetView.info().breaking.footprint", timeout=30000)
            b = breaking(page)
            box = b['footprint']
            across = max(box[1] - box[0], box[3] - box[2])
            assert abs(across - 96 * (1 if role == 'one' else 3)) < 12, (role, box)
            [ring] = b['ring']['rings']
            assert abs(ring['radius'] - (48 + across / 2)) < 0.11, (ring, box)
            assert abs(ring['at'][0] - (box[0] + box[1]) / 2) < 0.11 and abs(ring['at'][1] - (box[2] + box[3]) / 2) < 0.11, (ring, box)
            assert b['ring']['tiles'] > 0
            # (its warning says the reach as the compile does: radius and how far past the model's sides)
            words = page.locator('#assetPanel .flagsask.blast').inner_text()
            assert f"radius {ring['radius']:g}" in words and 'beyond its sides' in words, words
            m.update(stage=ring, box=box)
            page.locator('#assetButton').click()
            page.locator('#assetClose').click()
            page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
        # the map: each placed twice, the second sized to 2 (Link axes, Snap off: a typed length, nothing rounded)
        set_snap(page, 'off')
        page.evaluate("() => { const t = document.querySelector('#sizeLink'); if (t && !t.checked) t.click(); }")
        spots = dict(one=((0.4, 0.5), (0.48, 0.62)), three=((0.62, 0.45), (0.7, 0.62)))
        for role, m in made.items():
            m['placed'] = []
            for k, at in enumerate(spots[role]):
                before = {pid for pid, _ in page.evaluate(MODELS)}
                place(page, m['name'], at)
                pid = next(pid for pid, asset in page.evaluate(MODELS) if pid not in before)
                if k == 1:
                    page.evaluate('id => viewer.select(id)', pid)
                    # (the drawn box's length along x, which the Size tool sizes: twice it, all three axes linked)
                    drawn = page.evaluate("id => fetch(`/assets/models/${id}.json`, { cache: 'no-store' }).then(r => r.json()).then(r => r.facts.box)", m['id'])
                    assert page.evaluate('v => viewer.typedSize(0, v)', 2 * (drawn[3] - drawn[0]))
                    page.wait_for_function("id => { const s = viewer.modelOf(id).generated.scale; return s && s.every(v => Math.abs(v - 2) < 0.02) && viewer.modelMeshReady(id); }", arg=pid, timeout=60000)
                m['placed'].append(pid)
        rings = {}
        for role, m in made.items():
            for pid in m['placed']:
                page.evaluate('id => viewer.select(id)', pid)
                page.wait_for_function("id => viewer.modelWreck.info().rings.some(r => r.id === id && r.blast === 'small')", arg=pid, timeout=30000)
                got = next(r for r in page.evaluate('() => viewer.modelWreck.info()')['rings'] if r['id'] == pid)
                assert got['tiles'], got
                rings[pid] = got
                page.wait_for_function("() => document.querySelector('#modelBreak').textContent.includes('Blast: small')", timeout=20000)
        page.evaluate('() => viewer.select(null)')
        # (the larger placement reaches more of the map's tiles)
        for m in made.values():
            assert len(rings[m['placed'][1]]['tiles']) > len(rings[m['placed'][0]]['tiles']), [len(rings[p]['tiles']) for p in m['placed']]
        folders = scratch_folders(ctx)
        if folders is None:
            return skip('breaking', 'the small blast\'s ring against the Build\'s request: needs the run\'s scratch library and cache (--all)')
        key(page, 'Control+s')
        page.wait_for_selector('#fileDialog:not([hidden])')
        type_project_name(page, f'Smoke small blast {stamp}')
        page.locator('#fileName').press('Enter')
        page.wait_for_function('() => viewer.project()?.revision === 1 && !viewer.project().dirty', timeout=60000)
        pid_project = page.evaluate('viewer.project().id')
        doc = page.evaluate("id => fetch(`/projects/${encodeURIComponent(id)}/project.json`, { cache: 'no-store' }).then(r => r.json())", pid_project)
        doc = doc.get('doc', doc)
        # (each placement by its model and whether it is the one sized to 2; the Build's request is its actor's, by the
        # actor's short name)
        actors = {(a['generated']['model']['asset'], bool(a['generated'].get('scale'))): a['actor'].split('.')[-1]
                  for a in doc['added'] if a.get('generated', {}).get('kind') == 'model'}
        requests = requests_of(doc, *folders)
        import break_presets
        for role, m in made.items():
            for k, pid in enumerate(m['placed']):
                request = requests[actors[(m['id'], k == 1)]]
                [(radius, _, middle)] = break_presets.placed_blasts('small', request['footprint'])
                ring = rings[pid]['rings'][0]
                assert abs(rings[pid]['radius'] - radius) < 0.05 and abs(ring['radius'] - radius) < 0.05, (role, k, rings[pid], radius)
                assert abs(ring['at'][0] - middle[0]) < 0.05 and abs(ring['at'][1] - middle[1]) < 0.05, (role, k, ring, middle)
                if k == 0:
                    # (the asset view's ring, at the model's own size, is the Build's at scale 1)
                    assert abs(m['stage']['radius'] - radius) < 0.05, (role, m['stage'], radius)
            one, two = (rings[p]['radius'] - 48 for p in m['placed'])
            assert abs(two - 2 * one) < 0.5, (role, one, two)
        assert not errors, errors
    finally:
        page.close()


def check_built_broken(page, m, b, builder=False):
    """A placement of the model under test built broken and whole again; one that stays whole refused (the module's
    notes)."""
    placed = dict((asset, pid) for pid, asset in page.evaluate(MODELS))
    piece = placed[m['subject']]
    # (its record in the document as the page would save it, found by its actor)
    state = ("id => { const s = viewer.roots.get(id).userData.source, actor = s.added?.actor ?? s.actor; "
             "return viewer.editState().added.find(r => r.actor === actor)?.state ?? null; }")
    page.evaluate('id => viewer.select(id)', piece)
    open_damage(page)
    page.wait_for_selector('#pieceBreakBox', timeout=20000)
    assert page.locator('#pieceBreak').is_enabled() and page.locator('#pieceRepair').is_disabled()
    assert 'start the battle broken' in page.locator('#pieceBreak').get_attribute('title')
    key(page, 'b')
    page.wait_for_function("id => viewer.roots.get(id).userData.propState === 'destroyed'", arg=piece, timeout=10000)
    if not builder:
        assert page.evaluate(state, piece) == 'destroyed'
    page.wait_for_function("id => viewer.modelWreck.info().broken.some(e => e.id === id && e.drawn === 'wreck')", arg=piece, timeout=30000)
    got = next(e for e in page.evaluate('() => viewer.modelWreck.info()')['broken'] if e['id'] == piece)
    mx = got['matrix']
    assert abs(mx[12] - b['wreckOffset']['move'][0]) < 1e-3 and abs(mx[14] - b['wreckOffset']['move'][1]) < 1e-3, mx
    assert page.evaluate("id => viewer.roots.get(id).userData.parts.every(p => !p.visible)", piece)
    assert f"Starts broken: built as its wreck, {m['wreckName']}, alone" in page.locator('#pieceBroken').inner_text()
    assert page.locator('#pieceRepair').is_enabled() and page.locator('#modelWreck').is_hidden()
    page.wait_for_function("id => !viewer.modelWreck.info().rings.some(r => r.id === id)", arg=piece, timeout=10000)
    key(page, 'Control+z')
    page.wait_for_function("id => !viewer.roots.get(id).userData.propState", arg=piece, timeout=10000)
    page.wait_for_function("id => !viewer.modelWreck.info().broken.some(e => e.id === id)", arg=piece, timeout=10000)
    assert page.evaluate("id => viewer.roots.get(id).userData.parts.every(p => p.visible)", piece)
    if not builder:
        assert page.evaluate(state, piece) is None
    key(page, 'b')
    page.wait_for_function("id => viewer.roots.get(id).userData.propState === 'destroyed'", arg=piece, timeout=10000)
    # a paste of it starts broken too (a copy's state made as a project's record makes it, scene_pieces addedObject)
    count = page.evaluate('viewer.roots.size')
    box = page.locator('#viewport > canvas').bounding_box()
    cx, cy = box['x'] + box['width'] * 0.3, box['y'] + box['height'] * 0.6
    page.keyboard.press('Control+c'); page.mouse.move(cx, cy); page.keyboard.press('Control+v')
    page.wait_for_function('viewer.placing()?.ghost.visible', timeout=10000); page.mouse.click(cx, cy)
    page.wait_for_function('n => viewer.roots.size === n + 1', arg=count, timeout=10000)
    pasted = page.evaluate("""([id]) => [...viewer.roots.keys()].find(k => k !== id && viewer.roots.get(k).userData.propState === 'destroyed'
      && viewer.roots.get(k).userData.source.added?.generated?.kind === 'model') ?? null""", [piece])
    assert pasted, 'the paste of a model built broken did not start broken'
    page.wait_for_function("id => viewer.modelWreck.info().broken.some(e => e.id === id && e.drawn === 'wreck')", arg=pasted, timeout=30000)
    key(page, 'Control+z')
    page.wait_for_function('n => viewer.roots.size === n', arg=count, timeout=10000)
    page.evaluate('id => viewer.select(id)', piece)
    open_damage(page)
    page.wait_for_selector('#pieceBreakBox', timeout=20000)
    page.locator('#pieceRepair').click()
    page.wait_for_function("id => !viewer.roots.get(id).userData.propState", arg=piece, timeout=10000)
    page.evaluate('() => viewer.select(null)')
    if builder or m['wreck'] not in placed:
        return
    # a model that stays whole: Break says why, and nothing changes
    whole = placed[m['wreck']]
    page.evaluate('id => viewer.select(id)', whole)
    assert page.locator('#damageDetails').is_hidden()
    assert 'stays whole in battle' in page.locator('#modelBreak').get_attribute('title')
    key(page, 'b')
    page.wait_for_function("() => document.querySelector('#dragHint').textContent.includes('stays whole in battle')", timeout=10000)
    assert page.evaluate("id => viewer.roots.get(id).userData.propState ?? null", whole) is None
    page.evaluate('() => viewer.select(null)')


def check_pair(ctx, stamp):
    """A model and its wreck imported from one file, and reimported (the module's notes)."""
    import tempfile
    from browser_assets import assets_side, import_file, listing
    sys.path.insert(0, str(HERE.parents[1] / 'tests'))
    import shared_fixtures as sf
    errors = []
    page = open_viewer(ctx.browser, ctx.page.url, errors)
    name = f'Smoke pair {stamp}'
    try:
        with tempfile.TemporaryDirectory(prefix='smoke-pair-') as folder:
            first, second = Path(folder) / 'smoke-pair.glb', Path(folder) / 'smoke-pair v2.glb'
            first.write_bytes(sf.pair_model())
            second.write_bytes(sf.pair_model(size=(3.0, 1.0, 2.0)))
            assets_side(page)
            import_file(page, first)
            row = page.locator('#assetImportFound .pairrow')
            assert 'Crate_wreck beside Crate' in row.inner_text(), row.inner_text()
            assert page.locator('.pairchoice button.on').inner_text() == 'A model and its wreck'
            page.locator('#assetImportFound details summary').click()
            found = page.locator('#assetImportFound').inner_text()
            assert '12 in 1 part' in found, found                       # (the whole half's triangles)
            page.locator('.pairchoice button[data-pair="one"]').click()
            assert '36 in 3 parts' in page.locator('#assetImportFound').inner_text()
            assert page.locator('.pairchoice button.on').inner_text() == 'One model'
            page.locator('.pairchoice button[data-pair="pair"]').click()
            assert '12 in 1 part' in page.locator('#assetImportFound').inner_text()
            page.locator('#assetImportName').fill(name)
            page.locator('#assetImportOk').click()
            page.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
            models = {m['name']: m for m in listing(page)['models']}
            whole, wreck = models[name], models[f'{name} wreck']
            record = page.evaluate(f"() => fetch('/assets/models/{whole['id']}.json', {{ cache: 'no-store' }}).then(r => r.json())")
            assert record['breaks'] == dict(hitPoints=90, wreck=dict(asset=wreck['id'], revision=1)), record['breaks']
            # the reimport of the whole one: both offered, both saved
            page.wait_for_selector(f'#openAssetCards .card[data-id="{whole["id"]}"]', timeout=60000)
            page.locator(f'#openAssetCards .card[data-id="{whole["id"]}"]').click()
            with page.expect_file_chooser() as chooser:
                page.locator('#openAssetActs .fileactions summary').click()
                page.locator('#openAssetActs button', has_text='Reimport').click()
            chooser.value.set_files(str(second))
            page.wait_for_selector('#assetImportDialog:not([hidden])', timeout=20000)
            page.wait_for_function("() => !document.querySelector('#assetImportFound').hidden", timeout=120000)
            assert page.locator('.pairchoice button.on').inner_text() == 'This model and its wreck'
            assert f'its wreck {name} wreck from Crate_wreck' in page.locator('#assetImportFound .pairrow').inner_text()
            page.locator('#assetImportOk').click()
            page.wait_for_selector('#assetImportDialog', state='hidden', timeout=60000)
            got = page.evaluate("ids => Promise.all(ids.map(id => fetch(`/assets/models/${id}.json`, { cache: 'no-store' }).then(r => r.json())))",
                                [whole['id'], wreck['id']])
            assert (got[0]['revision'], got[1]['revision']) == (2, 2), [g['revision'] for g in got]
            assert got[0]['breaks']['wreck'] == dict(asset=wreck['id'], revision=2), got[0]['breaks']
            key(page, 'Escape')
        assert not errors, errors
    finally:
        page.close()


def check_breaking(ctx):
    errors = []
    if not ctx.args.projects:
        return skip('breaking', 'saves models and a project: needs --projects', whole=True)
    from browser_models import FIXTURE
    from browser_assets import listing
    page = open_viewer(ctx.browser, ctx.page.url, errors)
    try:
        if not any(r['id'] == FIXTURE for r in listing(page)['models']):
            return skip('breaking', f'the fixture model {FIXTURE}: the run puts it in the server\'s scratch assets folder', whole=True)
        stamp = time.strftime('%H%M%S')
        m = make_models(page, FIXTURE, stamp)
        check_left_out(page, m)
        blast = check_fold(page, m)
        if blast is None:
            return
        offset = check_wreck_view(page)
        b = check_saved(page, m, blast, offset)
        place(page, m['subjectName'], (0.48, 0.55))
        place(page, m['wreckName'], (0.6, 0.6))
        check_placed(page, m, b, blast)
        check_built_broken(page, m, b)
        builder = open_viewer(ctx.browser, page.url.split('?')[0] + '?prefab=new', errors)
        try:
            place(builder, m['subjectName'], (0.5, 0.55))
            check_placed(builder, m, b, blast, builder=True)
            check_built_broken(builder, m, b, builder=True)
        finally:
            builder.close()
        check_build(page, m, blast, b, stamp)
        check_small(ctx, FIXTURE, stamp)
        check_pair(ctx, stamp)
        assert not errors, errors
    finally:
        page.close()
