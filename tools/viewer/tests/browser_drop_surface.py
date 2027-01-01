"""Align to Floor or Ceiling on the Bar and in the prefab builder (browser_smoke.py --only drop-surface)."""
from browser_common import open_viewer, set_snap
from browser_walls import key, mesh_ready


# A ramp well above the map, and two blocks over it. The lower block straddles the ramp. Its corners
# are all over empty space and its high-X edge meets the slope first, at 154.5 / 3 = 51.5 above the foot.
# The other block overlaps it in plan and must follow it down, even if picked first.
PIECES = """async () => {
  const { Matrix4 } = await import('three'), { movedMatrix } = await import('/gizmo.js');
  const look = viewer.plainLook('ground');
  const { sources: [source] } = await viewer.libraryTemplate({package: look.package, actor: look.actor});
  const piece = (shape, x1, y1, height, at) => ({
    source, matrix: movedMatrix(source, at, [0, 0, 0]),
    state: { generated: {kind: 'ground', version: 3, ground: {shape, x0: 0, x1, y0: 0, y1, height}} }
  });
  const entries = [piece('ramp', 288, 96, 96, [0, 0, 4096]),
                   piece('block', 96, 192, 64, [58.5, -48, 4296]),
                   piece('block', 96, 96, 64, [105, 0, 4412])];
  await viewer.pasteSnapshot({entries, pivotIndex: 0}, new Matrix4());
  return viewer.gizmo.picks().ids;
}"""


def drop_on_ramp(page):
    ids = page.evaluate(PIECES)
    ramp, lower, upper = ids
    for piece in ids:
        mesh_ready(page, piece)
    # A block touching the underside of another can leave it for the floor.
    # The same block still stops on a repeated ceiling command.
    page.evaluate('id => viewer.select(id)', lower)
    set_snap(page, 'off')
    page.locator('#alignSurface').click()
    page.locator('#alignCeiling').click()
    assert not page.evaluate("viewer.dropToSurface('ceiling').moved")
    down = page.evaluate('viewer.dropToSurface()')
    assert abs(down['distance'] - 200.5) < 0.001, down
    key(page, 'Control+z')
    key(page, 'Control+z')
    set_snap(page, 'tile')
    page.evaluate('ids => viewer.gizmo.setSelection(ids)', [upper, lower])
    key(page, 'Control+g')
    page.evaluate('id => viewer.select(id)', upper)
    assert sorted(page.evaluate('viewer.gizmo.selection().map(r => r.userData.source.id)')) == sorted([lower, upper])

    def matrices():
        return page.evaluate('ids => ids.map(id => viewer.roots.get(id).matrix.toArray())', ids)

    before = matrices()
    depth = page.evaluate('viewer.gizmo.undoDepth()')
    page.locator('#posZ').press('End')
    assert matrices() == before
    key(page, 'End')
    after = matrices()
    assert after[0] == before[0], ramp
    for a, b in zip(before[1:], after[1:]):
        # Only the vertical translation changes, by the same fractional distance despite tile snap.
        assert a[:13] == b[:13] and a[14:] == b[14:], (a, b)
        assert abs(a[13] - b[13] - 148.5) < 0.001, (a, b)
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    assert not page.evaluate('viewer.dropToSurface().moved')
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    key(page, 'Control+z')
    assert matrices() == before
    key(page, 'Control+y')
    assert matrices() == after
    key(page, 'Control+z')
    button = page.locator('#alignSurface')
    menu = page.locator('#alignMenu')
    button.click()
    page.keyboard.press('Shift+Tab')
    assert menu.is_hidden() and page.evaluate('document.activeElement.id') == 'alignGrid'
    button.click()
    page.keyboard.press('Tab')
    page.keyboard.press('Tab')
    assert page.evaluate('document.activeElement.id') == 'alignCeiling'
    tip = page.locator('#controlTip').bounding_box()
    box = menu.bounding_box()
    assert tip and (tip['y'] + tip['height'] <= box['y'] or tip['y'] >= box['y'] + box['height']), (tip, box)
    page.locator('#alignFloor').click()
    assert menu.is_hidden()
    assert matrices() == after
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    key(page, 'Control+z')

    # There is nothing above the group. Its own meshes cannot catch each other.
    button.click()
    page.locator('#alignCeiling').click()
    assert menu.is_hidden() and matrices() == before
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth
    assert 'No visible surface above' in page.evaluate("viewer.dropToSurface('ceiling').message")

    # Raise the ramp instead. Its slope meets the lower block's edge at exactly the same gap.
    page.evaluate('id => viewer.select(id)', ramp)
    button.press('Enter')
    assert page.evaluate('document.activeElement.id') == 'alignFloor'
    page.keyboard.press('ArrowDown')
    assert page.evaluate('document.activeElement.id') == 'alignCeiling'
    page.keyboard.press('Escape')
    assert menu.is_hidden() and page.evaluate('document.activeElement.id') == 'alignSurface'
    assert page.evaluate('viewer.gizmo.active') == ramp and matrices() == before
    button.press('ArrowUp')
    page.keyboard.press('Enter')
    raised = matrices()
    assert menu.is_hidden() and raised[1:] == before[1:]
    a, b = before[0], raised[0]
    assert a[:13] == b[:13] and a[14:] == b[14:] and abs(b[13] - a[13] - 148.5) < 0.001, (a, b)
    assert not page.evaluate("viewer.dropToSurface('ceiling').moved")
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth + 1
    key(page, 'Control+z')
    assert matrices() == before
    key(page, 'Control+y')
    assert matrices() == raised
    key(page, 'Control+z')

    # A hidden or cut-away piece is not a ceiling.
    empty = page.evaluate("""async ([lower, upper]) => {
      const { Plane, Vector3 } = await import('three');
      const low = viewer.roots.get(lower), high = viewer.roots.get(upper);
      low.userData.clippingPlanes = [new Plane(new Vector3(1, 0, 0), -300)];
      high.visible = false;
      const result = viewer.dropToSurface('ceiling');
      delete low.userData.clippingPlanes;
      high.visible = true;
      return result;
    }""", [lower, upper])
    assert not empty['moved'] and empty['distance'] == 0 and matrices() == before, empty
    assert page.evaluate('viewer.gizmo.undoDepth()') == depth
    page.evaluate('id => viewer.select(id)', upper)

    # Ground blocks have open bottoms. With the ramp cut at x=120, the next contact
    # is the opposite side at x=58.5, 19.5 units up the slope.
    clipped = page.evaluate("""async id => {
      const { Plane, Vector3 } = await import('three');
      const root = viewer.roots.get(id);
      root.userData.clippingPlanes = [new Plane(new Vector3(-1, 0, 0), 120)];
      return viewer.dropToSurface();
    }""", ramp)
    assert abs(clipped['distance'] - 180.5) < 0.001, clipped
    key(page, 'Control+z')
    # Slide the ramp under a long side. Now that edge meets the cut itself at height 40.
    at_cut = page.evaluate("""async id => {
      const { Plane, Vector3 } = await import('three');
      const root = viewer.roots.get(id);
      root.matrix.elements[14] -= 96;
      root.matrixWorldNeedsUpdate = true;
      root.userData.clippingPlanes = [new Plane(new Vector3(-1, 0, 0), 120)];
      return viewer.dropToSurface();
    }""", ramp)
    assert abs(at_cut['distance'] - 160) < 0.001, at_cut
    key(page, 'Control+z')
    page.evaluate("""id => {
      const root = viewer.roots.get(id);
      root.matrix.elements[14] += 96;
      root.matrixWorldNeedsUpdate = true;
    }""", ramp)
    # Hide the entire ramp in the builder and only the grid and the selection remain.
    if page.evaluate('viewer.builderMode'):
        empty = page.evaluate("""id => {
          viewer.roots.get(id).visible = false;
          return viewer.dropToSurface();
        }""", ramp)
        assert not empty['moved'] and empty['distance'] == 0, empty
        assert matrices() == before
        assert page.evaluate('viewer.gizmo.undoDepth()') == depth


def check_drop_surface(ctx):
    for url in (ctx.page.url, ctx.page.url.split('?')[0] + '?prefab=new'):
        errors = []
        page = open_viewer(ctx.browser, url, errors)
        try:
            drop_on_ramp(page)
            assert not errors, errors
        finally:
            page.close()
