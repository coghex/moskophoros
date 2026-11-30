# Review backlog

## Stacked-sprite export · awaiting Claude design review

**Wednesday evening, 2026-12-02 (Pacific).** The owner asks mosk-manager to have Claude review the [stacked-sprite export proposal](docs/stacked-sprite-export-proposal.md) before assigning implementation. The first asset is the existing Widdershins ground-level shovel swing, `dig_ground`. The owner favors reading its self-contained `.blend` directly if the implementation is straightforward. The spec and its proposed CLI are still drafts.

1. **Check the input boundary.** Compare the proposed stacked-only Blender input with V-3 and the existing Blender subprocess. Decide whether the rig, tool, action properties, and strike marker can be read through that boundary with bounded changes. Identify any decision needed from the owner. [Vision](docs/vision.md) · [Current design](docs/design.md)
2. **Check who owns each output.** Moskophoros should supply generic posed slices and their material and normal data. Widdershins should supply its recipe, ramps and game packaging. Check that the proposed options, manifest, replay and failure behavior preserve existing directional exports.
3. **Check the proof and the PR size.** Use the reproducible four-file baseline in the proposal. Require an observable test for model-space lighting, camera rotation, blade coverage and contact on pose 7. Distinguish what Moskophoros can test on its own from the Widdershins Vulkan comparison. Recommend any split needed to give the first contributor PR one verifiable outcome. Equipment attachments and the other animations are follow-ups.

Record the verdict, reviewed spec commit, and required changes here. If implementation later produces a PR, append its URL and head commit to this entry. The owner wants the implementation to stop at the PR stage for Claude code review.

**PR** — none opened.
