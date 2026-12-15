"""Headers, previews, drawing and view checks for browser_smoke.py."""
from urllib.parse import quote, urlsplit, urlunsplit

from browser_common import CAMERA, check_option, choose, open_viewer, settled, skip, value
from browser_lights import check_dense_lighting
from browser_prefabs import answer_prepare


def check_tile_grid(page):
    """The tile grid shows only around the selection or the piece being placed, with its tiles filled."""
    # Escape clears the selection, with the inspector and the grid (the pointer on the view, not in a field).
    page.evaluate('document.activeElement && document.activeElement.blur()')
    if not page.evaluate('viewer.gizmo.active'):
        page.evaluate("""viewer.select([...viewer.roots.keys()][0])""")
    assert page.evaluate('viewer.gizmo.active')
    page.keyboard.press('Escape')
    assert page.evaluate('viewer.gizmo.active') is None and page.locator('#inspector').is_hidden()
    assert page.evaluate('viewer.tileGrid()') is None and page.locator('#tileNote').is_hidden()
    # A visible piece of the play area, inside the map's tile grid.
    piece = page.evaluate("""() => {
      const g=viewer.data.tileGrid;
      const found=[...viewer.roots.entries()].find(([,r])=>r.visible && ['XComLevelActor','StaticMeshActor'].includes(r.userData.source.actorClass)
        && r.userData.source.sceneryRole==='interior' && r.userData.source.location.every((v,k)=>k>1 || (v>g.origin[k]+200 && v<g.origin[k]+g.dimensions[k]*g.size[k]-200)));
      return found && found[0];
    }""")
    assert piece
    page.evaluate(f'viewer.select({piece!r})')
    info = page.evaluate('viewer.tileGrid()')
    assert info and len(info['tiles']) > 0 and info['level'] >= 0, info
    assert page.locator('#tileNote').is_visible() and 'level' in page.locator('#tileNote').inner_text()
    # It follows the selection (with its linked pieces): moved a tile along x, its tiles move with it.
    before = sorted(tuple(map(int, t.split(','))) for t in info['tiles'])
    shift = "dx => viewer.gizmo.selection().forEach(r => { r.matrix.elements[12] += dx; r.matrixWorldNeedsUpdate = true; })"
    page.evaluate(f'({shift})(96)')
    after = sorted(tuple(map(int, t.split(','))) for t in page.evaluate('viewer.tileGrid()')['tiles'])
    page.evaluate(f'({shift})(-96)')
    assert after == sorted((x + 1, y) for x, y in before), (before, after)
    # Off, there is none.
    check_option(page, 'grid', False)
    assert page.evaluate('viewer.tileGrid()') is None and page.locator('#tileNote').is_hidden()
    check_option(page, 'grid', True)
    assert page.evaluate('viewer.tileGrid()')
    page.evaluate('viewer.select(null)')


def check_tile_footprints(page):
    """Which tiles a turned box covers, and floating above a saved floor."""
    assert page.evaluate("""async () => {
      const T=await import('/vendor/three/three.module.js');
      const {footprintOf,tileGridAround}=await import('/view_layout.js');
      const scene={tileGrid:{origin:[0,0,0],dimensions:[10,10,3],size:[96,96,64]},tactical:{floorTiles:[]}};
      for(let x=0;x<10;x++)for(let y=0;y<10;y++)scene.tactical.floorTiles.push({tile:[x,y,0],location:[x*96+48,y*96+48,0],normal:[0,0,1],actor:'ground'});
      const box=(w,d,h,x,y,z,yaw=0)=>{const m=new T.Mesh(new T.BoxGeometry(w,h,d).translate(0,h/2,0));
        m.position.set(x,z,y);m.rotation.y=yaw;m.updateMatrixWorld(true);return m;};
      const keys=(f,k='tiles')=>[...f[k]].sort().join(' ');
      // 90 x 90 on a tile centre: one tile; on a tile corner: four. Reaching 1 unit over an edge doesn't count, 5 units
      // is at the edge, and 30 (more than a quarter tile) covers the tile.
      let ok=keys(footprintOf([box(90,90,50,240,240,0)],scene))==='2,2';
      ok &&= footprintOf([box(90,90,50,192,192,0)],scene).tiles.size===4;
      let f=footprintOf([box(96,96,50,241,240,0)],scene);ok &&= keys(f)==='2,2' && f.edges.size===0;
      f=footprintOf([box(96,96,50,245,240,0)],scene);ok &&= keys(f)==='2,2' && keys(f,'edges')==='3,2';
      f=footprintOf([box(96,96,50,270,240,0)],scene);ok &&= keys(f)==='2,2 3,2' && f.edges.size===0;
      // Turned 45 degrees, a 90-unit box on a tile centre reaches 15.6 units into its four edge neighbours.
      f=footprintOf([box(90,90,50,240,240,0,Math.PI/4)],scene);ok &&= f.tiles.size===1 && f.edges.size===4;
      // A round piece (a cylinder of radius 58) on a tile centre reaches 10 units into the four edge neighbours, not
      // the corner ones: its bounding box would have reached all eight.
      const round=new T.Mesh(new T.CylinderGeometry(58,58,50,48).translate(0,25,0));round.position.set(240,0,240);round.updateMatrixWorld(true);
      f=footprintOf([round],scene);ok &&= keys(f)==='2,2' && keys(f,'edges')==='1,2 2,1 2,3 3,2';
      // On the floor it is amber; lifted 64 units it floats.
      const ground=tileGridAround(footprintOf([box(90,90,50,240,240,0)],scene),scene);
      const lifted=tileGridAround(footprintOf([box(90,90,50,240,240,64)],scene),scene);
      ok &&= !ground.userData.floating && ground.userData.gap===0 && lifted.userData.floating && lifted.userData.gap===64;
      // Off the map's grid there is no footprint.
      ok &&= footprintOf([box(90,90,50,-500,-500,0)],scene)===null;
      return ok;
    }""")


def check_skins(ctx):
    """Skinned meshes (export 7) posed by their own skeletons, copies with skeletons of their own; a door and a prop
    pictured alone."""
    page = ctx.page
    skin=page.evaluate("""async () => {
      const T=await import('/vendor/three/three.module.js');
      const rigs=[];let error=0;
      viewer.world.updateMatrixWorld(true);
      for (const root of viewer.roots.values()) root.traverse(part=>{
        if (!part.isSkinnedMesh) return;
        part.skeleton.update();rigs.push(part);
        const position=part.geometry.attributes.position;
        for (let i=0;i<Math.min(12,position.count);i++) {
          const original=new T.Vector3().fromBufferAttribute(position,i);
          const posed=part.applyBoneTransform(i,original.clone());
          error=Math.max(error,original.distanceTo(posed));
        }
      });
      const copies=rigs.filter(r=>r.geometry===rigs[0].geometry && r!==rigs[0]);
      return {rigs:rigs.length,error,independent:copies.every(r=>r.skeleton!==rigs[0].skeleton && r.skeleton.bones[0]!==rigs[0].skeleton.bones[0])};
    }""")
    expected=page.evaluate("viewer.data.objects.filter(o=>viewer.data.meshes[o.mesh].kind==='skeletal').length")
    assert skin['rigs'] >= expected,skin
    if ctx.is_bar and page.evaluate('viewer.data.scope === "map"'): assert skin['rigs'] >= 21,skin
    assert skin['error'] < 0.02,skin
    assert skin['independent'],skin
    for actor_class,label in [('XComInteractiveLevelActor','door'),('KAsset','prop')]:
        if not page.evaluate('cls=>[...viewer.roots.values()].some(r=>r.userData.source.actorClass===cls)',actor_class):
            skip('skins', f'the map has no {label} ({actor_class}) to picture')
            continue
        page.evaluate("""cls=>{
          window.detailVisibility=[...viewer.roots.values()].map(r=>[r,r.visible]);
          const root=[...viewer.roots.values()].find(r=>r.userData.source.actorClass===cls);
          for (const r of viewer.roots.values()) r.visible=r===root;
          viewer.select(root.userData.source.id);viewer.frame(root);
        }""",actor_class)
        settled(page, CAMERA)
        page.screenshot(path=str(ctx.shot(label)))
        page.evaluate('for (const [root,visible] of detailVisibility) root.visible=visible; viewer.frame();')


# the header's parts: how far it overflows, the Project and Map buttons' widths, the edit summary
HEADER_PARTS = """() => { const h = document.querySelector('header'), chip = document.getElementById('editCount');
  const width = id => document.getElementById(id).getBoundingClientRect().width;
  return { over: h.scrollWidth - h.clientWidth, project: width('projectButton'), map: width('mapButton'),
           chip: chip.hidden ? null : { text: chip.textContent, title: chip.title, cut: chip.scrollWidth > chip.clientWidth,
                                        ellipsis: getComputedStyle(chip).textOverflow === 'ellipsis' } }; }"""


def check_narrow_header(browser, url):
    """In a window 1024 wide, a long edit summary (a clear's: pieces deleted, lights, landing zones, buildings, spawn
    points) is cut with an ellipsis and whole in its title, the Project and Map buttons keep their widths, and nothing
    is pushed out of the header. A page of its own; nothing is saved."""
    errors = []
    page = open_viewer(browser, url, errors)
    answer_prepare(page)
    if not page.evaluate("viewer.data.scope === 'map' && !viewer.data.preview && viewer.data.exporterVersion >= 22 && !viewer.project()"):
        return skip('header', 'the narrow header\'s long summary needs a map of export 22 or later to clear, with no project open', page)
    page.set_viewport_size(dict(width=1024, height=768))
    rest = page.evaluate(HEADER_PARTS)
    assert rest['over'] <= 0 and rest['chip'] is None, rest
    page.evaluate('viewer.clearMap(null)')
    page.wait_for_function('viewer.changes().total > 0')
    long = page.evaluate(HEADER_PARTS)
    assert long['chip'] and long['chip']['cut'] and long['chip']['ellipsis'] and long['chip']['title'] == long['chip']['text'], long
    assert long['over'] <= 0 and long['project'] == rest['project'] and long['map'] == rest['map'], (rest, long)
    page.close()
    assert not errors, errors
    return dict(rest=rest, long=long)


def check_header(ctx):
    """The header's Selected, framing a piece it picks (the button is off with nothing selected, as a check before it
    may leave things), and Frame, and View options' grid. The selection it found is put back. Then, on a page of its
    own, the header 1024 wide with a long edit summary (check_narrow_header)."""
    page = ctx.page
    held = page.evaluate('viewer.gizmo.active')
    piece = page.evaluate("""[...viewer.roots.values()].find(r => r.visible && !r.userData.deleted && !r.userData.source.hidden
      && !r.userData.source.environment)?.userData.source.id ?? null""")
    assert piece, 'no piece drawn to select'
    page.evaluate('id => viewer.select(id)', piece)
    page.locator("#selected").click()
    assert page.evaluate("""async id => { const T = await import('/vendor/three/three.module.js');
      return new T.Box3().setFromObject(viewer.roots.get(id)).expandByScalar(2).containsPoint(viewer.controls.target); }""", piece)
    page.locator("#frame").click()
    check_option(page,'grid',False)
    check_option(page,'grid',True)
    page.evaluate('id => viewer.select(id)', held)
    narrow = check_narrow_header(ctx.browser, page.url)
    return dict(narrow=narrow) if narrow else None


def check_dense(ctx):
    """Lights past 128 reach the GPU (check_dense_lighting), and the light grid packs 300 lights in one cell, with the
    area lights filtered out on request."""
    check_dense_lighting(ctx.browser, ctx.args.url)
    assert ctx.page.evaluate("""async () => {
      const {buildLightGrid,packLightGrid}=await import('/light_grid.js');
      const lights=Array.from({length:300},(_,i)=>({location:[-30,20,0],radius:128,role:i%2?'area':'static'}));
      const grid=buildLightGrid(lights), packed=packLightGrid(grid), filtered=packLightGrid(grid,l=>l.role!=='area');
      return grid.deepest===300 && packed.deepest===300 && filtered.deepest===150
        && grid.lists.every((list,c)=>list.every((id,n)=>packed.indices[packed.cells[c*4]+n]===id));
    }""")


def check_tile_grid_view(ctx):
    """check_tile_grid, then Interior chosen and framed (as the tile footprints are looked at)."""
    check_tile_grid(ctx.page)
    choose(ctx.page,'scenery','interior');ctx.page.locator('#frame').click()


def check_wire(ctx):
    """View options' Wire draws every piece as wire, on the floors cut too, and off again."""
    page = ctx.page
    check_option(page,'wire',True)
    if page.evaluate('viewer.data.buildings.length > 0'):
        choose(page,'floor','1');choose(page,'floor','all')
    assert page.evaluate("""() => [...viewer.roots.values()].every(root=>{
      let ok=true;root.traverse(p=>{if(p.isMesh && p.userData.baseMaterial)ok &&= p.material.wireframe;});return ok;
    })""")
    check_option(page,'wire',False)


def check_footprints(ctx):
    """check_tile_footprints in Interior, which cuts at the sides and by the height, but draws a piece reaching into the
    area whole (by the height only); Full again after."""
    page = ctx.page
    check_tile_footprints(page)
    if value(page,'scenery') != 'interior': choose(page,'scenery','interior')
    assert page.evaluate("[...viewer.roots.values()].filter(r=>r.visible).every(r=>r.userData.clippingPlanes.length>=(r.userData.interiorWhole?2:6))")
    choose(page,'scenery','full')


def check_previews(ctx):
    """The map's patch previews (no menu: they open by address, ?scene=preview-<n>.json): copies and the six spawns
    drawn, patch_bar's inherited records and lights, the hidden pieces staying hidden on every floor; each pictured.
    It leaves the map, so it comes last."""
    page = ctx.page
    previews=[]
    assert page.locator('#scene').count() == 0 and page.locator('#building').count() == 0
    # the export's previews (export 37 lists them nowhere): preview-0.json, preview-1.json, ... while the server has
    # them, asked outside the page (no console error for the first one missing)
    folder = urlunsplit((*urlsplit(page.url)[:2], f"/cache/{quote(page.evaluate('viewer.mapId'))}/", '', ''))
    options = []
    while page.request.head(f'{folder}preview-{len(options)}.json').ok: options.append(f'preview-{len(options)}.json')
    if not options: return skip('previews', 'the map\'s export has no patch previews (an export with --spec makes them)', whole=True)
    for option in options:
        url=urlsplit(page.url)
        query='&'.join(p for p in url.query.split('&') if p and not p.startswith(('scene=','project=')))
        page.goto(urlunsplit((url.scheme,url.netloc,url.path,f'{query}&scene={option}'.lstrip('&'),'')),wait_until='load')
        page.wait_for_function("window.viewer && viewer.data.preview && document.querySelector('#loading').hidden",timeout=120000)
        assert page.locator('#previewChip').is_visible()
        assert page.evaluate("[...viewer.roots.values()].some(r=>r.userData.source.provenance?.type==='copy')")
        assert page.evaluate("[...viewer.roots.values()].filter(r=>r.userData.source.provenance?.type==='spawn').length") == 6
        if page.evaluate('viewer.data.exporterVersion >= 7'):
            assert page.evaluate('viewer.data.preview.notes.length') == 0
            if option=='preview-0.json':
                assert page.evaluate("viewer.data.inheritedPatches[0].name")=='patch_bar'
                assert page.evaluate('viewer.data.inheritedPatches[0].components')==17
                assert page.evaluate("viewer.data.inheritedPatches[0].records.filter(r=>r.actorClass==='XComRebuildWorldDataVolume').length")==8
                assert page.evaluate("[...viewer.roots.values()].filter(r=>r.userData.source.layer==='inherited' && r.visible).length")==0
                assert page.locator('#hideHelpers').is_checked()   # hidden by default
                check_option(page,'hideHelpers',False)
                # EXP-07 explicitly hides XComLevelActor_44 by short name;
                # that also removes the inherited actor with that name.
                assert page.evaluate("[...viewer.roots.values()].filter(r=>r.userData.source.layer==='inherited' && r.visible).length")==16
                check_option(page,'hideHelpers',True)
            else:assert page.evaluate('viewer.data.inheritedPatches?.length || 0')==0
        if page.evaluate('viewer.data.exporterVersion >= 9'):
            lights=page.evaluate("viewer.data.lights.map(l=>[l.layer,l.enabled])")
            if option=='preview-0.json':
                assert sum(1 for layer,_ in lights if layer=='inherited')==3, lights
            else:
                # The blank layout's hider takes the map's lights; its own sun object lights the map.
                assert any(layer=='patch' and on for layer,on in lights), lights
                assert not any(layer=='base' and on for layer,on in page.evaluate(
                    "viewer.data.lights.filter(l=>l.kind==='directional'||l.kind==='sky').map(l=>[l.layer,l.enabled])"))
        hidden=page.evaluate("[...viewer.roots.values()].filter(r=>r.userData.source.hiddenBy != null).length")
        assert hidden>0
        choose(page,'floor','1')
        assert page.evaluate("[...viewer.roots.values()].filter(r=>r.userData.source.hiddenBy != null && r.visible).length") == 0
        choose(page,'floor','all')
        assert page.evaluate("[...viewer.roots.values()].filter(r=>r.userData.source.hiddenBy != null && r.visible).length") == 0
        page.wait_for_timeout(300)      # (a frame drawn for the picture)
        page.screenshot(path=str(ctx.shot(option.removesuffix('.json'))))
        previews.append(page.evaluate("({name:viewer.data.name,pieces:[...viewer.roots.values()].filter(r=>r.visible).length,notes:viewer.data.preview.notes.length})"))
    ctx.report['previews']=previews
