# Offline stacked sprites for any game

**Direction accepted, production plan under exploration · 2026-12-26.** This replaces the November
proposal and its single-scene review scope. The [two-clip proof](stacked-sprite-proof.md)
is the scope of [experimental PR #181](https://github.com/coghex/moskophoros/pull/181).
See the [command contract](design.md#experimental-volume-command) for that
revision. The nine review units below describe further production work.
The [current design](design.md) and
[vision](vision.md) continue to govern the directional renderer.

An artist supplies a model and a recipe. Moskophoros would bake each pose
once into a grid of material numbers and surface directions. A game can
then turn the camera and move its lights freely, without Blender, the
source rig or a voxelizer at runtime. A second game must be able to do
this using the published format and its own art.

Design state: `exploring`

Status legend: `[ ]` unprocessed · `[#N]` linked to issue N · `[no-issue]` reviewed and deliberately not tracked separately · `[deferred]` blocked on a concrete precondition

## Processing status

- [ ] EPIC. Bake reusable, relightable sprite volumes offline
- [ ] STACK-1. Define addressed volumes and grid fitting
- [ ] STACK-2. Round-trip material and normal atlases
- [ ] STACK-3. Prove surface selection on synthetic geometry
- [ ] STACK-4. Validate geometry query records
- [ ] STACK-5. Capture binary glTF poses
- [ ] STACK-6. Capture native poses
- [ ] STACK-7. Capture attached geometry and events
- [ ] STACK-8. Publish portable stacks and replay
- [ ] STACK-9. Prove the two reference animations

## Epic contract

- **Goal:** One reproducible command converts selected poses to portable horizontal slices. A consumer can recover every cell, pose time, pivot, material and marker without importing Moskophoros or knowing another game's file layout.
- **Done when:** An independent reader reconstructs the volumes, the current reference assets pass the comparison below, the owner accepts playback and lighting, and another project can follow the published example. Notify Widdershins when the agreed release is usable. Adoption is a separate game change.
- **Users and operators:** Artists preparing assets, build scripts regenerating them and developers writing loaders.
- **Arc label:** None proposed.

## Decisions

### D-1. Moskophoros owns voxelization

Owner, 2026-12-26. Move the reusable functionality into Moskophoros for any
game. Widdershins calls it, packages the results and renders them. Inform
Widdershins once the tool is available. This authorizes the direction. The
interface and rollout below are proposals unless separately approved.

### D-2. Model inputs

Owner, 2026-12-26. Support both binary glTF and explicitly selected,
self-contained Blender sources for offline stacks. Keep directional exports
unchanged. Declare each attachment library separately.

### D-3. Show the acolyte before contacting the consumer

Owner, 2026-12-26. Prove the walk and equipped shovel swing first. Aim for
byte identity with the current assets. Show any proposed improvement to the
owner for judgment. No Widdershins discussion before presenting this proof.
The first release must demonstrate both clips before the consumer handoff.

### D-4. Blender geometry queries

Owner, 2026-12-26. Permit Blender's bundled `mathutils` inside the existing
worker for stacked geometry queries and transforms. Keep NumPy on the host.

### D-5. Merge the experiment after independent review

Owner, 2026-12-26. The existing `mosk-guide` Fable session reviews the
implementation. The manager may merge PR #181 once that session approves
the exact revision and required checks pass. This supersedes the earlier
stop at a draft. The experiment leaves production rollout and consumer
integration separate.

### D-6. Reserve the stable format

Owner, 2026-12-26. Use `moskophoros.stacked/0` for the experiment.
Reserve `moskophoros.stacked/1` for a future production contract.
An early private build wrote a draft with the latter ID. Rebuild those
stacks from recipes into fresh directories. Do not relabel old manifests.

## Experimental limits

The experiment completes none of STACK-1 through STACK-9. Those units
will harden or replace the corresponding parts. The qualified paths are
the synthetic fixtures, a six-pose binary glTF walk and a twelve-pose
native swing with an attached tool. Eight other stock clips have
supplementary comparisons. See [the proof](stacked-sprite-proof.md).

Use trusted self-contained inputs, unique named materials, realized
geometry and a rig with a single compatible action slot. The experiment
uses Blender's evaluated viewport geometry. Render-only modifiers are
omitted. Arbitrary modifier stacks, simulations, bone-level native root
motion, transparency and external dependencies are unqualified. Lighting,
ramps, installed packages and runtime rendering remain consumer work.

## Verified current state

Moskophoros at `0ece87184369a988ef43badc138fa583de97fa2c` produces directional
images. A camera-space normal and depth describe a visible hit. They cannot
recover hidden cells behind it. Capture the posed geometry before projection.

Widdershins already has an offline baker. The evidence below is from the
Darcs primary through patch `e630c82926455f7bfc89d082c86d9ca93438eb72`,
engine pin `35ce1fb2ffec546756209c822ad1cf9e072afce3`. Paths in this
section are **consumer evidence only**. Keep game paths, names, fixtures and
format conventions out of the tool, its defaults and tests.

| Step | Current implementation | What matters for a replacement |
|---|---|---|
| Select and assemble | `tools/bake-acolyte`, `bake.py:stock_inputs`, `assets/mining/source/043/{equipment.json,attachment.py}` | Unarmed walk uses a binary glTF model. Equipped clips use a rig and separate tool collections, a bone socket, grip frame and tip. |
| Evaluate | `slice_model.py:action_samples`, `locomotion_samples`, `pose` | The action and slot, ordered transformed triangles, exact sample times and evaluated marker positions affect the result. |
| Voxelize | `slice_model.py:slice_pose`, `exterior_samples`, `sample_appearance` | Fill interiors, preserve open cloth and thin blades, suppress hidden lining, choose one face per cell. |
| Colour and pack | `sprite_palette.py:make_ramps`, `bake.py` | Old `moskophoros.sheet/15` files supply style data and some timings. Stock layouts differ between walk and equipped clips. |
| Load and draw | `src/Widdershins/Stack.hs:loadStack`, `packVolume`, `shaders/acolyte.frag:trace`, `shadeCharacter` | The loader packs occupied 4 × 4 × 4 blocks. The shader finds the first occupied cell seen by the camera, rotates its normal with the actor and looks up its lit colour. |

**Measured baseline.** On 2026-12-26 a scratch copy of the existing baker and
its stock inputs regenerated all ten runtime clips. All 40 staged files matched
the checked-in files byte for byte. The eleventh bake is a preview idle. The
separately shipped unarmed idle has its own recipe. This verifies the reference
baker only. A separate local feasibility probe reproduced all eight files for the two
selected clips using the consumer palette and packaging rules. The native
graphics comparison has yet to run.

Reproduce from that Widdershins revision in a clean isolated checkout with
the supported [Blender version](design.md#supported-blender-version),
Python 3.14.8, NumPy 2.3.4 and Pillow 12.2.0 on macOS. Leave installed assets
alone. The scratch rerun of this recipe also matched the aggregate digest.

```sh
set -eu
out="$(mktemp -d)/stock"
./tools/bake-acolyte "$out"
python3 -B - "$out/runtime" <<'PY'
from hashlib import sha256
from pathlib import Path
import sys

root = Path(sys.argv[1])
paths = sorted(p.relative_to(root) for p in root.rglob("*") if p.is_file())
assert len(paths) == 40
receipt = sha256()
for p in paths:
    data = (root / p).read_bytes()
    assert data == p.read_bytes(), p
    receipt.update(f"{sha256(data).hexdigest()}  {p}\n".encode())
assert receipt.hexdigest() == "159bd1777b49a430cdff1d6f3f3cdc28185607eb5b431603df53e3994eec7130"
PY
```

The reference runs geometry and voting in Blender's bundled Python 3.13.13
and NumPy 2.3.4. Its host uses Python 3.14.8, NumPy 2.3.4 and Pillow 12.2.0.
The feasibility probe keeps Blender geometry queries and runs the vote and
packing in host Python 3.14.8 with the project lock (NumPy 2.5.3 and Pillow
12.3.0). Compare decoded arrays first. Record exact file comparisons for the
specific tested combinations only. Also run the same records through the
reference and locked numeric libraries and report any vote differences.

The comparison uses the stock runtime staging step, which drops preview-only
fields. It excludes all later independent families. At a new reference revision
record the revision, engine pin, effective tools and fresh comparison separately.

| Current fixture | Grid in cells | Slice columns × rows per pose | Playback |
|---|---|---|---|
| `assets/acolyte/walk` | 22 × 20 × 45 | 16 × 3 | 6 poses at 8 frames per second |
| `assets/mining/dig_ground` | 24 × 31 × 48 | 24 × 2 | 12 poses at 8 frames per second, impact on zero-based pose 7 |

Both use 24 cells per metre on each axis. The historical combined shovel
scene and its 48 × 48 × 64 samples per metre were useful for the old replay.
The current tool is separate, the ground rule changed and the accepted files
changed. Matching that replay alone would miss today's production path.

### Other uses that shape the design

- `assets/woodcutting/source/074/sample.py` and `art/wood-carry/motion/capture.py` share the slicer. The chop has 39 poses with irregular times, including a fractional source frame. A single integer playback rate cannot describe every clip.
- `tools/bake-building` and the construction stage packers use static or staged geometry. A shared grid across stages keeps the foundation fixed.
- `art/flora-seasons/` has its own growth and colour recipes. The standing oak uses 0.08 metre cells. `assets/woodcutting/oak-fall-source/bake.py` transforms a volume into pages of poses. A uniform character grid or a mesh-only workflow would lose these cases.
- Some historical rebuilders pin the old scripts by digest. Preserve them and their revision references until the consumer has verified replacements.

## Proposed design

### The portable boundary

| At asset build time in Moskophoros | In the consuming project |
|---|---|
| Evaluate named clips, attachments and point markers. Voxelize posed geometry and produce addressed material and normal volumes. | Author the meshes, animations, sockets, tool choices, art direction and meaning of markers. |
| Sample colour ramps from explicit data. Pack slices, validate and publish a portable manifest. Supply a reference reader and inspection preview. | Map material names to game data, choose profiles and budgets, translate events, create the runtime package and install it. |
| Offer shared operations for fixed grids, volume transforms, variants, stages and paging as the corresponding families are qualified. | Own species growth recipes, construction rules, gameplay, memory layout on the graphics processor, lighting and rendering. |

The portable files are sufficient to implement a reader in another language.
No game checkout, external service, generated Python or game-specific plug-in
is required. A game may use the atlases directly or repack them. Nothing in
the player calls Blender or regenerates geometry.

### Artist workflow

An illustrative command and strict YAML recipe for a generic rotating latch
follow. The spelling is proposed. A release must supply a working example
built from a small synthetic model and a reader independent of the exporter.

```sh
moskophoros --capture-mode stacked --config latch.yaml latch.glb --output-dir build/latch
moskophoros --capture-mode stacked --settings-from build/latch/manifest.json latch.glb --output-dir build/replay
```

```yaml
version: 1
capture_mode: stacked
stacked:
  clip: open
  playback: {loop: false, frames: 5, fps: 10}
  pivot_m: [0, 0, 0]
  cell_m: [0.025, 0.025, 0.025]
  grid: {fit: clip, margin_cells: 1}
  atlas: {max_side: 2048, max_bytes: 16777216}
  events:
    - {name: release, sample: 3}
```

For a native action, use the active scene, the named rig and action, and
require a single compatible slot. The ordered mesh list excludes rig widgets.
One declared library supplies a single unparented identity mesh in the named
collection. Its grip and point properties reference child markers. The grip
frame and socket frame must compare equal as Blender matrices in mount
coordinates. Check the evaluated world transforms at every sample. Compare
the parent-and-local product for each event marker to the evaluated
world position. Refuse a discrepancy over 0.00001 m with status 3,
the marker and the pose. Otherwise use the product for reproducibility. Reject a material renamed on append because its authored
name collides with an existing name.
Reject misalignment instead of guessing a correction. The socket is a child
of a bone-parented mount. The recipe names action properties for checking the
event index, source frame and pivot-independent world point (0.00001 m
Euclidean tolerance). A static scene uses clip `static`, one pose and no rig.

```yaml
version: 1
capture_mode: stacked
stacked:
  clip: sweep
  rig: Armature
  meshes: [Body, Sleeve]
  pivot_m: [0, 0, 0]
  ground_m: 0
  cell_m: [0.025, 0.025, 0.025]
  playback: {loop: true, frames: 8, fps: 10}
  atlas: {columns: 8}
  attachment: {collection: Pointer, socket: MountSocket, grip: grip, point: tip}
  events:
    - name: touch
      sample: 4
      sample_property: touch_sample
      frame_property: touch_frame
      point_property: touch_xyz
```

```sh
moskophoros --capture-mode stacked --config sweep.yaml --attachment pointer.blend rig.blend --output-dir build/sweep
moskophoros --capture-mode stacked --settings-from build/sweep/manifest.json --attachment pointer.blend rig.blend --output-dir build/replay
```

Use one clip per directory and explicitly select `--capture-mode stacked`.
For the proof require an explicit recipe or a stacked manifest. Ignore shipped
directional defaults and the implicit global file. Refuse unrelated options,
including `ground`, `model_yaw`, `root_motion`, directional styling and camera
settings. Project layering, implicit mode detection, optional ramps and a
general preview command are follow-ups. The proof uses separate consumer
packaging and a standalone viewer. Existing commands retain their input rules,
results, settings replay, error handling and bytes.

Specify `cell_m` as three double precision distances. For the reference,
serialize each component as `0.041666666666666664` (the round-trip spelling
of 1/24) and preserve the doubles in the manifest. Explicit `atlas.columns`
is necessary for the 16-column walk. Automatic packing selects 15 columns.

### Pose capture

- Keep source time and presentation time separate. Record the source sample
  and playback start as reduced fractions, a duration, a loop flag and an
  ordinal. A pose address includes subject, variant, clip and source time,
  with a settings fingerprint. There is no invented camera direction.
  Preserve a static pose, counted loops without a duplicate endpoint,
  one-shots with their last pose and explicit increasing sample lists with
  subframes. Reject inconsistent rates, endpoints or duplicate times.
- Use the existing [binary glTF contract](design.md#input-contract) for
  validation, isolation, interpolation and root travel. Transform positions
  from glTF to the agreed right-handed metre basis once, including markers.
  In the proposed Blender basis X maps to X, Y to Z and Z to negative Y.
  Check asymmetric geometry to catch an extra turn or reflection.
  Keep the private-copy import. Record the stacked-only `bone_heuristic`
  explicitly. The default `TEMPERANCE` changes seven occupied walk cells
  relative to the stock import. The compatibility setting `BLENDER` with
  bone shapes disabled reproduces the stock walk without altering the
  directional importer. Check the per-pose digest of ordered float32
  positions, triangle indices and names before comparing voxel coverage.
- For equipment, the recipe selects explicit meshes, a socket, an attachment
  source, a collection and the name of a grip marker. Verify the full grip transform against
  the socket, preserve authored motion and evaluate the combined geometry
  before slicing so hands, sleeves and tools occlude correctly. A marker can
  reference a local point on the evaluated object. Validate a supplied
  reference position and tolerance. Export its name, sample, playback time
  and pivot-relative position. The consumer interprets the event.
- Check motion relative to a declared root before fitting. Reject unexpected
  horizontal travel and preserve deliberate vertical movement.
  Never follow a foot, contact or a changing mesh bound with the pivot.

#### Sampling and placement for the proof

Only uniform presentation times `k / fps` are supported in the proof.
The source samples use [counted sampling](design.md#clips-and-sampling).
For binary glTF use the selected clip interval. For Blender use
`action.frame_range` (including an authored manual range if set), in scene
frames. Sample from start to end with fraction `k/N` for a loop or
`k/(N-1)` for a one-shot with N > 1. A single pose uses the start. Convert
Blender frames to seconds by dividing by `scene.render.fps / fps_base`.
The proof computes `(start + (end - start) * k / steps) / rate` with
binary64 arithmetic, where steps is the denominator above, at least one.
Record the resulting source seconds as a reduced fraction before Blender
rounds the subframe.
Use the whole frame and fractional subframe when evaluating. As an optional
override `stacked.playback.times_s` lists exactly N finite, strictly increasing
absolute source seconds within the interval. A static native scene takes
`scene.frame_start`. The walk experiment initially copied six source seconds from
the earlier sheet. The counted rule produces the same six doubles exactly.
Use counted sampling for the final comparison.

The optional `stacked.bone_heuristic` applies only to binary glTF. Record the
resolved value in settings and fingerprint. Default to `TEMPERANCE`. The
`BLENDER` value is for matching a reference only. Under a scaled armature,
it can move a bone child by the bone length multiplied by the scale minus
one. Refuse this compatibility option for bone-parented meshes, including
those below an intermediate parent, at any armature scale. Report input
status 3 with the object name. The proof accepts point markers only on
native attachments.

Keep skinned meshes supported. Check horizontal travel from start to end for
the selected native rig object or each existing glTF root. The proof does
not detect travel authored inside a native pose bone. Qualify a declared
root bone with a travelling fixture before extending that guarantee. Refuse travel
over 0.02 m in the proof. There is no override. The optional `stacked.ground_m`
is the support plane's Z in metres relative to the pivot. Omission disables
the surface-band adjustment.

### Voxelization and data flow

1. **Measure.** Evaluate native objects in declared order, attachment last.
   For glTF, use selected mesh instances in ascending imported object name
   order, as in the directional importer. Triangulate after
   deformation and transform into the common basis. Subtract the pivot once.
   Fit a single grid over all poses. With cell dimensions `d`, compute
   `lo = floor(min / d) - margin`, `hi = ceil(max / d) + margin`,
   `origin = lo * d` and `size = hi - lo` componentwise. Also allow a fixed
   grid shared by variants or stages. Overflow fails without resizing.
2. **Capture.** At each pose sweep vertical columns upward, using winding to
   count closed interiors. In the experiment rasterize oriented triangles
   at each column centre, assigning a shared edge to just one triangle by
   a half-open edge rule. Accumulate all signed crossings, even at identical
   heights. Bound the projected triangle rectangles to eight million column
   tests per pose and the crossing list to 65,536 entries per column.
   Test thin surfaces over the projected half-width
   of a cell along the nearest face normal. The reference uses a 0.00001 m
   ray advance and 0.000001 m distance tolerance. An optional support plane
   prevents surface thickening beneath resting geometry. In the reference,
   for a surface-only cell whose top is at or below the plane within tolerance,
   require the nearest surface at least a quarter cell below that top.
   Preserve real below-plane geometry and closed interiors.
3. **Assign a surface.** For the reference algorithm, sample first exterior
   hits from 30 directions at 0.75 times the smaller horizontal cell size.
   Weight up to 24 neighbours by exposure and distance. Choose a material by
   total weight, then a representative face within it. Preserve the reference
   hit order, sorted material tie break, normal quantization before scoring
   and nearest-face fallback when no exterior samples exist. Store the chosen
   face's material and geometric normal together. Compare occupied masks,
   face choices and encoded values separately to diagnose differences.
4. **Style and cleanup.** Pass addressed volumes through the existing stage
   boundaries using typed volume data. Named materials remain distinct even
   when they share colours. Generate optional lookup rows from explicit
   palette stops, repeats, tint tables and overrides. Keep current consumer
   exceptions in recipe data. Default cleanup preserves every occupied cell.
   Changing a tint must leave coverage, materials and normals identical.
5. **Export.** Pack slices and optional ramps once from the same validated
   pose stream. The inspection view should show individual layers, a rotating
   lit reconstruction and synchronized playback with marker and pivot overlays.
   Previews are derivatives. They never supply geometry.

### Portable files and replay

| File | Proposed contract |
|---|---|
| `manifest.json` | `moskophoros.stacked/0` in the experiment. The planned production format reserves `moskophoros.stacked/1`. Source roles and content digests, resolved recipe including the glTF bone profile where applicable, per-pose geometry digests, tool and algorithm versions, fingerprint, axes, pivot, grid, pose addresses, playback, events, ordered materials, packing, encoding, file dimensions and digests. |
| `material.png` | Eight-bit grayscale numeric values. Zero is empty. Assign 1 through 255 to the distinct names on evaluated triangles over the whole clip, sorted by Unicode code point (all selected-scene meshes for glTF, listed meshes plus attachments for Blender), including names that win zero voxels. Reject overflow, missing names and ambiguous bindings. |
| `normals.png` | Red, green and blue encode a posed model-space unit normal with nearest-even rounding of `(n + 1) * 127.5`. Alpha is 255 on occupied cells. Empty and padding cells are all zero in both files. |
| Optional `ramps.png` | One row per declared material and lighting variant with the row table, width, colour encoding and nearest lookup rule in the manifest. A consumer may generate its own. |

Each pose's geometry digest uses SHA-256 over the following fields in
measurement order. All numbers use little-endian encoding. Write the vertex
and triangle counts as unsigned 32-bit integers, then pivot-relative XYZ
positions as 32-bit floats. For each triangle write three unsigned 32-bit
vertex indices, an unsigned 32-bit material name byte count and the UTF-8
name.

For cell `(x,y,z)`, `center = origin + (index + 0.5) * d`. Image rows
increase with model Y. With grid width `nx`, height `ny`, depth `nz`, slice
columns `C`, `R = ceil(nz / C)` and pose `p`, the pixel is
`(x + nx * (z % C), y + ny * (p * R + floor(z / C)))`.
Store slices in increasing Z. Decode normals as `2 * byte / 255 - 1` and
normalize again. Read data channels without colour conversion or interpolation.

Allow explicit columns for matching a reference. For automatic layout, choose
the smallest legal tuple of pixel area, longest side and column count over
`1..nz`. Bound total decoded atlas bytes including padding and all requested
maps. Separately bound poses, mesh data, grid cells, query work and scratch
storage before allocation. Reject oversize jobs with dimensions and the
exceeded limit. Game-specific upload limits are checked by the consumer.

Pin all input digests, including attachment sources, before and after capture.
Keep output free of absolute paths, timestamps and unordered iteration. Record
the Blender build, Python and dependency versions, platform, numeric algorithm
and image encoder. Replay uses the manifest and the same source bytes, with
auxiliary sources supplied by role. Preserve resolved style values inline.
Refuse mismatched digests, cross-mode replay and unsupported schemas. Never
implicitly load old directional sheets as stack recipes or cache entries.
A consumer can translate legacy timing and colour data to the public recipe.

### Blender boundary and failure behaviour

For native inputs disable automatic Python execution and load with
`use_scripts=False`. After appending any declared collection check animation
data on all loaded datablocks including node trees, materials, meshes,
armatures, objects and shape keys. Accept valid built-in drivers and valid
Blender simple-expression drivers. Reject invalid drivers or those requiring
Python with input status 3, owner ID and data path. Report the names of
embedded text blocks on standard error, leaving the blocks inert. Use only
trusted self-contained local authoring files.

Keep Blender headless, with factory startup and audio disabled. Reuse the
launcher and phase validation in `capture/blender.py`. Give volume work
separate versioned job and result schemas. Only `capture/blender_script.py`
may import Blender's Python interface. Validate result identity, byte lengths,
little-endian numeric types, indices, finiteness, coverage, paths and pose
counts in the host. Bound intermediate data per pose and process batches
without retaining every high-resolution query result in memory.

The reference slicer imports NumPy and Blender's `mathutils` geometry trees.
Follow D-4 and the [worker boundary](../AGENTS.md#architecture-rules). Keep numeric reduction, packing and validation in host Python.
Use the Blender geometry queries specified by D-4.

Use the [established exit codes](design.md#exit-codes). Report internal
errors as 1, bad options
or schema as 2, invalid input or markers as 3, fit or budget overflow as 4,
worker or invalid result as 5, publication failure as 6 and interruption
as 130. Name the source, clip and offending pose, object or property where
known. Reject traversal, symlink escapes, input collisions and writes over
another mode's manifest. Stage outputs and publish the manifest last with
rollback. Restore the previous export after a failure or interruption.
If restoration itself fails, name the unrestored targets and backups.
Retained work directories are diagnostic evidence.

## Verification strategy

**Portable proof.** Generate small asymmetric fixtures in temporary directories.
Start with an off-centre solid, two materials sharing one colour, an open flap
over a lining and a thin edge crossing the support plane. Include an attached
pointer with a known contact sample. Test empty space, overlapping solids,
padding, tied votes, exact edge placement, wrong marker, scale overflow,
invalid normals and missing sources. Read back every cell with an independent
reader. Check that a rotated camera can reveal a previously hidden surface.
At fixed sun and actor pose the same visible cell retains its light band as
the camera turns. Turning the actor changes the expected band. A deliberately
reversed normal must fail the test.

Run twice into separate roots and once from the manifest. Require identical
bytes on the same recorded toolchain. Exercise input mutation, malformed
worker results, invalid settings, write failures and interruption. Preserve
the ordinary directional fixtures byte for byte, including both destination
forms, normal and depth images, mirrors, previews and replay. Follow the
[validation plan](validation.md) and report selected local Blender checks
at the reviewed commit. Skips are gaps in evidence.

**External comparison.** Keep the game inputs and adapter outside this
repository. A temporary comparison harness may read the new files and
produce a candidate game package without installing it or changing any
replay. Compare at these boundaries in order.

1. Compare each pose's evaluated geometry digest first. Instrument the
   scratch reference after evaluation and before voxelization using the
   manifest's geometry digest. Record differences even if voxelization
   removes them. Match ordered source poses, grid, pivot, occupied cells, material names,
   decoded normal bytes and event points. Compare names before translating
   IDs. In particular, the shovel tip at sample 7, source frame 43, must
   agree with the recorded point near `(0, -0.73, -0.08)` metres within
   `0.00001` metre. The held pose must not produce another event.
2. Compare the four runtime files per selected clip after game packaging,
   including the exact style rows, material numbering, timing and source
   digests. First try byte identity. Report any encoding-only differences
   separately. No silent changes to coverage, normals, colour or motion.
3. Use the pinned game's windowless checks in separate reference and
   candidate checkouts. Its `test` and `verify-mining` cover walk and tool
   behaviour. Check the wind-up, blade and handle visibility, contact with
   and without terrain, the transition at 0.875 seconds and the 1.5 second
   wrap, including a skipped display frame. Compare the actual rendered
   pixels and coverage under matched camera turns, actor turns and lamp
   positions in a lamp-capable scene. Record tool revisions, device, changed
   pixels and the negative control. This comparison needs a candidate and
   remains to be run.
4. Present synchronized reference and candidate playback at native size and
   enlarged, with pose stepping. The owner judges the look. Keep old builds
   reproducible and the previous regeneration path available until adoption
   is approved in the consumer repository.

**Handoff.** After the agreed release passes, inform Widdershins with the exact
tool revision, installation and example commands, schema, input migration
notes, coverage table, comparison results, known gaps and rollback instructions.
The game team decides how to integrate it. No change to its assets, build,
renderer or historical recipes is part of publishing this design.

## Resolved questions and alternatives

### Q-1. Which model sources should the first release accept?

Resolved by D-2.

Recommend keeping binary glTF canonical and adding explicitly selected,
self-contained `.blend` files for stacked capture. The latter preserve rig
constraints and action metadata. Each extra attachment library would be a
separately declared, self-contained input. Disable automatic script execution,
open with `use_scripts=False` and refuse undeclared dependencies.
Accept built-in drivers and only those scripted drivers handled by Blender's
simple-expression evaluator. Require valid evaluation. Refuse a Python-only
or invalid driver with input status 3 and the owning ID and data path.
Report embedded text as inert and never run it. Test all three cases.
Isolate the selected action slot and verify input digests. These restrictions do not sandbox Blender. Use trusted authoring files.

The alternative keeps the current input contract and requires pre-baked
glTF geometry plus explicit marker data. Qualify the conversion against the
same contacts and surface bytes before relying on it. See [V-3](vision.md#v-3-binary-gltf-is-the-canonical-input) for D-2.

### Q-2. What evidence should trigger the first handoff?

Resolved by D-3.

Recommend the unarmed walk and equipped ground dig as a first usable release.
Together they exercise both source paths, retiming, attachment, lighting,
contact and two atlas layouts. Waiting for the ten-clip pack adds bank heights,
pickaxe and fall transitions. Waiting for every family also gates the first
release on seasonal and paged volumes. Record the chosen threshold explicitly.
The longer-term goal includes all the reusable operations whichever ships first.

### Q-3. How should we preserve the reference mesh queries?

Resolved by D-4.

Recommend permitting Blender's bundled `mathutils` only in the existing
Blender worker for spatial queries and transforms. Leave NumPy in the host.
Return per-pose occupancy, face indices, normal codes, exposure inputs and
bounded neighbour records using a checked binary layout. The host applies
the vote and emits the addressed volume. A strict alternative exports
triangles using the existing allowed modules and implements queries outside
Blender. That adds another geometry implementation and risks differences
on grazing hits, ties and thin edges. Compare a small adversarial fixture
and measure memory before choosing. D-4 covers the worker import exception.

## Delivery plan

The end-to-end feasibility experiment is separate from production landing.
The following review units each target one pull request. Keep Claude code
review before landing and the owner proof before consumer contact.

### STACK-1. Define addressed volumes and grid fitting

- **Outcome:** A pure volume type and grid planner usable without Blender.
- **Scope / Out of scope:** Pose times, pivot, units, fixed and fitted grids and preflight limits. No model import or public command.
- **Phase & ordering:** Foundation, critical path.
- **Depends on:** none.
- **Relevant decisions & open questions:** D-1. No source or handoff choice required.
- **Acceptance signals:** Hand-calculated asymmetric cases verify cell centres, common registration, one-shot timing, irregular samples and overflow.

### STACK-2. Round-trip material and normal atlases

- **Outcome:** An independent reader recovers every cell of a generated volume from the proposed atlas pair and layout description.
- **Scope / Out of scope:** Numeric encoding, table order, column choice, padding and byte budgets. No shading, game package or Blender code.
- **Phase & ordering:** Portable data, critical path.
- **Depends on:** STACK-1.
- **Relevant decisions & open questions:** D-1. Confirm file conventions in design review.
- **Acceptance signals:** Multiple shapes and both layout choices round-trip. Invalid coverage, bad normals and oversized outputs fail before publication.

### STACK-3. Prove surface selection on synthetic geometry

- **Outcome:** A tested, pure host reduction selects paired materials and normals from validated sample records.
- **Scope / Out of scope:** Exposure, distance weighting, stable ties, fallback and bounded batches. Use hand-authored numeric records. No live mesh queries.
- **Phase & ordering:** Voxelization, independent of STACK-2.
- **Depends on:** STACK-1.
- **Relevant decisions & open questions:** D-1 and D-4.
- **Acceptance signals:** Lining, equal-colour materials, symmetric votes and a thin edge have explicit expected results independent of batch size.

### STACK-4. Validate geometry query records

- **Outcome:** A bounded worker protocol for measurement and sampling.
- **Scope / Out of scope:** Use the existing isolated launcher and synthetic geometry. No consumer data.
- **Phase & ordering:** First release, critical path.
- **Depends on:** STACK-1, STACK-3.
- **Relevant decisions & open questions:** D-1 through D-4.
- **Acceptance signals:** Read back expected occupied voxels for the off-centre solid, flap over lining and thin edge at the support plane. Reject bad digests, links, invalid neighbour indices and truncated buffers.

### STACK-5. Capture binary glTF poses

- **Outcome:** Pose the selected clip in model space using the existing private copy.
- **Scope / Out of scope:** Cover supported interpolation and both bone profiles. No native scene input.
- **Phase & ordering:** First release, critical path.
- **Depends on:** STACK-4.
- **Relevant decisions & open questions:** D-1 through D-4.
- **Acceptance signals:** Record per-pose geometry digests, test a hidden material, reject root travel and test the compatibility refusal on a scaled armature with a bone-parented child.

### STACK-6. Capture native poses

- **Outcome:** Evaluate selected scene meshes and an isolated action.
- **Scope / Out of scope:** Validate driver and resource handling. No attachment yet.
- **Phase & ordering:** First release, critical path.
- **Depends on:** STACK-4.
- **Relevant decisions & open questions:** D-1 through D-4.
- **Acceptance signals:** Exercise static, animated, simple-expression, blocked driver and inert text fixtures.

### STACK-7. Capture attached geometry and events

- **Outcome:** Bind one matching grip on a rig and sample event points.
- **Scope / Out of scope:** A single declared library. No retargeting or gameplay semantics.
- **Phase & ordering:** First release, critical path.
- **Depends on:** STACK-6.
- **Relevant decisions & open questions:** D-1 through D-4.
- **Acceptance signals:** Check the tip over subframes and reject a mismatched grip, sample or point.

### STACK-8. Publish portable stacks and replay

- **Outcome:** Expose both inputs, deterministic packing and validated replay.
- **Scope / Out of scope:** Explicit command and recipe, paired atlases, manifest and independent reader. No private layouts.
- **Phase & ordering:** First release, critical path.
- **Depends on:** STACK-2, STACK-5, STACK-7.
- **Relevant decisions & open questions:** D-1 through D-4.
- **Acceptance signals:** Fresh runs and manifest replay agree, failure preserves existing files, directional tests stay green.

### STACK-9. Prove the two reference animations

- **Outcome:** Present the synchronized comparison and reproducible evidence.
- **Scope / Out of scope:** Keep the harness, sources and outputs in a local acceptance directory outside both repositories. Publish only evidence prose.
- **Phase & ordering:** First release, critical path.
- **Depends on:** STACK-8.
- **Relevant decisions & open questions:** D-1 through D-4.
- **Acceptance signals:** Compare both input paths, both toolchains, eight packaged files and all poses. Record the owner verdict separately.

### Follow-ups

After the first release, qualify the remaining stock clips, shared palette
operations, irregular animation, layered garments, fixed-grid construction,
volume transformations, seasonal variants and paged outputs separately.
