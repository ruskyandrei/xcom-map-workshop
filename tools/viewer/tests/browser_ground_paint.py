"""The Paint fold on an open flat map with the GroundForest donor cached (browser_smoke --only ground-paint).
Start on plain ground and choose the look in the actual picker. No saved project or installation changes.
"""
from browser_looks import card, cards, choose, from_above, generated, remade
from browser_walls import build_menu, drag, ground_point, made_ids


def check_ground_paint(browser, url, open_viewer):
    errors = []
    p = open_viewer(browser, url, errors)
    try:
        return check_page(p, errors)
    finally:
        p.close()


def check_brush_widths(p):
    """Exercise native select sizing without requiring a material scan or any user assets."""
    widths = p.locator('#inspector').evaluate("""panel => {
      const select = panel.querySelector('#paintBrushLayer'), name = panel.querySelector('#paintBrushName');
      const option = new Option('Floor Concrete B Carpet C Tan Diamond BLEND · 192 × 192', 'long');
      const original = [select.hidden, name.hidden, panel.style.width];
      select.add(option);
      select.hidden = false;
      name.hidden = true;
      try {
        return [300, 250].map(width => {
          panel.style.width = width + 'px';
          const box = panel.querySelector('#groundBox'), rect = box.getBoundingClientRect();
          const cut = [...box.querySelectorAll('button, input, select')].filter(e => {
            const r = e.getBoundingClientRect();
            return r.width && (r.left < rect.left - 1 || r.right > rect.right + 1);
          }).map(e => e.id || e.textContent);
          return { width, cut, over: box.scrollWidth - box.clientWidth, select: select.clientWidth };
        });
      } finally {
        option.remove();
        [select.hidden, name.hidden, panel.style.width] = original;
      }
    }""")
    for row in widths:
        assert row['select'] and not row['cut'] and row['over'] <= 1, row


def check_page(p, errors):
    p.evaluate("localStorage.removeItem('workshop.groundLook')")
    # Centre the patch on a flat area of the loaded map, clear of the right hand inspector.
    x, y, z = p.evaluate("viewer.data.tileGrid.origin")
    x, y = x + 12 * 96, y + 18 * 96
    from_above(p, [x, y, z])
    before = made_ids(p, 'ground')
    build_menu(p, 'patch')
    drag(p, ground_point(p, [x - 360, y - 360, z]), ground_point(p, [x + 360, y + 360, z]))
    p.wait_for_function("n => viewer.wallState(viewer.gizmo.active)?.generated?.kind === 'ground' && !n.includes(viewer.gizmo.active)",
                        arg=before, timeout=30000)
    plain, = made_ids(p, 'ground', before)
    choose(p, plain, 'ground')
    p.locator(".lookpicker input[type=search]").first.fill('GroundForest paint')
    p.wait_for_function("()=>document.querySelectorAll('.lookpicker .lookcard').length >= 1")
    donor = next(c for c in cards(p) if 'GroundForest.Materials.GroundForest_Dirt' in c['key'])
    assert 'GroundForest.Materials.GroundForest_Dirt' in donor['key'], donor
    actor = remade(p, plain, lambda: card(p, donor['key']).click(), kind='ground')
    assert generated(p, actor)['version'] == 2
    p.locator('#paintFold > summary').click()
    p.wait_for_selector('#paintTools')
    p.locator('#paintMode [data-mode=smooth]').click()
    assert p.locator('#paintSmoothHelp').is_visible()
    check_brush_widths(p)
    p.locator('#paintMode [data-mode=paint]').click()
    assert p.locator('#paintSmoothHelp').is_hidden()
    p.evaluate("viewer.setSnapMode('off')")
    p.locator('#paintSize').fill('143.25')
    p.locator('#paintSize').press('Enter')
    p.locator('#paintStrength').fill('85')
    p.locator('#paintStrength').press('Enter')
    a, b = [ground_point(p, [x + dx, y + dy, z + 5]) for dx, dy in ((-180, -145), (140, 160))]

    def count(n):
        p.wait_for_function("""([id,n])=>{const s=viewer.wallState(id);
            return (s.surfacePaint?.surfaces[0].strokes.length ?? 0)===n
                && viewer.roots.get(id).userData.parts[0].geometry.attributes.position.count > (n ? 20 : 0)}""", arg=[actor, n])

    def last():
        return p.evaluate("id => viewer.wallState(id).surfacePaint.surfaces[0].strokes.at(-1)", actor)

    drag(p, a, b)
    count(1)
    stroke = last()
    assert stroke['layer'] == 'earth' and stroke['size'] == [143.25] * 2 and stroke['strength'] == 0.85, stroke
    assert generated(p, actor)['version'] == 5 and len(stroke['paths'][0]) > 2
    p.keyboard.press('Control+z')
    count(0)
    assert generated(p, actor)['version'] == 2
    p.keyboard.press('Control+y')
    count(1)
    assert last() == stroke
    p.mouse.move(*a)
    p.mouse.down()
    p.mouse.move(*b, steps=5)
    p.keyboard.press('Escape')
    p.mouse.up()
    count(1)
    p.locator('#paintMode [data-mode=erase]').click()
    p.mouse.click(*a)
    count(2)
    assert last()['op'] == 'erase'
    p.locator('#paintReset').click()
    count(0)
    p.wait_for_function('id => viewer.roots.get(id).userData.parts[0].geometry.attributes.position.count === 20', arg=actor)
    p.locator('#paintDone').click()
    assert not errors, errors
    return dict(actor=actor, points=len(stroke['paths'][0]))
