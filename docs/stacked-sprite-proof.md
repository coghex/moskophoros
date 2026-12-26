# Offline acolyte comparison

**2026-12-26 · Experimental export, [issue #180](https://github.com/coghex/moskophoros/issues/180).**
Tested exporter `cf673c7899cf5a895272b6070b134dccf4964b4c` on macOS with
Python 3.14.8, NumPy 2.5.3, Pillow 12.3.0 and the
[supported Blender](design.md#supported-blender-version). Reference inputs
and the original bake are identified in the
[baseline](stacked-sprite-export-proposal.md#verified-current-state).

**All 40 files in the ten-clip stock bake matched the checkout byte for
byte.** The required walk and shovel proof accounts for eight of those files.
The supplementary comparison below covers the remaining 32.

Both the exporter and comparison adapter used the provisional
`moskophoros.stacked/0` schema. The adapter checked the schema before
packaging. The format decision did not change any consumer files.
The comparison ran after the fix for a surface split exactly at a
column centre. Both row and column fixtures reproduced a hollow box
before the fix and passed with the revised bounds.

## Walk and equipped shovel

Moskophoros evaluated the models, applied the attachment, voxelized each
pose and wrote the material and normal images and a generic manifest.
An external adapter copied those two images unchanged, built the colour
ramps from the consumer's style inputs and translated the manifest into the
consumer's metadata. The exporter had no access to reference data through
its arguments. The comparison read the reference files after packaging.

| Clip | Input | Poses | Grid per pose | Result |
|---|---|---:|---|---|
| Walk | Binary glTF, compatibility bone profile | 6 | 22 × 20 × 45 | 4/4 identical |
| Ground dig | Native action and separate spade | 12 | 24 × 31 × 48 | 4/4 identical |

The contact event occurred at pose 7, 0.875 seconds into a 1.5 second loop.
The tool tip was within one micrometre of (0, −0.73, −0.08) metres.
Blender reported the embedded rig interface text as disabled.

### Checks on the two required clips

- Instrumenting the original baker immediately before voxelization gave
  matching geometry digests on all 18 poses. The walk uses the explicit
  `BLENDER` compatibility profile. The default remains `TEMPERANCE`.
- A second export and a settings replay matched all three generic files
  on both clips. Decoding identical capture records with NumPy 2.3.4 and
  2.5.3 gave identical material and normal arrays on all 18 poses.
- Each packaged file passed a direct byte comparison against the consumer
  checkout. All six images also had zero differing decoded pixels.
- An independent browser viewer drew both packages at five camera angles
  per pose. All 90 comparisons had visible content and zero differing
  pixels. The contact control stopped on sample 7.

## Complete stock bake

The same exporter reproduced the other eight clips using automatic atlas
layout, the declared tool collection and each action's authored timing.
The consumer adapter translated gameplay markers from the original action
metadata. It preserved an unused Granite slot for falls by mapping material
names to the consumer palette. Without this mapping, the three fall clips
matched normals but differed in material indices, ramps and metadata. This
rule belongs to the consumer and does not appear in Moskophoros.

| Clips | Poses | Packaged files identical |
|---|---:|---:|
| Walk | 6 | 4/4 |
| Ground dig and two raised strikes | 36 | 12/12 |
| Three pickaxe strikes | 36 | 12/12 |
| Fall start, loop and landing | 16 | 12/12 |

All 94 geometry digests matched before voxelization. All 40 packaged files
matched by direct comparison. The SHA-256 of the sorted runtime receipt
was `159bd1777b49a430cdff1d6f3f3cdc28185607eb5b431603df53e3994eec7130`,
the original baseline. Five views per pose produced 470 matching browser
comparisons. A negative control reversed the candidate normals at impact
and changed 592 pixels in the normal view.

The comparison covers the ten runtime clips from this bake. The separate
idle recipe, native game rendering, other asset families, production
rollout and owner visual acceptance remain open. The game checkout and
its regeneration path are unchanged.

## Reproduction

Use a clean environment installed from the tested revision. Set `inputs` to
the private comparison bundle's input folder and `out` to a fresh directory.
The recipes use 24 cells per metre, zero pivot, a support plane at zero
and counted loops at eight poses per second. Both use the original model
and rig files from `assets/mining/source/043`. Keep these files outside Git.

```sh
mkdir -p "$out"
.venv/bin/moskophoros --capture-mode stacked --config "$inputs/walk.yaml" \
  "$inputs/acolyte.glb" --output-dir "$out/walk"
.venv/bin/moskophoros --capture-mode stacked --config "$inputs/dig_ground.yaml" \
  --attachment "$inputs/spade.blend" "$inputs/acolyte-actions.blend" \
  --output-dir "$out/dig_ground"
```

The local bundle at `~/Documents/Codex/2026-12-26/moskophoros/stacked`
includes the two recipes, reference and candidate
packages, adapter, geometry records and offline viewer. Run its
`reproduce.sh` with the checkout path to repeat the comparison. Public
synthetic checks run with `.venv/bin/pytest tests/test_volume.py tests/blender/test_stacked.py tests/blender/test_bone_parented.py`.

## Matching SHA-256 digests for the required clips

| Clip | Runtime file | Reference and candidate |
|---|---|---|
| `walk` | `stack.json` | `c6afffe46ecbc97ef5563cda1ee76d4d344eb9f9c9014ced45012782ac9a2d5b` |
| `walk` | `material.png` | `c2aa90e69a2ebdd2e438cf22bb96d4f05eef71b387d35ac354a91d31fee92edd` |
| `walk` | `normals.png` | `8512c9df411a3a10f6de622cddc53eabc07ea44eca6f778be08b697c4b6a3606` |
| `walk` | `ramps.png` | `ddac4da084d508ca1fe8d59976cc191674aad666668bcd92f66dab1a3fb32f67` |
| `dig_ground` | `stack.json` | `f3b880f588c0bf5fecda677bbce27bc3de10eed13b0652857a13043d3285b756` |
| `dig_ground` | `material.png` | `648b95ddc9900c0fff0ff705f845609761530205c61cad3d47b7c9c6579ae96d` |
| `dig_ground` | `normals.png` | `083b4ca02540586fb7732fae843fbb6ecfc445f8b1c91f9fb1cb523ad03e8b98` |
| `dig_ground` | `ramps.png` | `c659108da2a1d2a4be18f3c8311483373b22d14a32ac5aeb1f78199b7e86c244` |

## Expected geometry before voxelization

These values come from the instrumented reference baker. The candidate
manifest stores one digest for each corresponding pose.

| Clip | Sample | SHA-256 |
|---|---:|---|
| `walk` | 0 | `faa4e185e942c5cfc8cf82e79451234ef77aa3163f9c87e729ad9cdda2fab58c` |
| `walk` | 1 | `8171ed1788527c5b1d3e3ff61201bb184f55e2f440396398b56032d8b0603bc1` |
| `walk` | 2 | `584ea159eabd18667c6e54f7e94d09fda9f12c49e413a00869dd1f4ea87883cb` |
| `walk` | 3 | `86a14abb8c314d2e2b101a1d56d51782fec1c56fec466fecb4c25375c8660ce8` |
| `walk` | 4 | `2af3e535b1e9aef33e55770ca981e05cad3f237a3c7bea237a2cb3a5bf444c54` |
| `walk` | 5 | `231f8a3b4e37dfd507b526622d94ae953712227d1d3d36a6605398c5872959e5` |
| `dig_ground` | 0 | `808fc8488e138219092347ff3b645a5b02207b87519812934d47c8f4ac5753af` |
| `dig_ground` | 1 | `6d950c30f533dcde521c7d04982f2f26fac5578ea15e4bf96c690d30dc028527` |
| `dig_ground` | 2 | `9076a17a90309aec155880a3a788bf82f0c9f1e75bcf78b81bac3728e6c572cf` |
| `dig_ground` | 3 | `a302f29c089d6a3d425332845d1f2382536ca018fd1b6f6c135f3abf39eec95f` |
| `dig_ground` | 4 | `2f33e4510bfd0f582aae123f9ea982a3967846a0d56789bd88a096696ecdbc15` |
| `dig_ground` | 5 | `6fc423a6f50187a6ad8fafca590a9d7b0d9c909384bbd3115af9de0adb47803f` |
| `dig_ground` | 6 | `1a556903e7752149a6bf0945282445562f633f3a2bcf0222f24347e60c1b6258` |
| `dig_ground` | 7 | `170508220f156e10bf3162e7375e23467d7fc50409b8277a2bc5cb83e20fc6bd` |
| `dig_ground` | 8 | `6aeb09156c701828cfe27b246526b29d4a7923ccd19e0da9761e067b1c1b01cf` |
| `dig_ground` | 9 | `823978a399391aafe917671ea24af5b97601ebec1200e031263920812c5efa13` |
| `dig_ground` | 10 | `bb6f2b48a335987c5bbe10b63903cb8fdad4523f55c5634d48fe9e67fffc872f` |
| `dig_ground` | 11 | `a607d219d2892d8aa6ea510215ee2a7b49ccc87ce395413f624ce88b40897b95` |
