"""Materials made from pictures in the editor (browser_smoke.py --only material-view; the asset library plan, section 41,
mock 5B; stage L4b). On the Bar, with pictures the check makes in the page: a GIF dropped alone refused with its
remedy, nothing opened; more pictures than the server reads together refused before any is sent, the limit said, a
batch whose reading fails letting go all it sent, a picture no role takes let go at once and a discarded draft's own
on Close (KB-191); a colour picture and an OpenGL normal map dropped on the view opening a draft at once, each
picture's reading said, the normal's green guessed from its name and changed (one undo step), a texture's size chosen
with its cost; the repeat's white dot dragged with Snap off (nothing rounded) and Snap on (the step), undone; a draft
closed asks first and says it is not kept; saved by Ctrl+S under a name typed and not yet left (and Ctrl and C, V, X,
A the name field's own: KB-189), then saved again as a new material mapped Along (fitted once up); on that one a
smaller colour picture and a first shine picture dropped on their slots and saved with their own bytes (KB-168), then
a name typed and saved by Ctrl+S; the Assets side's Materials chip and In this map; a made wall's face given the
first under the picker's Mine (drawn, one undo step, undone, redone) and its band the second (its texture handles on
the band: KB-142); a material saved again offering its zone "Update to revision 2", never on its own; a made ground on
the Bar's floor look drawn in its donor's three materials, its top (slot 2) given a material from pictures (KB-148); a
model's slot bound to one under Choose… (Mine only), drawn, Reset, bound again and saved; a model's name typed in the
model view and saved by Ctrl+S (KB-189), the Bake preview's look asked as it opened held in flight meanwhile and none
refused (F-971); the first material deleted from its card and restored from Deleted, the wall,
the ground and the placed model naming it drawn without it meanwhile and in it again after; `mapmaker shots asset`'s
page steps for a material; and where a game install
is set, the project set up only through the page saved, built quick, and its built map read back: the wall's face,
the ground's top and the model's slot each hold the material's instance.

The run's server holds the fixture model in its scratch assets folder and is given the settings' game install, read
only (browser_smoke.py ALL_RUNS: assets=True, install=True); a server without them skips the parts that need them.
Every material and model it makes is named after the run, so it runs again on the same server."""
import sys
import time
from pathlib import Path

from browser_common import open_viewer, skip, type_project_name
from browser_walls import key
import browser_material_pick as bmp

HERE = Path(__file__).resolve().parent

# Pictures made in the page: a brick colour picture, a normal map with its rows' edges raised, a GIF the server refuses.
PICTURES = r"""async specs => {
  const out = [];
  for (const [name, kind, w, h] of specs) {
    if (kind === 'gif') { out.push(new File([new Uint8Array([71, 73, 70, 56, 57, 97, 1, 0, 1, 0, 0, 0, 0])], name, { type: 'image/gif' })); continue; }
    const c = document.createElement('canvas'); c.width = w; c.height = h;
    const g = c.getContext('2d');
    if (kind === 'brick') {
      g.fillStyle = '#c8c0b0'; g.fillRect(0, 0, w, h);
      for (let y = 0; y < h; y += h / 8) for (let x = ((y / (h / 8)) % 2) * w / 8; x < w + w / 4; x += w / 4) {
        g.fillStyle = `hsl(${8 + (x * 7 + y * 3) % 14}, 55%, ${34 + (x + y) % 12}%)`; g.fillRect(x - w / 8 + 3, y + 3, w / 4 - 6, h / 8 - 6);
      }
    } else {
      const img = g.createImageData(w, h);
      for (let y = 0; y < h; y++) for (let x = 0; x < w; x++) {
        const i = 4 * (y * w + x), ry = y % (h / 8), edge = ry < 4 ? -0.5 : ry > h / 8 - 4 ? 0.5 : 0;
        img.data[i] = 128; img.data[i + 1] = 128 + edge * 120; img.data[i + 2] = 230; img.data[i + 3] = 255;
      }
      g.putImageData(img, 0, 0);
    }
    out.push(new File([await new Promise(r => c.toBlob(r, 'image/png'))], name, { type: 'image/png' }));
  }
  return out;
}"""
# The pictures dropped on an element of the page, as a drag from the desktop drops them.
DROP = """async ([specs, target]) => {
  const files = await (%s)(specs);
  const dt = new DataTransfer(); for (const f of files) dt.items.add(f);
  const el = document.querySelector(target);
  for (const type of ['dragenter', 'dragover']) el.dispatchEvent(new DragEvent(type, { dataTransfer: dt, bubbles: true, cancelable: true }));
  el.dispatchEvent(new DragEvent('drop', { dataTransfer: dt, bubbles: true, cancelable: true }));
  return files.map(f => f.name);
}""" % PICTURES
INFO = 'viewer.materialView.info()'
# A ground patch on the Bar's floor piece's look (three slots, its top the third: KB-148), pasted on that piece.
GROUND_LOOK = dict(mesh='URB_Bar_FRAC.Meshes.URB_Bar_384CFloor', material='TexLibrary_Roof.Materials.Roof_AsphaltA-B_BLEND', measure=1)
GROUND = dict(kind='ground', version=5, ground=dict(free=1, x0=0, x1=384, y0=0, y1=384, z0=-8, z1=0, shape='patch', seed=1, look=GROUND_LOOK))
PASTE_GROUND = """async ([made, at]) => {
  const T = await import('/vendor/three/three.module.js');
  const donor = [...viewer.roots.values()].find(r => viewer.data.meshes[r.userData.source.mesh]?.name === made.ground.look.mesh);
  if (!donor) return null;
  await viewer.pasteSnapshot({ entries: [{ source: donor.userData.source, matrix: donor.matrix.clone(),
    state: { tinted: false, flags: null, generated: made, blasts: null, breaksFurther: false } }], pivotIndex: 0, name: 'ground' },
    new T.Matrix4().makeTranslation(...at));
  return [viewer.gizmo.picks().ids[0], donor.userData.source.id];
}"""
# A piece's parts: their materials' uuids and triangles, and its source's materials
PARTS = """id => { const r = viewer.roots.get(id); return { materials: r.userData.source.materials,
  parts: r.userData.parts.map(p => ({ uuid: p.material?.uuid ?? null, tris: (p.geometry.index ? p.geometry.index.count : p.geometry.attributes.position.count) / 3 })) }; }"""


def info(page):
    return page.evaluate(f'() => {INFO}')


def drop(page, specs, target='#viewport'):
    return page.evaluate(DROP, [specs, target])


def banner_text(page):
    return page.evaluate("() => document.getElementById('projectBanner')?.hidden === false ? document.getElementById('projectBanner').textContent : ''")


def check_refused(page, stamp):
    """A GIF dropped alone: refused with its remedy, said in the banner; no material opened."""
    drop(page, [[f'Smoke{stamp}_BaseColor.gif', 'gif', 1, 1]])
    page.wait_for_function("() => document.getElementById('projectBanner')?.hidden === false && /No material made/.test(document.getElementById('projectBanner').textContent)",
                           timeout=60000)
    words = banner_text(page)
    assert 'Not read:' in words and 'untried' not in words.lower(), words
    assert not page.evaluate('viewer.materialView.isOpen')
    page.evaluate("() => document.querySelector('#projectBanner button.close')?.click()")
    return words


# The pictures the page sends (POST /assets/pictures answered 201) and lets go (DELETE /assets/pictures/<token>), heard
# in the page: window.__pictures {sent, gone}.
PICTURE_PROBE = r"""() => {
  if (window.__pictures) return;
  const seen = window.__pictures = { sent: [], gone: [] };
  const open = XMLHttpRequest.prototype.open;
  XMLHttpRequest.prototype.open = function (method, url, ...rest) {
    if (method === 'POST' && String(url).startsWith('/assets/pictures'))
      this.addEventListener('load', () => { if (this.status === 201) seen.sent.push(JSON.parse(this.responseText).upload); });
    return open.call(this, method, url, ...rest);
  };
  const fetched = window.fetch;
  window.fetch = function (input, init) {
    const url = String(input?.url ?? input);
    if ((init?.method ?? 'GET') === 'DELETE' && url.includes('/assets/pictures/')) seen.gone.push(url.split('/').pop());
    return fetched.apply(this, arguments);
  };
}"""
WAITING = "() => window.__pictures.sent.filter(t => !window.__pictures.gone.includes(t))"


def close_banner(page):
    page.evaluate("() => document.querySelector('#projectBanner button.close')?.click()")


def check_batches(page, stamp):
    """KB-191: more pictures dropped together than the server reads at once are refused before any is sent, the limit
    said; a batch whose reading fails lets every picture it sent go, so nothing is left waiting on the server."""
    page.evaluate(PICTURE_PROBE)
    most = page.evaluate("async () => (await import('/material_view_rules.js')).PICTURES_AT_ONCE")
    drop(page, [[f'Smoke{stamp}_{k}_BaseColor.png', 'brick', 32, 32] for k in range(most + 1)])
    page.wait_for_function(f"() => document.getElementById('projectBanner')?.hidden === false && "
                           f"/at most {most}/.test(document.getElementById('projectBanner').textContent)", timeout=30000)
    words = banner_text(page)
    page.wait_for_timeout(500)
    assert page.evaluate('window.__pictures.sent') == [] and not page.evaluate('viewer.materialView.isOpen'), (words, page.evaluate('window.__pictures'))
    close_banner(page)
    # (the reading refused once by the server: what was sent for it let go; a refusal, as the smoke counts an answer of
    # 500 or more as the server's fault)
    page.route('**/assets/materials/reading.json', lambda route: route.fulfill(status=422, json={'error': 'The reading failed in the check.'}))
    try:
        drop(page, [[f'Smoke{stamp}_failed_BaseColor.png', 'brick', 32, 32], [f'Smoke{stamp}_failed_NormalGL.png', 'normal', 32, 32]])
        page.wait_for_function("() => /could not be read/.test(document.getElementById('projectBanner')?.textContent ?? '')", timeout=60000)
    finally:
        page.unroute('**/assets/materials/reading.json')
    page.wait_for_function(f"() => window.__pictures.sent.length === 2 && ({WAITING})().length === 0", timeout=10000)
    assert not page.evaluate('viewer.materialView.isOpen')
    close_banner(page)
    # (a draft of a colour picture and one left out: the one left out let go at once, the draft's own when discarded)
    drop(page, [[f'Smoke{stamp}_kept_BaseColor.png', 'brick', 32, 32], [f'Smoke{stamp}_kept_AO.png', 'normal', 32, 32]])
    page.wait_for_function(f"() => {INFO}?.reading?.length === 2", timeout=60000)
    assert [r['mark'] for r in info(page)['reading']] == ['ok', 'none'], info(page)['reading']
    page.wait_for_function(f"() => ({WAITING})().length === 1", timeout=10000)
    page.locator('#materialButton').click()
    page.locator('#materialClose').click()
    page.wait_for_selector('#leaveDialog:not([hidden])', timeout=10000)
    page.locator('#leaveDiscard').click()
    page.wait_for_function(f"() => !viewer.materialView.isOpen && ({WAITING})().length === 0", timeout=30000)
    return dict(most=most, refused=words, sent=len(page.evaluate('window.__pictures.sent')))


def check_draft(page, stamp):
    """A colour picture and an OpenGL normal map dropped on the view: a draft at once, its reading said, drawn; the
    green changed and back; a size chosen with its cost. Gives the draft's info."""
    names = drop(page, [[f'Smoke{stamp}_BaseColor.png', 'brick', 512, 512], [f'Smoke{stamp}_NormalGL.png', 'normal', 512, 512]])
    page.wait_for_function(f"() => {INFO}?.drawnNow", timeout=120000)
    m = info(page)
    assert m['draft'] and not m['id'] and m['edit']['name'] == f'Smoke{stamp}', m['edit']['name']
    assert page.evaluate("document.body.classList.contains('materialmode')") and page.evaluate("document.getElementById('lighting').value") == 'game'
    rows = {r['what']: r for r in m['reading']}
    assert set(rows) == set(names) and all(r['mark'] == 'ok' for r in rows.values()), m['reading']
    assert rows[names[0]]['words'].startswith('Colour') and rows[names[1]]['words'].startswith('Normal'), m['reading']
    assert m['edit']['normal']['green'] == 'opengl', m['edit']['normal']
    assert 'Read from your pictures' in page.evaluate("document.getElementById('assetPanel').textContent")
    # the green: DirectX chosen (one undo step), then put back by Ctrl+Z
    page.locator('#assetPanel .matslot[data-role="normal"] .seg button', has_text='DirectX').click()
    assert info(page)['edit']['normal'] == {'green': 'directx', 'by': 'given'} and info(page)['undo'] == 1
    key(page, 'Control+z')
    assert info(page)['edit']['normal']['green'] == 'opengl' and info(page)['undo'] == 0
    # A clean inspector shows filled channels. A file drag reveals all five valid targets.
    page.evaluate("""() => {const dataTransfer = new DataTransfer();
        dataTransfer.items.add(new File(['test'], 'new.png', {type:'image/png'}));
        document.querySelector('#assetPanel').dispatchEvent(new DragEvent('dragenter', {dataTransfer, bubbles:true}));}""")
    assert page.locator('#assetPanel .matslot:visible').count() == page.locator('#assetPanel .matslot').count()
    page.evaluate("document.querySelector('#assetPanel').dispatchEvent(new DragEvent('dragleave', {bubbles:true}))")
    assert not page.locator('#assetPanel .matslot.optional:visible').count()
    # The colour channel's size selector lists memory costs.
    sizes = page.locator('#assetPanel .matslot[data-role="colour"] .matsize')
    sizes.wait_for(timeout=60000)
    labels = sizes.locator('option').all_text_contents()
    assert all(' px · ' in label for label in labels)
    other = next(i for i in range(len(labels)) if str(i) != sizes.input_value())
    label = labels[other]
    sizes.select_option(str(other))
    chosen = info(page)['edit']['sizes']['colour']
    assert str(chosen[0]) in label, (chosen, label)
    page.wait_for_function(f"() => {INFO}?.drawnNow && {INFO}.page.weight.textures.some(t => t.role === 'colour' && t.size[0] === {chosen[0]})", timeout=120000)
    return info(page)


def dot_drag(page, which, dx, dy):
    at = page.evaluate(f"() => {INFO}.stage.dots[{which!r}]")
    assert at, page.evaluate(f"() => {INFO}.stage")
    page.mouse.move(at[0], at[1])
    page.mouse.down()
    page.mouse.move(at[0] + dx / 2, at[1] + dy / 2, steps=4)
    page.mouse.move(at[0] + dx, at[1] + dy, steps=4)
    page.mouse.up()
    page.wait_for_timeout(200)


def check_repeat(page):
    """The wall's white dot dragged: Snap off, nothing rounded; Snap on, the linear step; each one undo step."""
    dots = page.evaluate(f"() => {INFO}.stage.dots")
    which = next(k for k in dots if k.startswith('wall'))
    before = info(page)['edit']['repeat']
    depth = info(page)['undo']
    page.evaluate("viewer.setSnapMode('off')")
    dot_drag(page, which, 37, -23)
    after = info(page)['edit']['repeat']
    assert after != before and info(page)['undo'] == depth + 1, (before, after)
    assert any(abs(v - round(v)) > 1e-6 or round(v) % 16 for v in after), f'Snap off rounded the repeat: {after}'
    key(page, 'Control+z')
    assert info(page)['edit']['repeat'] == before
    page.evaluate("viewer.setSnapMode('tile')")
    dot_drag(page, which, 60, -40)
    snapped = info(page)['edit']['repeat']
    s = page.evaluate("async () => (await import('/snap_steps.js')).stepsOf('tile')")
    steps = [s['across'], s['up']]
    # (Keep its shape: the axis led moved by whole steps, the other in proportion)
    assert snapped != before and any(snapped[i] != before[i] and abs((snapped[i] - before[i]) / steps[i] - round((snapped[i] - before[i]) / steps[i])) < 1e-6
                                     for i in (0, 1)), (before, snapped, steps)
    key(page, 'Control+z')
    assert info(page)['edit']['repeat'] == before
    page.evaluate("viewer.setSnapMode('off')")
    return dict(off=after, on=snapped, steps=steps)


def check_scale_guide(page):
    """The shared stage carries one labelled, life-size reference, separate from the editable samples and model."""
    guide = page.evaluate("""() => {
      const stage = viewer.assetView.frame.stage, guide = stage.getObjectByName('soldier scale guide');
      if (!guide?.visible) return null;
      const body = guide.children.find(c => c.isMesh), label = guide.children.find(c => c.isSprite);
      body.geometry.computeBoundingBox();
      const {min, max} = body.geometry.boundingBox;
      return [min.y, max.y, label.position.y, label.name, label.visible, label.material.sizeAttenuation, body.castShadow];
    }""")
    assert guide == [0, 115, 115, 'Soldier · 1.8 m', True, False, False], guide


def check_frame(page):
    """Frame (F) in a narrow window: the samples fitted to the part of the view the panel leaves, none under it."""
    size = page.viewport_size
    try:
        page.set_viewport_size(dict(width=800, height=700))
        page.wait_for_timeout(400)
        key(page, 'f')
        page.wait_for_timeout(200)
        box = page.evaluate('() => viewer.materialView.samplesOnScreen()')
        view = page.evaluate("() => { const r = document.getElementById('viewport').getBoundingClientRect(); return [r.left, r.top, r.right, r.bottom]; }")
        panel = page.evaluate("() => document.getElementById('assetPanel').getBoundingClientRect().left")
        assert box and box[0] >= view[0] and box[2] <= panel, (box, view, panel)
    finally:
        page.set_viewport_size(size)
        page.wait_for_timeout(400)
        key(page, 'f')


def check_leave_draft(page):
    """Close on a draft: the question says a draft not saved is not kept; Cancel keeps it open."""
    page.locator('#materialButton').click()
    page.locator('#materialClose').click()
    page.wait_for_selector('#leaveDialog:not([hidden])', timeout=10000)
    words = page.locator('#leaveName').inner_text()
    assert 'A draft that is not saved is not kept' in words, words
    page.locator('#leaveCancel').click()
    assert page.evaluate('viewer.materialView.isOpen')
    return words


def save(page):
    page.locator('#assetPanel button.accent', has_text='Save').click()
    page.wait_for_function(f"() => {INFO}?.id && !{INFO}.dirty", timeout=120000)
    return info(page)


def check_save_as_along(page, stamp):
    """The saved material mapped Along (fitted once up) and saved as a new one: Save as new from its menu."""
    page.locator('#assetPanel .seg button', has_text='Along, fitted once up').click()
    assert info(page)['edit']['mapping'] == 'along'
    page.locator('#materialButton').click()
    page.locator('#materialSaveAs').click()
    page.locator('#materialSaveAsName').fill(f'Smoke{stamp} dado')
    page.locator('#materialSaveAsOk').click()
    page.wait_for_function(f"() => {INFO}?.edit.name === 'Smoke{stamp} dado' && !{INFO}.dirty", timeout=120000)
    return info(page)


def check_replace(page, stamp):
    """KB-168: on the saved material open, a smaller colour picture dropped on its slot and a shine picture on the
    empty Shine slot (a role it had none of): each the picture sent, never the saved one kept; saved, the server's
    record has the new colour's sides and the shine."""
    aid = info(page)['id']
    before = page.evaluate(f"() => fetch('/assets/materials/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    small = before['pictures']['colour']['width'] // 4
    for role, spec in (('colour', [f'Smoke{stamp}_small.png', 'brick', small, small]), ('shine', [f'Smoke{stamp}_shine.png', 'normal', 64, 64])):
        drop(page, [spec], f'#assetPanel .matslot[data-role="{role}"]')
        page.wait_for_function(f"() => {INFO}?.edit.pictures[{role!r}]?.fileName === {spec[0]!r}", timeout=60000)
        picture = info(page)['edit']['pictures'][role]
        assert picture.get('upload') and not picture.get('kept'), (role, picture)
    page.wait_for_function(f"() => {INFO}?.drawnNow", timeout=120000)
    saved = save(page)
    after = page.evaluate(f"() => fetch('/assets/materials/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    assert saved['revision'] == before['revision'] + 1 and after['pictures']['colour']['width'] == small, (before['pictures'], after['pictures'])
    assert 'shine' in after['pictures'], after['pictures']
    return dict(colour=[before['pictures']['colour']['width'], small], roles=sorted(after['pictures']))


# The Ctrl keys a text field's keydown had taken from it (prevented) by the view's handler, of `keys`.
FIELD_KEYS = """([selector, keys]) => { const box = document.querySelector(selector); box.focus();
  return keys.filter(k => !box.dispatchEvent(new KeyboardEvent('keydown', { key: k, ctrlKey: true, bubbles: true, cancelable: true }))); }"""


def typed_and_saved(page, selector, name):
    """`name` typed into the field `selector` over what it held (the field's own Ctrl+A), Ctrl+S pressed in it."""
    box = page.locator(selector)
    box.click()
    box.press('Control+a')
    page.keyboard.type(name)
    page.keyboard.press('Control+s')


def check_typed_draft(page, stamp):
    """KB-189, the material view: a name typed into the draft's name field and Ctrl+S pressed before leaving it saves
    the draft under that name; Ctrl and C, V, X or A in the field are the field's own, Ctrl+O still the view's."""
    name = f'Smoke{stamp} first'
    assert page.evaluate(FIELD_KEYS, ['#assetPanel input.assetname', ['c', 'v', 'x', 'a', 'o']]) == ['o']
    typed_and_saved(page, '#assetPanel input.assetname', name)
    page.wait_for_function(f"() => {INFO}?.id && !{INFO}.dirty", timeout=120000)
    m = info(page)
    record = page.evaluate(f"() => fetch('/assets/materials/{m['id']}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    assert m['edit']['name'] == name and record['name'] == name, (m['edit']['name'], record['name'])
    return m


def check_typed_saved(page, stamp):
    """KB-189, the material view: on a saved material open, a name typed and Ctrl+S pressed in the field saves it as
    its next revision under that name, never "nothing to save"."""
    m = info(page)
    name = f'Smoke{stamp} dado renamed'
    typed_and_saved(page, '#assetPanel input.assetname', name)
    page.wait_for_function(f"r => {INFO}?.revision > r && !{INFO}.dirty", arg=m['revision'], timeout=120000)
    record = page.evaluate(f"() => fetch('/assets/materials/{m['id']}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    assert record['name'] == name and record['revision'] == m['revision'] + 1, (record['name'], record['revision'], m['revision'])
    return dict(id=m['id'], revision=record['revision'])


# The page's Bake preview requests (POST /assets/bakes) held until the model `aid`'s save has been answered, or 3 s, and
# each answer's status kept (window.bakesSeen): a look asked as the model opens is then in flight while the name typed
# is saved, as a slow look meets it, every time (F-971). window.bakesHeld() puts fetch back.
HOLD_BAKES = """aid => {
  const real = window.fetch; let landed; const put = new Promise(r => { landed = r; });
  window.bakesSeen = [];
  window.fetch = async (url, init = {}) => {
    const path = String(url), method = init.method ?? 'GET';
    if (path === '/assets/bakes' && method === 'POST') {
      await Promise.race([put, new Promise(r => setTimeout(r, 3000))]);
      const answer = await real(url, init); window.bakesSeen.push(answer.status); return answer;
    }
    const answer = await real(url, init);
    if (method === 'PUT' && path === `/assets/models/${aid}.json`) landed();
    return answer;
  };
  window.bakesHeld = () => { window.fetch = real; return window.bakesSeen; };
}"""


def check_model_typed(page, stamp):
    """KB-189, the model view: a copy of the fixture model opened, a name typed and Ctrl+S pressed in the field saves
    it under that name (a revision more); Ctrl and C, V, X or A in the field are the field's own. The Bake preview's look
    asked as it opens is held in flight while the name is saved: the save waits for it, so no look of the revision it
    replaces is refused (F-971)."""
    from browser_models import FIXTURE
    name = f'Smoke{stamp} typed crate'
    aid = page.evaluate("""([fixture, name]) => fetch(`/assets/models/${fixture}/duplicate`, { method: 'POST',
        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) }).then(r => r.json()).then(j => j.id)""", [FIXTURE, name])
    page.evaluate(HOLD_BAKES, aid)
    page.evaluate(f"() => viewer.assetView.open({aid!r})")
    page.wait_for_function(f"() => viewer.assetView.info()?.id === {aid!r}", timeout=60000)
    check_scale_guide(page)
    assert page.evaluate(FIELD_KEYS, ['#assetPanel input.assetname', ['c', 'v', 'x', 'a', 'o']]) == ['o']
    revision = page.evaluate(f"() => fetch('/assets/models/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json()).then(r => r.revision)")
    typed_and_saved(page, '#assetPanel input.assetname', f'{name} 2')
    page.wait_for_function(f"r => fetch('/assets/models/{aid}.json', {{ cache: 'no-store' }}).then(x => x.json()).then(x => x.revision > r)",
                           arg=revision, timeout=60000)
    page.wait_for_function('() => !viewer.assetView.info().dirty', timeout=60000)
    # (the look asked as it opened, then the one of the revision saved: neither refused)
    page.wait_for_function('() => window.bakesSeen.length >= 2', timeout=30000)
    seen = page.evaluate('() => window.bakesHeld()')
    assert 409 not in seen, seen
    record = page.evaluate(f"() => fetch('/assets/models/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    assert record['name'] == f'{name} 2', record['name']
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    return dict(id=aid, name=record['name'], revision=record['revision'])


def close_view(page):
    page.locator('#materialButton').click()
    page.locator('#materialClose').click()
    page.wait_for_function('() => !viewer.materialView.isOpen', timeout=30000)


def assets_cards(page, chip):
    page.evaluate("() => viewer.showOpen('assets')")
    page.wait_for_selector('#openAssetDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => viewer.assetWindow.count !== null", timeout=30000)
    page.evaluate(f"() => viewer.assetWindow.setChip({chip!r})")
    page.wait_for_timeout(300)
    state = page.evaluate('() => viewer.assetWindow.state()')
    page.locator('#openAssetClose').click()
    page.wait_for_selector('#openAssetDialog', state='hidden', timeout=10000)
    return state


MATERIALS = "() => fetch('/assets/materials.json', { cache: 'no-store' }).then(r => r.json()).then(a => a.materials)"
DELETED = "() => fetch('/assets/deleted.json', { cache: 'no-store' }).then(r => r.json()).then(a => a.deleted)"


def check_material_cards(page, of, stamp, folder):
    """The Assets side's actions on a material's card: Duplicate, Rename (its id kept), Delete, Restore from
    Deleted, Export (a .zip bundle). Run on a copy of `of`, which stays as it is. Gives the copy's id."""
    page.evaluate("() => viewer.showOpen('assets')")
    page.wait_for_selector('#openAssetDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => viewer.assetWindow.count !== null", timeout=30000)
    page.evaluate("() => viewer.assetWindow.setChip('materials')")
    # The search tip describes the Materials scope.
    place = page.locator('#openAssetFilter').get_attribute('title')
    assert place.startswith('A material') and '.glb' not in place, place
    card = lambda key: page.locator(f'#openAssetCards .card[data-id="{key}"]')     # noqa: E731
    act = lambda label: page.locator('#openAssetActs button', has_text=label).first      # noqa: E731
    before = {m['id'] for m in page.evaluate(MATERIALS)}
    card(f'material:{of}').click()
    page.locator('#openAssetActs .fileactions summary').click()
    act('Duplicate').click()
    page.wait_for_function(f"ids => ({MATERIALS})().then(ms => ms.some(m => !ids.includes(m.id)))", arg=sorted(before), timeout=30000)
    copy = next(m for m in page.evaluate(MATERIALS) if m['id'] not in before)
    name = f'Smoke{stamp} copy renamed'
    card(f'material:{copy["id"]}').click()
    page.locator('#openAssetActs .fileactions summary').click()
    act('Rename').click()
    box = page.locator('#openAssetActs input.prefabrename')
    box.fill(name)
    box.press('Enter')
    page.wait_for_function(f"([id, name]) => ({MATERIALS})().then(ms => ms.some(m => m.id === id && m.name === name))",
                           arg=[copy['id'], name], timeout=30000)
    card(f'material:{copy["id"]}').click()
    page.locator('#openAssetActs .fileactions summary').click()
    act('Delete').click()
    act('Delete it').click()
    page.wait_for_function(f"id => ({MATERIALS})().then(ms => !ms.some(m => m.id === id))", arg=copy['id'], timeout=30000)
    gone = next(d for d in page.evaluate(DELETED) if d['id'] == copy['id'])
    page.evaluate("() => viewer.assetWindow.setChip('deleted')")
    card(gone['entry']).click()
    act('Restore').click()
    page.wait_for_function(f"([id, name]) => ({MATERIALS})().then(ms => ms.some(m => m.id === id && m.name === name))",
                           arg=[copy['id'], name], timeout=30000)
    page.evaluate("() => viewer.assetWindow.setChip('materials')")
    card(f'material:{copy["id"]}').click()
    with page.expect_download() as download:
        page.locator('#openAssetActs .fileactions summary').click()
        act('Export').click()
    bundle = folder / download.value.suggested_filename
    download.value.save_as(str(bundle))
    assert bundle.suffix == '.zip' and bundle.stat().st_size > 0, bundle
    assert of in {m['id'] for m in page.evaluate(MATERIALS)}
    page.locator('#openAssetClose').click()
    page.wait_for_selector('#openAssetDialog', state='hidden', timeout=10000)
    return copy['id']


def entry(page, pid, zone):
    return page.evaluate("([id, zone]) => viewer.zoneMaterialOf(id, zone)?.entry?.material ?? null", [pid, zone])


def drawn(page, pid, zone):
    return page.evaluate("([id, zone]) => (viewer.zoneMaterialOf(id, zone)?.drawn ?? []).map(d => [d.slot, String(d.id ?? ''), String(d.name ?? '')])", [pid, zone])


def choose_mine(page, opener, aid, both):
    """The picker opened by `opener` on its Materials side, its Mine chip, the material `aid` chosen."""
    bmp.open_materials(page, opener, both=both)
    page.locator('.lookpicker .matchips button[data-chip="mine"]').click()
    card = page.locator(f'.lookpicker .matcard[data-path="asset:{aid}"]')
    card.wait_for(timeout=30000)
    card.click()


def check_wall(page, first, dado):
    """A made wall's face given the first material under Mine (drawn, one undo step, undone and redone); its band the
    Along one, the band's texture handles on the band (KB-142). Gives the wall's id."""
    wall, = bmp.paste(page, [bmp.WALL])
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_selector('#wallFaceRows:not([hidden])')
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    choose_mine(page, lambda: page.locator('#wallFaceA .facechoose').click(), first['id'], True)
    page.wait_for_function("([id, aid]) => viewer.zoneMaterialOf(id, 'A.surface')?.entry?.material?.asset === aid", arg=[wall, first['id']], timeout=30000)
    assert entry(page, wall, 'A.surface') == {'asset': first['id'], 'revision': 1}
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    page.wait_for_function("([id, aid]) => (viewer.zoneMaterialOf(id, 'A.surface')?.drawn ?? []).length && viewer.zoneMaterialOf(id, 'A.surface').drawn"
                           ".every(d => [d.id, d.name].some(v => String(v).startsWith(`asset:${aid}:`)))", arg=[wall, first['id']], timeout=60000)
    key(page, 'Control+z')
    page.wait_for_function("id => viewer.zoneMaterialOf(id, 'A.surface')?.entry === null || !viewer.zoneMaterialOf(id, 'A.surface')?.entry", arg=wall, timeout=10000)
    key(page, 'Control+y')
    page.wait_for_function("([id, aid]) => viewer.zoneMaterialOf(id, 'A.surface')?.entry?.material?.asset === aid", arg=[wall, first['id']], timeout=10000)
    # its band: the material mapped Along, fitted once up; the band's texture handles on the band's own heights
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_function("() => viewer.zoneRowsState().some(r => r.zone === 'A.band')", timeout=10000)
    choose_mine(page, lambda: page.locator('.lightbox:not([hidden]) .zonerow[data-zone="A.band"] .zonechoose').click(), dado['id'], False)
    page.wait_for_function("([id, aid]) => viewer.zoneMaterialOf(id, 'A.band')?.entry?.material?.asset === aid", arg=[wall, dado['id']], timeout=30000)
    page.evaluate('id => viewer.select(id)', wall)
    page.wait_for_timeout(300)
    # (the row picked: a click on it, unless choosing for it picked it already, as a second click lets it go)
    if page.evaluate('viewer.zoneActive()') != {'id': wall, 'zone': 'A.band'}:
        page.locator('.lightbox:not([hidden]) .zonerow[data-zone="A.band"]').click()
    assert page.evaluate('viewer.zoneActive()') == {'id': wall, 'zone': 'A.band'}, page.evaluate('viewer.zoneActive()')
    if not page.evaluate("document.getElementById('texFold').open"):
        page.locator('#texFold > summary').click()
    page.wait_for_function('() => viewer.textureHandles()?.slide', timeout=30000)
    h = page.evaluate('viewer.textureHandles()')
    # (the Bar's look's band runs 12 to 192 up the face: the pattern's corner at its foot or top, not the face's 384)
    assert any(abs(h['at'][1] - z) < 1e-3 for z in (12, 192)), h
    page.locator('#texFold > summary').click()
    key(page, 'Escape')
    return wall, h['at']


def check_update(page, wall, first):
    """The first material changed and saved (revision 2) from the Assets side's card: the wall's zone still names
    revision 1, its row offering "Update to revision 2", which takes it in one undo step."""
    page.evaluate("() => viewer.showOpen('assets')")
    page.wait_for_selector('#openAssetDialog:not([hidden])', timeout=20000)
    page.evaluate("() => viewer.assetWindow.setChip('materials')")
    page.locator(f'#openAssetCards .card[data-id="material:{first["id"]}"]').dblclick()
    page.wait_for_function(f"() => {INFO}?.id === {first['id']!r} && {INFO}.drawnNow", timeout=120000)
    page.locator('#assetPanel .fold summary', has_text='Values').click()
    shine = page.locator('#assetPanel input[aria-label="shine"]')
    shine.fill('0.6'); shine.press('Enter')
    assert info(page)['dirty']
    saved = save(page)
    assert saved['revision'] == 2, saved['revision']
    close_view(page)
    assert entry(page, wall, 'A.surface') == {'asset': first['id'], 'revision': 1}, 'a saved material changed a zone on its own'
    page.evaluate('id => viewer.select(id)', wall)
    button = page.locator('.lightbox:not([hidden]) .zoneupdate').first
    button.wait_for(timeout=30000)
    assert button.inner_text() == 'Update to revision 2', button.inner_text()
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    button.click()
    page.wait_for_function("([id, aid]) => viewer.zoneMaterialOf(id, 'A.surface')?.entry?.material?.revision === 2", arg=[wall, first['id']], timeout=30000)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1


def check_ground(page, first):
    """A made ground on the Bar's floor look: drawn in its donor's three materials, its top (slot 2) too; then its top
    given the material from pictures, drawn on that slot (KB-148)."""
    got = page.evaluate(PASTE_GROUND, [GROUND, [0, 900, 400]])
    if got is None:
        return skip('material-view', 'the made ground on the Bar\'s floor look: no piece of that mesh on the map')
    ground, donor = got
    page.wait_for_function("id => viewer.wallMeshReady(id)", arg=ground, timeout=90000)
    g, d = page.evaluate(PARTS, ground), page.evaluate(PARTS, donor)
    assert g['materials'] == d['materials'] and len(g['parts']) == 3, (g, d)
    tops = [k for k, p in enumerate(g['parts']) if p['tris']]
    assert 2 in tops and all(g['parts'][k]['uuid'] for k in tops), g
    page.evaluate('id => viewer.select(id)', ground)
    page.wait_for_function("() => viewer.zoneRowsState().some(r => r.zone === 'top')", timeout=10000)
    choose_mine(page, lambda: page.locator('.lightbox:not([hidden]) .zonerow[data-zone="top"] .zonechoose').click(), first['id'], True)
    page.wait_for_function("([id, aid]) => viewer.zoneMaterialOf(id, 'top')?.entry?.material?.asset === aid", arg=[ground, first['id']], timeout=30000)
    page.wait_for_function("([id, aid]) => (viewer.zoneMaterialOf(id, 'top')?.drawn ?? []).some(d => d.slot === 2 && [d.id, d.name].some(v => String(v).startsWith(`asset:${aid}:`)))",
                           arg=[ground, first['id']], timeout=60000)
    key(page, 'Escape')
    return ground


def check_slot(page, first, stamp):
    """A copy of the fixture model: its slot bound to the material under Choose… (Mine only), drawn; Reset; bound again
    and saved, the record keeping {asset, revision}; its Materials fold opened as the panel is redrawn stays open
    (F-972). Gives the copy's id and name."""
    from browser_models import FIXTURE
    name = f'Smoke{stamp} crate'
    aid = page.evaluate("""([fixture, name]) => fetch(`/assets/models/${fixture}/duplicate`, { method: 'POST',
        headers: { 'Content-Type': 'application/json' }, body: JSON.stringify({ name }) }).then(r => r.json()).then(j => j.id)""", [FIXTURE, name])
    # (a copy of a fixture another run bound starts with the file's own: its binding taken away through the same route)
    page.evaluate("""async id => { const r = await (await fetch(`/assets/models/${id}.json`, { cache: 'no-store' })).json();
        if (!r.slots.some(s => s.binding)) return;
        await fetch(`/assets/models/${id}.json`, { method: 'PUT', headers: { 'Content-Type': 'application/json' },
          body: JSON.stringify({ expectedRevision: r.revision, changes: { slots: r.slots.map(s => ({ name: s.name, glow: s.glow, material: null })) } }) }); }""", aid)
    page.evaluate(f"() => viewer.assetView.open({aid!r})")
    page.wait_for_function(f"() => viewer.assetView.info()?.id === {aid!r}", timeout=60000)
    # (the panel redrawn at once, before the fold's toggle event, as the weight's or the light layout's answer can, once
    # every answer that redraws it has come: the fold stays open, F-972)
    page.wait_for_function("""() => { const p = document.querySelector('#assetPanel'), t = p.textContent;
        const w = [...p.querySelectorAll('details')].find(d => d.querySelector('.headname')?.textContent === 'Weight');
        return w && w.querySelector('.foldval').textContent !== '…' && !/working it out|Working out/.test(t); }""", timeout=60000)
    page.evaluate("""() => { const f = [...document.querySelectorAll('#assetPanel details')].find(d => d.querySelector('.headname')?.textContent === 'Materials');
        if (f) f.open = true; viewer.assetView.setCollision(false); }""")
    row = page.locator('#assetPanel .slotbind').first
    row.wait_for(timeout=30000)
    assert "the file's own" in row.inner_text(), row.inner_text()
    row.locator('button', has_text='Choose').click()
    page.wait_for_function("() => viewer.lookPickerState()?.materials?.ready || viewer.lookPickerState()?.materials?.error", timeout=60000)
    st = page.evaluate('viewer.lookPickerState()')
    assert st['materials']['chip'] == 'mine' and not st['sides'], st
    assert all(c['path'].startswith('asset:') for c in st['materials']['cards']), 'a model\'s slot is offered only your materials'
    page.locator(f'.lookpicker .matcard[data-path="asset:{first["id"]}"]').click()
    page.wait_for_function("() => viewer.assetView.info().edit.slots[0].material", timeout=30000)
    slot = page.evaluate('viewer.assetView.info().edit.slots[0]')
    assert slot['material'] == {'asset': first['id'], 'revision': 2}, slot
    page.wait_for_function(f"() => /Drawn in Yours: Smoke{stamp}/.test(document.querySelector('#assetPanel .slotbind')?.textContent ?? '')", timeout=60000)
    page.locator('#assetPanel .slotbind button', has_text='Reset').click()
    assert not page.evaluate('viewer.assetView.info().edit.slots[0].material ?? null'), page.evaluate('viewer.assetView.info().edit.slots[0]')
    page.locator('#assetPanel .slotbind button', has_text='Choose').click()
    page.wait_for_function("() => viewer.lookPickerState()?.materials?.ready", timeout=60000)
    page.locator(f'.lookpicker .matcard[data-path="asset:{first["id"]}"]').click()
    page.wait_for_function("() => viewer.assetView.info().edit.slots[0].material", timeout=30000)
    page.evaluate('() => viewer.assetView.save()')
    page.wait_for_function('() => !viewer.assetView.info().dirty', timeout=60000)
    record = page.evaluate(f"() => fetch('/assets/models/{aid}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    bound = [s for s in record['slots'] if s.get('binding')]
    assert bound and bound[0]['binding'] == {'asset': first['id'], 'revision': 2}, record['slots']
    # saved bound, then Reset: the file's own drawn at once, not once saved (the page record's `own` for the slot);
    # undone, the bound one again
    own, drawn = bound[0]['own'], bound[0]['material']
    page.wait_for_function("() => viewer.assetView.info()?.slotsDrawn?.length > 0", timeout=60000)
    page.locator('#assetPanel .slotbind button', has_text='Reset').click()
    page.wait_for_function("own => viewer.assetView.info().slotsDrawn.some(d => d.id === own)", arg=own, timeout=30000)
    key(page, 'Control+z')
    page.wait_for_function("was => viewer.assetView.info().slotsDrawn.some(d => d.id === was) && !viewer.assetView.info().dirty",
                           arg=drawn, timeout=30000)
    page.locator('#assetButton').click()
    page.locator('#assetClose').click()
    page.wait_for_function('() => !viewer.assetView.isOpen', timeout=60000)
    return aid, name


def check_card_delete(page, first, made, crate):
    """The first material deleted from its card on the Assets side, then restored from Deleted: the made pieces naming
    it (`made`: [(id, zone)]) are drawn in their look's own there meanwhile and the placed crate bound to it in its
    file's own, as the document opened again draws them; restored, each in the material again (KB-187's rule for a
    model, a material's card's too)."""
    mine = f'asset:{first["id"]}:'
    zone_is = """([id, zone, mine, on]) => { const d = viewer.zoneMaterialOf(id, zone)?.drawn ?? [];
      return d.length > 0 && d.some(x => [x.id, x.name].some(v => String(v).startsWith(mine))) === on; }"""
    # (its material gone: the zone's row says so and no slot of the piece is drawn in it)
    zone_gone = """([id, zone, mine]) => viewer.zoneMaterialOf(id, zone)?.row?.status === 'missing'
      && !(viewer.roots.get(id)?.userData.source.materials ?? []).some(m => String(m).startsWith(mine))"""
    placed = page.evaluate("""aid => [...viewer.roots.values()].find(r => !r.userData.deleted
      && r.userData.source.added?.generated?.model?.asset === aid)?.userData.source.id""", crate)
    record = page.evaluate(f"() => fetch('/assets/models/{crate}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    bound = next(s for s in record['slots'] if s.get('binding'))
    drawn = bound['material']
    holds = "([id, m]) => (viewer.roots.get(id)?.userData.source.materials ?? []).includes(m)"
    for pid, zone in made:
        assert page.evaluate(zone_is, [pid, zone, mine, True]), (zone, page.evaluate("([id, z]) => viewer.zoneMaterialOf(id, z)", [pid, zone]))
    assert placed and page.evaluate(holds, [placed, drawn]), page.evaluate('id => viewer.roots.get(id)?.userData.source.materials', placed)
    card = lambda key: page.locator(f'#openAssetCards .card[data-id="{key}"]')     # noqa: E731
    act = lambda label: page.locator('#openAssetActs button', has_text=label).first      # noqa: E731
    page.evaluate("() => viewer.showOpen('assets')")
    page.wait_for_selector('#openAssetDialog:not([hidden])', timeout=20000)
    page.wait_for_function("() => viewer.assetWindow.count !== null", timeout=30000)
    page.evaluate("() => viewer.assetWindow.setChip('materials')")
    card(f'material:{first["id"]}').click()
    page.locator('#openAssetActs .fileactions summary').click()
    act('Delete').click()
    act('Delete it').click()
    page.wait_for_function(f"id => ({MATERIALS})().then(ms => !ms.some(m => m.id === id))", arg=first['id'], timeout=30000)
    for pid, zone in made:
        page.wait_for_function(zone_gone, arg=[pid, zone, mine], timeout=30000)
    # (the slot drawn in the file's own, as the server's page record names it now its material is gone)
    now = page.evaluate(f"() => fetch('/assets/models/{crate}.json', {{ cache: 'no-store' }}).then(r => r.json())")
    left = next(s for s in now['slots'] if s.get('bound') == first['id'])['material']
    assert left != drawn, (left, drawn)
    page.wait_for_function(holds, arg=[placed, left], timeout=30000)
    assert not page.evaluate(holds, [placed, drawn])
    gone = next(d for d in page.evaluate(DELETED) if d['id'] == first['id'])
    page.evaluate("() => viewer.assetWindow.setChip('deleted')")
    card(gone['entry']).click()
    act('Restore').click()
    page.wait_for_function(f"id => ({MATERIALS})().then(ms => ms.some(m => m.id === id))", arg=first['id'], timeout=30000)
    for pid, zone in made:
        page.wait_for_function(zone_is, arg=[pid, zone, mine, True], timeout=30000)
    page.wait_for_function(holds, arg=[placed, drawn], timeout=30000)
    page.locator('#openAssetClose').click()
    page.wait_for_selector('#openAssetDialog', state='hidden', timeout=10000)


def check_shots_steps(page, first):
    """`mapmaker shots asset`'s steps for a material (material_shots.py), run in this page: opened, made ready, a
    picture's view from the battle camera and near the wall, then put back."""
    for folder in (HERE.parents[1], HERE.parents[1] / 'mapmaking'):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    import material_shots as ms
    run = lambda body, arg: page.evaluate('async (arg) => {%s}' % body, arg)      # noqa: E731
    opened = run(ms.OPEN, [first['id']])
    assert opened['id'] == first['id'] and opened['revision'] == 2, opened
    canvas = run(ms.READY, ['stage'])['canvas']
    assert canvas['width'] > 0 and canvas['height'] > 0
    far = run(ms.SHOT, ['game', None, 2, 1])
    near = run(ms.SHOT, ['game', 'wall', 0, None])
    assert not far.get('late') and far['camera']['turn'] == 2 and near['camera']['sample'] == 'wall', (far, near)
    assert page.evaluate("document.getElementById('materialBoxes').checked") is not None
    run("viewer.materialView.forPicture(false); document.getElementById('mapmakerShots')?.remove();", None)
    close_view(page)


def used_materials(path):
    """{component export: [the names of its slots' materials]} of the built map's components that override materials."""
    for folder in (HERE.parents[1] / 'bake', HERE.parents[1], HERE.parent):
        if str(folder) not in sys.path:
            sys.path.insert(0, str(folder))
    from package import Package
    q = Package(str(path))
    out = {}
    for i in range(1, len(q.exports) + 1):
        if not q.cls(i).endswith('StaticMeshComponent'):
            continue
        raw = q.effective(i, 'Materials')
        if raw:
            out[i] = (q.cls(i), [q.name(m).split('.')[-1] if m else '' for m in q.refs(raw)])
    return out


def check_build(page, first, stamp):
    """Where a game install is set: the project (set up only through the page) saved, built quick, and its built map
    read back: the wall's face, the ground's top and the model's slot hold the material's instance."""
    # (the server's own install, as --all gives it: the check's process may read a scratch settings file)
    game = page.evaluate("fetch('/setup.json?checks=0').then(r => r.ok ? r.json() : null).then(s => s?.game?.folder ?? null)")
    if not game:
        return skip('material-view', 'the quick Build read back: needs a test server given a game install')
    key(page, 'Control+s')
    page.wait_for_selector('#fileDialog:not([hidden])')
    type_project_name(page, f'Smoke materials {stamp}')
    page.locator('#fileName').press('Enter')
    page.wait_for_function('() => viewer.project()?.revision >= 1 && !viewer.project().dirty', timeout=60000)
    pid = page.evaluate('viewer.project().id')
    from browser_models import wait_build
    from browser_breaking import read_back_path
    package = wait_build(page, pid, True, None, timeout=1200)
    report = page.evaluate("id => fetch(`/projects/${id}/build.json`).then(r => r.json())", pid)
    path = read_back_path(report)
    if path is None:
        return skip('material-view', f'the quick Build\'s package was not found to read back ({sorted(package)})')
    sys.path.insert(0, str(HERE.parents[1] / 'bake'))
    import custom_materials
    prefix = custom_materials.PREFIX + custom_materials._stem(first['id']) + '_'
    used = used_materials(path)
    holding = {i: (cls, names) for i, (cls, names) in used.items() if any(n.startswith(prefix) for n in names)}
    classes = sorted(cls for cls, _ in holding.values())
    # (the wall and the ground: fracturing components of made pieces; the model: its own component)
    assert len(holding) >= 3 and 'FracturedStaticMeshComponent' in classes, (prefix, used)
    return dict(components=len(holding), classes=classes)


def check_material_view(ctx):
    errors = []
    if not ctx.args.projects:
        return skip('material-view', 'saves materials, a model and a project: needs --projects', whole=True)
    page = open_viewer(ctx.browser, ctx.page.url, errors, expected=(400, 422))
    out = {}
    try:
        offer = page.evaluate("() => fetch('/materials/offer.json', { method: 'POST', headers: { 'Content-Type': 'application/json' }, "
                              "body: JSON.stringify({ on: 'wall' }) }).then(r => r.ok ? r.json() : null).catch(() => null)")
        if not offer or not offer.get('rows'):
            return skip('material-view', 'the game\'s materials are not indexed or no install is set: the run gives the server the settings\' install',
                        whole=True)
        stamp = time.strftime('%H%M%S')
        out['refused'] = check_refused(page, stamp)
        out['batches'] = check_batches(page, stamp)
        check_draft(page, stamp)
        out['leave'] = check_leave_draft(page)
        out['repeat'] = check_repeat(page)
        check_scale_guide(page)
        check_frame(page)
        first = check_typed_draft(page, stamp)
        assert first['id'] and first['revision'] == 1 and not first['draft'], first
        dado = check_save_as_along(page, stamp)
        assert dado['id'] != first['id'] and dado['edit']['mapping'] == 'along', dado
        out['replace'] = check_replace(page, stamp)
        out['typed'] = check_typed_saved(page, stamp)
        close_view(page)
        state = assets_cards(page, 'materials')
        keys = {c['key'] for c in state['cards']}
        assert {f'material:{first["id"]}', f'material:{dado["id"]}'} <= keys and all(c['kind'] == 'material' for c in state['cards'] if c['key'] != '+import'), state
        folder = Path(ctx.args.screenshot).parent if ctx.args.screenshot else Path(__import__('tempfile').mkdtemp(prefix='materials-'))
        out['cards'] = check_material_cards(page, dado['id'], stamp, folder)
        wall, out['band'] = check_wall(page, first, dado)
        here = assets_cards(page, 'here')
        assert f'material:{first["id"]}' in {c['key'] for c in here['cards']}, here
        check_update(page, wall, first)
        out['ground'] = check_ground(page, first)
        crate, crate_name = check_slot(page, first, stamp)
        from browser_breaking import place
        place(page, crate_name, (0.5, 0.55))
        out['model'] = check_model_typed(page, stamp)
        check_card_delete(page, first, [(wall, 'A.surface')] + ([(out['ground'], 'top')] if out['ground'] else []), crate)
        check_shots_steps(page, first)
        out['build'] = check_build(page, first, stamp)
        out.update(first=first['id'], dado=dado['id'], crate=crate)
        assert not errors, errors
    finally:
        page.close()
    return out
