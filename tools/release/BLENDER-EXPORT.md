# Models from Blender

XCOM Map Workshop places models made outside the game: a self-contained glTF binary (`.glb`), or a `.gltf` with its
files. Blender's own glTF exporter writes one; this folder's `tools/blender/export_for_workshop.py` writes one the way
the editor reads it best, without changing your scene.

## Before you export

- **Bake procedural materials to pictures.** The game draws a model with pictures only: a colour, a normal map, a
  roughness and metal picture and a glow picture. A material built from noise, gradients or mixes must be baked to
  image textures first (Cycles: Bake each input to an image, then plug the images into the material). The script names
  every material that isn't, and stops.
- **Put the model's base at the world origin.** Place the point you want to sit on the ground at Blender's
  (0, 0, 0). The editor imports all the selected parts together. Their offsets from the world origin stay in
  the file even when you move an individual object's origin. You can also adjust the model's pivot in the editor.
- **Name its collision, if you want to give it.** An object named `UBX_<part>_01` is a box and `UCX_<part>_01` a convex
  hull for the object named `<part>`; they are never drawn. Without any, the editor fills the model with boxes of 24
  units (12 or 48 can be chosen on the asset).
- **Levels of detail**: objects named `<name>_LOD0`, `<name>_LOD1` are read as levels; the finest is built.

## Running it

In Blender's Object Mode, select the model's objects and its collision objects, open the script in the Scripting workspace's
Text editor and press Run Script: it writes `<your .blend's name>.glb` beside the `.blend`. From a command line:

    blender <scene.blend> --background --python <editor folder>\tools\blender\export_for_workshop.py -- --out <model.glb>

Options after the `--`:

- `--out <model.glb>`: where to write it.
- `--lightmap-uv`: add a second texture coordinate set laid out for the lightmap on each mesh that has only one. The
  editor uses it before laying its own.
- `--rest-pose`: a rigged mesh in its rest pose (otherwise the pose it stands in). The armature itself is not written:
  the model is static.
- `--force`: write it even with procedural materials (their surfaces lose those inputs).

It exports from a temporary copy of the selection (modifiers applied, triangulated, tangents and normals written,
pictures inside the file) and deletes the copy afterwards: your objects, their modifiers and the selection stay as
they were.

## Then

Import the `.glb` with **Open → Assets → Import…** in the editor, or `mapmaker asset import <model.glb>` in a map maker's workspace.
The import says what it found: the model's size in tiles, its slots and what each is drawn with, its collision, its
levels of detail and how its lightmap is laid out.
