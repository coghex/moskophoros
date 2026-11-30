# Moskophoros stacked-sprite export

Draft for Claude design review. On 2026-11-30 the owner endorsed direct input from a self-contained Blender scene for stacked capture, subject to a straightforward implementation. The remaining design awaits review. First proof is the approved Widdershins `dig_ground` shovel swing on its existing rig. Reproduce the replay asset through a generic exporter and a small Widdershins regeneration tool. The game must load the regenerated package through its existing stack loader, upload and shader. The first proof covers one clip and one authored tool.

## Reference and the three formats

Moskophoros was inspected at Git revision `882a901d401411fab8e98797118550e8408d2814`. Its [working agreements](../AGENTS.md) require Blender access in `capture/blender_script.py`, with standard-library Python inside Blender. Its [vision](vision.md) keeps the tool game-independent (V-1), GLB canonical (V-3), stages reusable (V-4, V-10) and frames addressed (V-9). The [design](design.md) describes the CLI and YAML project layers, clip sampling, capture jobs, export manifests and reproducibility.

| Existing artifact | Meaning |
| --- | --- |
| Synarchy legacy `isoface*.png` | Projected terrain face weights. RGB selects or mixes right, top and left brightness contributions. The retained masks are reference evidence, as identified by `referenceOnlyMasks` in Widdershins `assets/ecce-homo/content/textures/provenance.json` at the Synarchy `3777d437` import. The generated terrain facemaps in the same import have their own unit-normal contract. |
| Moskophoros directional `*.normal.png` and `*.depth.png` | One projected image per direction and sampled pose, with screen-space XYZ and optional depth toward the camera in sheet pixels. A texel describes a captured projected hit. See Moskophoros `docs/design.md` §Normal and depth maps and §Export, `imageops.py` and `exportimages.py`. |
| Widdershins `assets/mining/dig_ground/` | All occupied cells of a posed 3D grid. XYZ is the subject basis after deformation and before runtime actor yaw. The shader intersects the grid from the current camera, selects the first occupied cell and lights that hit in world space. Multiple cells can lie behind the same pixel of any projection. |

The approved appearance is the shovel motion and coverage passed in the 041 yard. The 042 replay inherits that stack and adds excavation output proposals. The reference below uses the 042 source and engine, so its asset and renderer can be inspected together.

## Source and clean reproduction

The editable source is archived in the primary Widdershins Darcs checkout at `assets/mining/source/041/acolyte-shovel.blend.gz`. Its decompressed SHA-256 is `a9562308371db97ac7cbdb61af745cc2889006b97f68a35d20a66e231ff4cdf8`. The sibling `game-ground-solo.json` has SHA-256 `015002d16e9a27a010d6852566734839f718402a9552654345be228cb1681e16`. See the Widdershins archive files `assets/mining/source/041/README.md`, `assets/mining/source/041/contract.md`, `source-inspection.json` and `verify-shovel.json`. The archived scene includes the approved action, armature, bound body and bone-parented Spade. Reproduction needs neither the precursor 037 edit scene nor the original acceptance cache.

The replay is registered in Widdershins’ `docs/playtest/replays/profiles.json` as 042 over 041. `042.dpatch` SHA-256 is `591aa1dec309dd9bfc3bf86c9e5e5a3b59f5b80bb76776fd1b7cf70fdd06ec0e`. The reconstructed Darcs context SHA-256 is `f30f1aca4e7c49c0896ef2611162271324080a055e4fd08b87956ff365a5ca3c`, on Hetoimasia `fb755f0bb451d9f4c75ad4aa9087d6ffd800fb13`. Use a clean primary checkout with the registered replays and the source archive. The following calls the same checked reconstruction as the launcher and leaves the replay source under the printed temporary directory for comparison.

```sh
(
set -eu
cd ~/work/widdershins
baseline="$(mktemp -d)"
python3 -B - "$baseline" <<'PY'
import importlib.machinery
import importlib.util
import json
import sys
from pathlib import Path

loader = importlib.machinery.SourceFileLoader("widdershins_build", "tools/build")
spec = importlib.util.spec_from_loader(loader.name, loader)
build = importlib.util.module_from_spec(spec)
loader.exec_module(build)
profiles = json.loads((build.REPLAYS / "profiles.json").read_text())
build.reconstruct_game(Path(sys.argv[1]), build.replay_steps(profiles, "042"), build.REPLAYS)
PY
source_dir="$PWD/assets/mining/source/041"
gzip -dc "$source_dir/acolyte-shovel.blend.gz" > "$baseline/acolyte-shovel.blend"
python3 -B "$baseline/game/bake.py" --dig-study "$baseline/acolyte-shovel.blend" \
  --dig-style "$source_dir/game-ground-solo.json" --clip dig_ground \
  --out "$baseline/legacy"
for file in stack.json material.png normals.png ramps.png; do
  cmp "$baseline/legacy/$file" "$baseline/game/assets/mining/dig_ground/$file"
done
printf '%s\n' "$baseline"
)
```

Verified during drafting. The replay reconstructed to the registered context and matched the scratch 042 checkout's relevant source and four files. The legacy bake reproduced all four files byte for byte on macOS arm64, Blender build `d13f752e3b9c` (5.2.2 LTS), Python 3.14.8, NumPy 2.3.4, Pillow 12.2.0 and zlib 1.2.12. Reference file SHA-256 values are recorded for provenance.

| File | SHA-256 |
| --- | --- |
| `stack.json` | `c57eb90b19565f340f44ffcc8ec4653c70acf6b5ecbb721b6feb05831028f99e` |
| `material.png` | `4e6169d201ec8f33e6e2e01de5f6090b183b6ad77ebaa9c10ebd1c2d65956d79` |
| `normals.png` | `3630126ca6f056d6360eeed7a866441e1f6fe8ac80e9a095057277fbe4771cb8` |
| `ramps.png` | `c659108da2a1d2a4be18f3c8311483373b22d14a32ac5aeb1f78199b7e86c244` |

Relevant 042 entry points are `slice_model.py` (`action_poses`, `evaluated_mesh`, `slice_pose`, `exterior_samples`, `sample_appearance`), `bake.py` (`mining_atlas_layout` and packed output), `sprite_palette.py` (`make_ramps`), `src/Widdershins/Stack.hs` (`loadStack`, `surface`, `shadeColour`), `src/Widdershins/Mining.hs` (`loadMiningClip`, `miningPoseAt`, `miningImpactsBetween`), `native/Widdershins/Room/Acolyte.hs` (`makeSpriteImages`, `drawConstants`, `spriteTransform`) and `shaders/acolyte.frag` (`volumeCell`, `trace`, `shadeCharacter`).

## Proposed command and capture boundary

Add an opt-in `--capture-mode stacked` and the equivalent `capture_mode: stacked` in the existing strict YAML schema. `directional` remains the shipped default. Use the existing `--config` and `--project NAME` selection and precedence (shipped defaults, user config, replay manifest where applicable, project file, command line). Require a directory output and exactly one configured scene/action in the first release. The directional branch keeps its current syntax, option meanings, accepted inputs, defaults, capture job schemas and `moskophoros.export/1` manifest. Reject explicit directional capture, image style and export settings in stacked mode. Report their config origin. Directional shipped defaults are ignored in that mode.

The owner’s preferred input is a self-contained `.blend` expressly in stacked mode for the first proof. Blender evaluates the exact approved skin, action slot, rig constraints and tool parenting from the archive. A GLB conversion and importer round trip would introduce another transform, sampling and triangulation path before the reference can be matched. Canonical directional input stays GLB. Claude should assess the cost of this narrow V-3 exception and identify the contract changes it requires. If direct scene input proves substantially more complex, qualify a game-owned, source-hashed GLB bake of the same evaluated poses and material names against the reference before committing to it. No equivalent conversion has been qualified. A later stacked GLB adapter can use the same posed geometry and event contract, plus a sidecar for authored markers that GLB does not carry.

Proposed Widdershins profile, checked in alongside the regeneration entry point after approval. Names and selectors below are profile data. The exporter treats the event label and property names as strings and carries the point out without gameplay semantics.

```yaml
version: 1
capture_mode: stacked
stacked:
  scene: Scene
  animation:
    object: rig
    action: dig_ground
    sample_count: 12
    fps: 8
    loop: true
    count_property: game_frames
    fps_property: game_fps
    master_fps_property: master_fps
  meshes: [Acolyte, Spade]
  pivot_m: [0, 0, 0]
  samples_per_m: [48, 48, 64]
  atlas:
    max_side: 4096
    max_rgba_bytes: 33554432
  events:
    - name: impact
      sample_property: strike_game_frame
      frame_property: strike_master_frame
      point:
        object: Spade
        object_property: tool
        local_property: tool_tip_local
        expected_property: strike_tip
```

```sh
# Proposed direct command after extracting the scene from the archive.
moskophoros --capture-mode stacked --config path/to/dig-ground-stack.yaml \
  "$baseline/acolyte-shovel.blend" --output-dir "$baseline/generic"

# Equivalent project selection when the profile is installed under projects/.
moskophoros --no-user-config --project dig-ground-stack \
  "$baseline/acolyte-shovel.blend" --output-dir "$baseline/generic"

# Proposed game-owned command with a pinned exporter on PATH.
./tools/regenerate-stack dig_ground --out "$baseline/candidate"
```

Use `cli.py` and `settings.py` for command and strict profile resolution. Dispatch before the directional command's GLB discovery, view planning and fit. Reuse `capture/blender.py` for version checks, process handling and temporary jobs, with a distinct job and result schema for stacked capture. Dispatch inside the existing `capture/blender_script.py` before the GLB import path. Run headless with factory startup and Blender auto-execution disabled. Open the native file with `use_scripts=False`. Support Blender's built-in driver operations and its simple expression evaluator. Refuse drivers that require Python execution, linked libraries and required external resources. A headless source probe found 40 built-in sum drivers and 49 simple comparisons on the rig, all valid at frame 43 with auto-execution disabled. It produced the exact recorded tip. The scene had no linked libraries or images, and Blender skipped the embedded `rig_ui.py`.

Use a machine-readable result and validate it in the host process, following `capture/backend.py`'s job/result pattern. Blender owns action evaluation, mesh triangulation, world transforms, `mathutils` normals and mesh queries. Port the general volume sampling from `slice_model.py` without game names. Its numeric reduction can run with NumPy in the host process. Preserve the legacy math order, precision and tie behavior and compare at each boundary. A bounded per-pose result can carry the occupancy mask, face material/name table, encoded face normals, face exposure, nearest hit face ordinals and float32 distances in fixed-width little-endian arrays. Process occupied cells in Z/Y/X order in batches of up to 8192, release each pose's query data after reduction, and validate lengths, indices and coverage. Keep layout, packing, validation and serialization outside Blender. Material IDs and normals cross into packing as paired arrays at the same frame address. No use of a lit render, colour-derived normals or baked lighting in capture.

## Pose and volume contract

- Select a scene, a single action and its single compatible slot on the nominated animation object. Disable its non-linear animation tracks for capture and evaluate the dependency graph at every requested frame. Draw only the explicitly listed meshes, in list order and in evaluated triangle order. Resolve the tool's evaluated world matrix at every pose. If `object_property` is supplied, check that the named action property identifies the configured object. For the proof, that binds the action's `tool` to `Spade`, bone-parented to `rig` at `DEF-hand.L` in the archived scene. `Pickaxe` and preview soil are excluded by the mesh list.
- Use Blender's right-handed +Z-up basis, metres, with the feet pivot at scene (0,0,0) for this asset. Support the configured origin by subtracting the pivot from geometry and evaluated marker points once. Treat one scene unit as one metre in the initial implementation, accepting unitless scenes on this explicitly documented assumption and refusing conflicting declared scale. Widdershins faces −Y and +X is the actor's left. The runtime rotates the grid around the feet and translates it to the actor position. PNG rows increase in model +Y within each slice. Mirroring or a Y flip would change both placement and silhouette.
- Preserve action frames 1 to 73 at effective master rate 48 Hz. Check the configured sample count and rate against the named properties and the scene rate. For loops, require the exclusive endpoint to be `start + count * (master_fps / fps)`, with frame 73 the repeated start and omitted from output. Export zero-based samples 0–11 at master frames 1, 7, …, 67 and relative times 0 to 1.375 s in 0.125 s steps. Record the exact source frame, reduced rational time in seconds, loop duration and ordinal. Use an address of subject, clip and sample time with one model-space capture per time. The schema identifies the identity variant for v1 and has no synthetic camera direction.
- Resolve each configured event's zero-based sample property. Validate the source frame property agrees with its sample. At frame 43 evaluate the marker as the tool's evaluated world matrix times `tool_tip_local = (-0.02, 0, 1.12)`, then subtract pivot. Fail if any axis is non-finite or if Euclidean disagreement with the authored `strike_tip` exceeds `1e-5 m`. Write event sample 7, time 0.875 s and measured XYZ. The game maps it to `impact_pose` and `strike_tip_m`, approximately (0, −0.73000044, −0.08000007). The game enters the ground at Z = 0. Pose 8 holds contact without firing again. Keep the below-grade samples for the game's terrain depth pass to occlude.
- Fit one grid for all samples. Spacing is the reciprocal of the three samples-per-metre values. Take the floor of the minimum and ceil of the maximum in grid units along each axis, add one cell of margin at both ends and use that fixed grid across the clip. Cell centre is `origin + (index + 0.5) * spacing`. Baseline grid size is 45 × 60 × 124, with origin approximately (−0.479166667, −0.895833333, −0.109375) m and spacing (1/48, 1/48, 1/64) m. Measure across all poses before capture and preflight the packed size before allocating or writing atlases.
- Port occupancy as the current upward column sweep through the evaluated bounding volume hierarchy, with signed winding for interiors and a nearest-triangle band for open or thin geometry. Keep the half-cell projected along the hit normal, plus the existing `1e-6 m` distance tolerance and `1e-5 m` ray-step epsilon. Port exterior first hits at the same 30 directions, pitch `0.75 * min(dx,dy)` and normal cutoff `dot(n,ray) < -0.05`. Preserve exposure `clamp(hits / (2 + area / pitch²), 0.05, 12)` at that exterior pitch. The local vote uses up to 24 nearest hits weighted by exposure and by the legacy exponential of squared distance relative to the closest hit, using `min(dx,dy)` as its pitch. Keep ascending material order for vote ties, followed by the current representative-triangle scoring and nearest-hit order for ties within the material. Use the representative triangle for both outputs. Preserve the nearest-face fallback for occupied samples when there are no exterior hits. Preserve Blender's loop triangle order and query order. The vote uses normals quantized to RGB8 and decoded before scoring. The thin band keeps blade edges and cloth details when a centre misses the mesh. Exterior voting keeps hidden lining or skin from colouring the robe.
- Normal samples are geometric triangle normals from the **posed** vertices, in output XYZ. Compute cross product and normalize with the existing Blender precision, then encode per channel with `rint((n + 1) * 127.5)` (nearest even). Output RGBA8 with alpha 255 on occupied cells. Every empty/padding texel is RGBA (0,0,0,0), with material ID 0. A covered texel's RGB decodes to `2 * byte / 255 - 1`, then is renormalized in the shader. Keep this as numeric texture data, with no colour transform, filtering or mipmaps. Refuse non-finite or invalid covered normals before publication.
- Assign distinct IDs 1–255 in sorted exact material-name order across all requested poses. Treat exact names as keys, even if ramps share colours. Refuse missing or ambiguous used material names, invalid slots and overflow. Write material IDs as 8-bit grayscale and keep that byte numerically when decoding. For the proof the IDs for SpadeBlade and SpadeHandle are 8 and 9. Coverage in both atlases must agree at every texel.
- Pack XY slices in ascending Z, left to right then down inside each pose's row block. For `C` columns and `R = ceil(nz/C)` rows per sample, texel `(x + nx*(z%C), y + ny*(sample*R + z//C))` is cell `(x,y,z)`. Choose from `1..nz` legal column counts by minimizing `(area, longest side, columns, rows)` under the profile's limits, using decoded RGBA bytes for the upload budget. For 042 that yields 62 columns, 2 rows per pose, 2790 × 1440, 16,070,400 decoded bytes per RGBA texture. Generic packing produces `normals.png` and `material.png`; Widdershins' adapter reuses the layout directly. The loader decodes both as data; `makeSpriteImages` uploads the normal RGB with material ID in alpha and uploads the ramps separately as linear RGBA8. Alpha on the merged GPU volume is ID, with 0 meaning no intersection.

## Style and runtime packaging

Keep palette and runtime policy in the Widdershins recipe. Read the archived style's `settings.style` and pass the used material names in ID order to `sprite_palette.make_ramps`. Preserve the authored indices and repeats, the existing extended robe substitution, the warm tint and cloth overrides, the palette distance and tie rule, and the below-0.08 dark row. Use `floor((x/255)*(N-1)+0.5)` for the neutral band stop before that dark-row override. Keep all four rows per ID in the order authored, authored amber, extended, extended amber. ID 0's four rows are zero. `ramps.png` is RGB8 256 × 40 for nine materials. These bytes represent display RGB but are fetched from an unconverted data texture. The shader converts them to linear only when drawing into an sRGB target.

The adapter copies the two atlases and builds `ramps.png` and the existing game `stack.json` from validated generic metadata. Preserve object ordering and float/JSON serialization from `bake.py` where the runtime metadata mirrors it. Map the single event to `impact_pose` and `strike_tip_m`. Use the original source and style hashes. Preserve `source_action`, `times_s`, `fps`, `pose_count`, `cell`, `pivot_m`, packing and material band metadata. The ground dig has no authored face plane. Bank profiles can add `strike_face_y_m` game-side later. A game runtime importing these files sees the same layout it loads today. The generic exporter never emits `stack.json` or interprets game palette rules.

In the shader, actor yaw rotates both the grid around the feet and the decoded normal's XY into world space. Camera yaw only changes which cells are visible. At each hit the existing shader combines solar and point contributions, rounds the clamped sum to a column in 0–255 and samples the authored row or authored amber row if torch exceeds both 0.33 and daylight. Keep all four rows even though this native shader samples the authored pair. No swatch interpolation, shade rebake or clipping at ground height is needed.

## Manifest, cache, failure and publication

- The generic `manifest.json` is `moskophoros.stacked/1`. Record subject stem, source kind and SHA-256, resolved settings and selection, exact frames and events, generator and algorithm versions, coordinates/pivot, grid, packing, normal/coverage encodings, ordered material ID table and artifact dimensions, channels and SHA-256 digests. Use relative artifact names, fixed field order and a canonical settings fingerprint. Keep local paths, timestamps, temp names and user identity out of its bytes. `--settings-from` dispatches by schema, checks the profile, source and fingerprint and restores stacked settings from the manifest, with the existing config precedence. Refuse a cross-mode manifest or unknown schema. Replay for the same resolved profile and source needs no separate profile file.
- Scope the first PR to fresh generic exports and a Widdershins final-package cache. A game cache key includes the archive and decompressed scene hashes, full resolved profile, mode and algorithm version, source style bytes, exporter revision/build, Blender build and machine architecture, Python/NumPy/Pillow and PNG encoder versions, adapter/ramp code and runtime package schema. Resolve effective tools before a lookup and record the resulting identity. Accept a hit only if all four runtime files and the receipts pass schema, byte digest and expected input checks. `--force` bypasses the cache. Corrupt or incomplete entries are misses. Stage under a unique temporary directory and atomically promote complete immutable entries under a per-key lock. Keep the generic export in scratch or an explicit work directory as evidence. A future capture cache would key on source, posed selection, sampling, grid, geometry algorithm and capture tools. Output packing, palette/ramp data and runtime layout invalidate their downstream artifacts only. `--settings-from` and `--work-dir` never imply a hit.
- Reuse the existing CLI conventions from `cli.run`, `capture/blender.py` and `publication.py`. Exit 2 for incompatible configuration, schema or destination, 3 for bad source, selection, timing, markers or unsupported content, 4 when the checked grid cannot fit the resource budget, 5 for worker or result-contract failure, 6 for output failure and 130 on interrupt. Report file, action and pose or property where available. Use worker-side input refusal records to distinguish bad authored input from a crashed worker. Check duplicate keys, vector sizes, finite values, bounds and limits, exact expected artifact paths/shapes, paired coverage and source identity before publishing. Reject source/output overlap, path traversal, symlink targets and an existing directory manifest for the other mode. A failed capture or budget refusal cannot modify an existing export. Use shared output staging and rollback with the manifest last, and serialize concurrent writers to the same destination.
- The game wrapper defaults to a separate output directory and verifies the reference before any requested promotion. Publish the four runtime files together under the game workflow. Preserve the archived inputs and old numbered replays. Keep generic fixture models synthetic and small in Moskophoros tests, with the private shovel proof run from Widdershins. A contributor PR can carry the generic code and reproducible verification evidence. Widdershins records the adapter, recipe, regenerated assets and qualification through its Darcs workflow. Record the exact exporter revision and game reference in the handoff.

## Acceptance

1. **Reproducible bytes.** Run the stacked export twice into independent empty directories with the same scene, profile and recorded generator, then replay from its own manifest in a third directory. Require byte identity for the generic files. Under the same pinned generator the game wrapper must also emit byte-identical files for fresh runs and cache hits. Against the legacy bake, require identical decoded material, normal/coverage and ramp bytes, identical layout and IDs, timing and game event semantics, and the same tip within `1e-5 m`. Try exact legacy file comparison first and report any byte differences with their reason. PNG container encoding and the new generic manifest need their own deterministic bytes. A change to decoded coverage, normal codes or ramp colours requires an owner decision. For a different toolchain, compare decoded arrays and render evidence before qualifying it.
2. **Edge and contact proof.** Compare per-pose material silhouettes and the occupied blade/handle cells at the tip. Keep intermediate coverage and winner material available to diagnose a missing blade edge or lining leak. Run the existing surface-free `verify-mining` through the pinned 042 renderer with its `dig_ground` directory substituted in an isolated candidate. Keep the other five clip assets as controls. `native/Main.hs:verifyMiningClips` uses the real upload and `Room/MiningVerify.hs` checks both side and rear views, blade and handle visibility at every pose, cells at the authored tip and terrain-on versus solo occlusion at impact. Verify the exact `874999999 ns` to `875000000 ns` transition, contact only once across a skipped display frame, the 1.5 s wrap and the next impact at 2.375 s. Confirm the observed strike and held pose sequence in the existing 041 guide's “Dig loam at grade” route on the candidate. The owner runs that interactive route.
3. **Shade bands with independent controls.** Load the reference and replacement through `Stack.loadStack` and `makeSpriteImages` into the same surface-free room verifier. Add a small Widdershins test path with `withAcolyteSprite`, model pose selection and access to the existing moved-actor draw. Use poses 0, 5, 7, 8 and 11. At fixed actor yaw and solar time, orbit the room camera through 0°, 45°, 90°, 137° and 225° at elevation 30°. Hold camera and sun still for actor yaw 0°, 90°, 180° and 270°. Use a fixed room projection scale for actor turn comparisons. For the light pair, hold camera, actor pose and yaw fixed, use the non-streamed lamp-capable room branch (`terrainPan = Nothing`) and compare lamp off and world positions (+0.8, 0, 1.25) and (−0.8, 0, 1.25) m at power 1.9, as in `Room/Verify.hs:verifyLamp`. Set solar hour 20 for this pair so the amber ramp is exercised. Run the yaw and lamp pairs separately. In 042, the moved actor in the streamed mining yard uses the lamp fields for facing and scale and zeroes lamp power. Keep those draw paths and their production lighting unchanged.
4. **Measure the comparisons.** On the same Vulkan device, at each fixed setting require identical baseline/candidate logical RGBA and character coverage. Save paired PNGs and mismatch counts, plus material and band witnesses for robe, blade and handle in views where they are visible. Use the CPU stack marcher or a test-only hit probe to identify the same material and cell across views, with the traced world hit for point-light level. Under sun alone the same material/normal on a shared cell gets the same band as the camera orbits. Turning the actor at fixed sun must change at least one visible band's value and agree with the yaw-rotated normal. A lamp move must preserve the silhouette and change band or amber-row selection at visible pixels, with the same changed mask and resulting swatches as the baseline. Capture linear and sRGB room targets for a representative pose to check the upload and transfer path. Record device, engine and shader identity, require zero Vulkan validation errors and keep the normal owner playtest separate from the silent checks.
5. **Directional regression.** Run Moskophoros' selected checks and Blender whole-command, normal/depth, settings replay and publication tests. Use its synthetic GLB fixture in both positional and directory forms, with optional depth, per-view normal, mirrored direction and a lit preview. Run before/after at identical tool versions and compare all image and manifest bytes, including the legacy `--settings-from` replay. Exercise a synthetic stacked fixture for parented mesh evaluation, material changes, quantization, empty/padded cells, rejected profiles and bounded publication. Check that an old command with no stacked settings still resolves to the same capture job and exporter.

## Follow-on profiles and feasibility review

The initial PR ports the generic capture, manifest and packing and proves one shovel dig. The Widdershins adapter and one recipe exercise that PR against the archived source. The same capture mode can take the bank dig actions and a measured bank plane carried by those profiles, then pickaxe clips from the archived 037 source once its own equivalent reproducibility inputs are available. Qualify each clip's bounds, style and contact in its corresponding existing card. Fall clips need one-shot timing and differently named events. Walk and idle need their own first comparison against the old GLB-based stacks and may wait for a stacked GLB adapter. None requires a player equipment system to prove the exporter.

For the later tool discussion, retain the authored `Spade` attachment to `DEF-hand.L` and its tool-local strike tip. A future source contract can name a primary grip, strike tip and optional support-hand anchor in tool-local coordinates, with explicit attachment bone and transform. Derive their positions from the existing evaluated bone-parented meshes and the per-pose grip data in `verify-shovel.json`. Decide then whether the support anchor is a validation point or drives a grip constraint. Keep the approved rig and action as authored in the proof, with no skeleton retargeting or runtime swapping.

Claude review should establish whether opening the self-contained scene fits the existing Blender boundary with a small, testable change. The archived bake establishes that Blender can evaluate this asset directly. If supporting that input would require broader architectural changes, bring the specific cost and the GLB preparation alternative back to the owner. The grip contract and additional clips can wait until the first shovel proof.
