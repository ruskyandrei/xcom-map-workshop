### EXP-120's posts project: an L, a T and a crossing of made walls on URB_Bar

A test project for the game check of the posts at made walls' joints (the holding floors plan, Part D).

- [exp120_posts_project.py](../../tools/editor/examples/exp120_posts_project.py) (new), made as EXP-120's
  [exp120_project.py](../../tools/editor/examples/exp120_project.py) is: free-form made walls in the office park's
  outside wall look (Wall ExtCROWN 256B, from URB_IndustrialOffice), 24 thick, on the Bar's parking lot away from
  EXP-120's room. An L (two walls mitred at a corner, a doorway clear of the post) and a T (a stem stopping against a
  wall's middle), each two storeys of separate walls, and a crossing of two walls each two storeys tall. It saves the
  project in the store given and, with `--build`, builds it; it prints each wall's end styles and posts as the
  compiler gives them.
- **Checked:** compiled with no errors (one note: the L's doorway has no door) and quick-built into a scratch lab
  folder: every wall has posts (the L's 20 along each mitred end, the T's stem 8 past the through wall's face and the
  through wall 32 round the stem, the crossing's 32 round each other); the Build counted one post fragment in each
  one-storey wall and two in each two-storey one. Not staged or played.
