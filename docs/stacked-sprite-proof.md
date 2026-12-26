# Offline acolyte comparison

**2026-12-26 · Experimental export, [issue #180](https://github.com/coghex/moskophoros/issues/180).**
Tested exporter `fbb81987af7bdf2c9984c3a70e332c67ff214923` on macOS with
Python 3.14.8, NumPy 2.5.3, Pillow 12.3.0 and the
[supported Blender](design.md#supported-blender-version). Reference inputs
and the original bake are identified in the
[baseline](stacked-sprite-export-proposal.md#verified-current-state).

**All eight packaged files matched the checked-in files byte for byte.**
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

## Checks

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
- This tests two clips and a browser renderer. Native game rendering,
  other assets, production rollout and owner visual acceptance remain open.
  The consumer checkout and its regeneration path are unchanged.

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

The owner's local bundle includes the two recipes, reference and candidate
packages, adapter, geometry records and offline viewer. Run its
`reproduce.sh` with the checkout path to repeat the comparison. Public
synthetic checks run with `.venv/bin/pytest tests/test_volume.py tests/blender/test_stacked.py tests/blender/test_bone_parented.py`.

## Matching SHA-256 digests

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
