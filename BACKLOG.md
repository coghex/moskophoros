# Review backlog

## Stacked-sprite export

On 2026-12-26 the owner extended the first proof to a walk and an equipped
ground swing. The owner approved offline voxelization in Moskophoros, both
input formats and the worker's bundled geometry library. Keep consumer
packaging and rendering outside this tool. See
[decisions D-1 through D-4](docs/stacked-sprite-export-proposal.md#decisions).

**Design review.** Claude, class S, requested changes in rounds 1 and 2.
The revisions resolved the walk import profile, bone-parenting hazard,
toolchain, sampling, geometry, material order, script and driver rules,
attachment placement, recipe and validation boundaries. Claude approved
round 3 on 2026-12-26. The [reviewed spec](https://github.com/coghex/moskophoros/blob/bbf1dfc92ec3834f1e99a9fa5c78430882238426/docs/stacked-sprite-export-proposal.md)
is at `bbf1dfc92ec3834f1e99a9fa5c78430882238426`. Follow-up clarifications
at `d5c6be8a06c8604f671e1c671e38432a690e711a` define the refusal scope,
native root limitation, digest order and precise sampling arithmetic.

**Experiment.** [Issue #180](https://github.com/coghex/moskophoros/issues/180)
and [pull request #181](https://github.com/coghex/moskophoros/pull/181),
opened at `c506183cdf5f39ae939318f3fd6629799976168f`.
The implementation at `2587c0b0cf9e58e5f7d59a56d0fe7f5c9ef2179d`
addresses Claude's first code review on reflection, scene evaluation, driver
validity, external caches, replay and budgets. Code head
`efaab729f600c62b406ae573a3d33fd233dd7002` addresses the
second review's touching faces, socket tracking, material binding and
instance handling. The guide reassessed the stalled reviews. Revision
`f8f918333e4a4fc6482ff7a058dc6f022e8ca4ae` includes a signed triangle
sweep, checks on marker constraints and attachment material names,
the [experimental schema](docs/stacked-sprite-export-proposal.md#d-6-reserve-the-stable-format)
and additional acceptance fixtures. Code revision
`cf673c7899cf5a895272b6070b134dccf4964b4c` also addresses the guide's
edge case at exact sample centres. The [evidence](docs/stacked-sprite-proof.md) covers all eight required files
and 32 additional files in the stock bake.

On 2026-12-26, after the exit code table was updated, Claude Fable 5.2
in `mosk-guide` [approved the final revision](https://github.com/coghex/moskophoros/pull/181#issuecomment-8100295564)
at `79d8759921d695824953e48c5f73bd9eb68335a3`. All required checks passed.
The experiment [merged](https://github.com/coghex/moskophoros/commit/c20ad5f20fdbd7a7c582bd64f5d32ed39957fb36)
under [decision D-5](docs/stacked-sprite-export-proposal.md#d-5-merge-the-experiment-after-independent-review)
and closed issue #180.
Native rendering, owner visual acceptance and consumer handoff remain open.
