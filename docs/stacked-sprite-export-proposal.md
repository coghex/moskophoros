# Offline stacked sprites for any game

**Draft for owner and design review · 2026-12-26.** This replaces the November
proposal and its single-scene review scope. No stacked command ships today.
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
baker only. No candidate exporter or graphics comparison has run.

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
moskophoros --settings-from build/latch/manifest.json latch.glb --output-dir build/replay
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

Start with one clip per output directory. A static object has one pose.
Select stacked mode explicitly or by a compatible manifest. Retain the
existing settings precedence, including project profiles. Reject explicitly
set camera, image reduction, directional lighting, mirror or sheet options
with their source. Ignore directional defaults. Existing commands retain their
input rules, results, settings replay, error handling and bytes.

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
- For equipment, the recipe selects explicit meshes, a socket, an attachment
  source, a collection and a full grip transform. Align the grip frame to
  the socket, preserve authored motion and evaluate the combined geometry
  before slicing so hands, sleeves and tools occlude correctly. A marker can
  reference a local point on the evaluated object. Validate a supplied
  reference position and tolerance. Export its name, sample, playback time
  and pivot-relative position. The consumer interprets the event.
- Check motion relative to a declared root before fitting. Reject unexpected
  horizontal travel by default and preserve deliberate vertical movement.
  Never follow a foot, contact or a changing mesh bound with the pivot.

### Voxelization and data flow

1. **Measure.** Evaluate selected objects in declared order. Triangulate after
   deformation and transform into the common basis. Subtract the pivot once.
   Fit a single grid over all poses. With cell dimensions `d`, compute
   `lo = floor(min / d) - margin`, `hi = ceil(max / d) + margin`,
   `origin = lo * d` and `size = hi - lo` componentwise. Also allow a fixed
   grid shared by variants or stages. Overflow fails without resizing.
2. **Capture.** At each pose sweep vertical columns upward, using winding to
   count closed interiors. Test thin surfaces over the projected half-width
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
| `manifest.json` | `moskophoros.stacked/1`. Source roles and content digests, resolved recipe, tool and algorithm versions, fingerprint, axes, pivot, grid, pose addresses, playback, events, ordered materials, packing, encoding, file dimensions and digests. |
| `material.png` | Eight-bit grayscale numeric values. Zero is empty. Assign 1 through 255 in exact sorted name order across the clip. Reject overflow, missing names and ambiguous bindings. |
| `normals.png` | Red, green and blue encode a posed model-space unit normal with nearest-even rounding of `(n + 1) * 127.5`. Alpha is 255 on occupied cells. Empty and padding cells are all zero in both files. |
| Optional `ramps.png` | One row per declared material and lighting variant with the row table, width, colour encoding and nearest lookup rule in the manifest. A consumer may generate its own. |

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

Keep Blender headless, with factory startup and audio disabled. Reuse the
launcher and phase validation in `capture/blender.py`. Give volume work
separate versioned job and result schemas. Only `capture/blender_script.py`
may import Blender's Python interface. Validate result identity, byte lengths,
little-endian numeric types, indices, finiteness, coverage, paths and pose
counts in the host. Bound intermediate data per pose and process batches
without retaining every high-resolution query result in memory.

The reference slicer imports NumPy and Blender's `mathutils` geometry trees.
[Current rules](../AGENTS.md#architecture-rules) permit only `bpy` and the
standard library in the worker. Copying the script across would break that
contract. Keep numeric reduction, packing and validation in host Python.
Resolve the query implementation before committing to capture work.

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

1. Match ordered source poses, grid, pivot, occupied cells, material names,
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

## Open questions

### Q-1. Which model sources should the first release accept?

Recommend keeping binary glTF canonical and adding explicitly selected,
self-contained `.blend` files for stacked capture. The latter preserve rig
constraints and action metadata. Each extra attachment library would be a
separately declared, self-contained input. Disable automatic script execution,
open with `use_scripts=False`, reject Python drivers and undeclared linked or
external resources, isolate the declared scene and action slot and verify all
digests. These restrictions do not sandbox Blender. Use trusted authoring files.

The alternative keeps the current input contract and requires pre-baked
glTF geometry plus explicit marker data. Qualify the conversion against the
same contacts and surface bytes before relying on it. Direct native input
requires an explicit change to [V-3](vision.md#v-3-binary-gltf-is-the-canonical-input)
and the input contract before implementation.

### Q-2. What evidence should trigger the first handoff?

Recommend the unarmed walk and equipped ground dig as a first usable release.
Together they exercise both source paths, retiming, attachment, lighting,
contact and two atlas layouts. Waiting for the ten-clip pack adds bank heights,
pickaxe and fall transitions. Waiting for every family also gates the first
release on seasonal and paged volumes. Record the chosen threshold explicitly.
The longer-term goal includes all the reusable operations whichever ships first.

### Q-3. How should we preserve the reference mesh queries?

Recommend permitting Blender's bundled `mathutils` only in the existing
Blender worker for spatial queries and transforms. Leave NumPy in the host.
Return per-pose occupancy, face indices, normal codes, exposure inputs and
bounded neighbour records using a checked binary layout. The host applies
the vote and emits the addressed volume. A strict alternative exports
triangles using the existing allowed modules and implements queries outside
Blender. That adds another geometry implementation and risks differences
on grazing hits, ties and thin edges. Compare a small adversarial fixture
and measure memory before choosing. Changing the allowed imports requires
owner approval and a corresponding change to the working agreement.

## Delivery plan

Proposed first review units, independent of final source selection. Each
is one pull request. Keep the design in exploration until the owner accepts
the interface and settles the blocking choices. Preserve the outstanding
Claude design review before implementation and Claude code review before
landing. This list is not authorization to dispatch.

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
- **Relevant decisions & open questions:** D-1. Q-3 controls the later producer of these records.
- **Acceptance signals:** Lining, equal-colour materials, symmetric votes and a thin edge have explicit expected results independent of batch size.

### Remaining work to split after decisions

Resolve Q-1 and Q-3 before specifying source adapters and the live query
worker. Then qualify measurement and capture, attachment and event extraction,
portable ramps, command validation, manifest replay, publication and the
preview reader as separate review units. Resolve Q-2 before fixing the
release sequence. Expand beyond the initial proof to all stock clips,
irregular and layered motion, static and staged models, transformations of
existing volumes, seasonal variants and paged animation. Keep a reference and
a visible acceptance test for each family. New decisions go here before
issue processing.
