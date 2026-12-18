### The game's candidate bases and meshes audited for the asset library

The asset library plan's L0 audits, read over the install's 152 Firaxis packages by a new research tool,
[audit_bases.py](../../tools/upk/audit_bases.py), which reads through the shipped readers (the viewer's package,
the materials' resource and permutation, the mesh, collision and lighting records, the shader cache and its slice):

- **A1:** each candidate master's compiled shader maps by permutation and the vertex factories they cover. One
  factory, `FLocalVertexFactory`, draws plain and fracturing meshes; the game's maps put masters without the
  fracturing usage flag on fracturing pieces. Instances with and without a permutation of their own, their uses on
  placed plain and fracturing sections, and the instances best to copy (F-430).
- **The plan's table on record,** with the survey of its 2.1 over the whole install; several of the table's counts
  corrected (F-431).
- **A3:** the control's recipe and one instance of each other base: what an instance saves, its parent chain, what it
  overrides, the GUID lists (zero, the parent's count) and the expression GUIDs (the master's) (F-432).
- **A4:** textures by role. The game's packed masks are sRGB where the proof writes its own linear; normals are
  `TC_Normalmap`, `WorldNormalMap`, UnpackMin -1 (F-433, open for the writer).
- **A7:** what each master's program reads for each output, which controls stay parameters, what is folded in (every
  cut-out's threshold), and where the page's slice falls back (F-434).
- **A8:** every distinct mesh (6,504) and every base map's placed meshes, by size; the largest mesh is 33,516
  triangles, a map's placed triangles up to 1.3 million (F-435).

The numbers are in [asset-library-bases-2026-12-18.json](../../research/evidence/asset-library-bases-2026-12-18.json),
[asset-library-meshes-2026-12-18.json](../../research/evidence/asset-library-meshes-2026-12-18.json) and their
[summary](../../research/evidence/asset-library-l0-audits-2026-12-18.md) (names, counts and sizes, no GUID or other
bytes of the game's files), the findings in the [register](../../research/findings-register.md), with a line on
F-387. The [support table](../../research/evidence/asset-library-support.md) starts: install, base, permutation and
kind of mesh, played, failed, measured or untested, EXP-146's one played case in it.

- Checked by [test_audit_bases.py](../../tools/upk/tests/test_audit_bases.py) (what feeds each output of a made-up
  program, the survey's counts and the copy candidates' order on made-up records, the mesh census, an instance's
  parameters read from a made-up package), and by the run itself: no package failed to read, and the other three game
  copies hold the same packages.
- Known gaps: plain Enemy Within not read; the plan's three-map survey could not be repeated as such (it names no
  maps); the placed-triangle count's rule differs from F-388's unrecorded one.
- Agent use: no agent behaviour changes. The tool is research, not shipped; its findings decide what the model and
  material work will offer agents and users.
