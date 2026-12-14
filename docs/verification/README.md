# Verification ledger

Start with [status](STATUS.md), [requirements coverage](requirements.json), [Owner decisions](owner-decisions.md), [policy reconciliation](policy-review.md) and the [selective-port inventory](selective-port.md). Append uniquely identified events to `events.jsonl` with source digest and locator. Validate cited original sources, commits, wheels, drivers, fixtures, proof-class fields, and invalidation dependencies before carrying any proof forward. Preserve historical failures and supersede by appending new events. Unknown historical fields remain unrecorded; an index cannot confer acceptance.

Run `python docs/verification/validate.py --render` after appending and `python docs/verification/validate.py` to verify `STATUS.md`, `requirements.json`, `events.jsonl` schema/proof-class identities, and available source hashes. Missing external or archived sources are reported as unavailable and marked unverifiable in the projection. A stale `OWNER-CP1` source is marked `STALE; NON-AUTHORITATIVE` without rewriting historical events, and active requirements must reference a non-stale active decision or proof event (`DECISION-CP1-20261213` or later).

Use `--impact PATH...` or `--git-diff RANGE` (with optional `--require-covered`) to evaluate deterministic dependency impact across `scopes.json` (`production`, `contract`, `prompt`, `offer`, `ui`, `packaging`, `fixture`, `route`, plus `docs_only`). Unmapped paths fail closed as `UNCOVERED`. Use `--uncovered` to confirm zero unaccounted IDs or sources across `source-inventory.json`.

An event may cite `git:<40-character-commit>:<repository-relative-path>` as its source. The validator hashes the committed blob bytes rather than the working tree, rejecting mutable refs such as `HEAD`.
