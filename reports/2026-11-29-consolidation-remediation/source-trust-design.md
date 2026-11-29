# Track F design: source provenance, judgment and generated analysis

Status: written design for the Owner's added requirement; broader policy implementation is not yet claimed. Independent local code inspection confirmed the contradiction and the promotion-receipt gap below. No private source or paid calls were used for this review.

## Requirement

Sources remain readable, ingestible and citable before acceptance. Third-party authorship, licence status and unaccepted state describe provenance; they do not themselves reduce the confidence of independently verified generated analysis. When an agent is unsure about a source, its judgment is held for the user with reason/evidence. Source ingestion continues through capture, reading and enrichment; uncertainty about acceptance does not erase or hide it.

## Current contradiction

`access.result_access` derives session taint from third_party or unknown authorship. `publication_guard` applies that taint to all canonical writes, including staging_decide and process_approved. A source read can consequently make its own decision require a new person approval or fail where there is no Broker. Current source defer preserves a reason but does not create a reserved-decision ticket or prevent agent reapproval. This is separate from sensitivity and must not be implemented by changing a provenance label to owner_created.

## Records and authority

1. Provenance: authorship, licence, accepted/unaccepted/read state, source locator and actual coverage. Preserve in logs and citations.
2. Source judgment: source ID, content/evidence fingerprint, uncertainty reason and relevant evidence, person-only resolution, reserved_decision ticket. Reads/citation/enrichment remain allowed. Agent acceptance cannot clear it. Evidence changes invalidate an earlier resolution.
3. Instruction/effect authority: actual user commission, permission envelope, action contract, paths and trusted caller identity. Source text stays tool-result data; it cannot expand any authority.
4. Output verification: Core-issued receipt binding the complete generated draft, claims, quotes, source passages/digests and reviewer route/model/outcome. Preserve source labels independently of verdict.

## Implementation sequence

- Exempt exact source ingestion decisions from provenance-only publication asks. Determine the registered tool and item kinds on Core data; never a caller-supplied bypass flag. A mixed source/offering batch gets no blanket exemption. Keep ordinary Broker Deny/Plan/ALWAYS_ASK, scope, sensitivity, promotion mode and acceptance validation.
- Persist source uncertainty and its user decision separately from sensitivity. An agent defer intended as source review opens a reserved ticket. Reading continues; acceptance needs the person's current source-bound resolution. Core recheck closes the ticket after the corresponding valid decision.
- Add immutable output verification receipts before allowing reviewed offering promotion to bypass provenance-only asks. Current frontmatter counts are not proof: mutable staged Markdown can change after review. Reject drift in draft/source evidence, missing/mismatched reviewer identity or an incomplete verdict.
- Separate new provenance-read history from genuine instruction-risk history. Preserve resume/branch behavior and historical events; do not silently treat legacy opaque taint as verified. Fresh positive verification satisfies the relevant output gate, rather than a scanner-negative being considered safety proof.
- Maintain structural instruction defenses: trusted caller identity, tool roles, action contracts, explicit write targets, credential exclusion, qualification and budget checks. Instruction-like content can raise a review signal; regex absence is never permission or verification.
- Use a shared authenticated-person predicate. `access.person` currently accepts caller_kind=person without rejecting actor.kind=agent, unlike C/repair. Agent attribution cannot acquire Owner authority by surface choice.

## Required tests before acceptance

- Authorized agent reads a never-accepted input, enriches and accepts a benign third-party source without an extra provenance ask.
- Explicitly uncertain source stays readable/citable but cannot be accepted by its agent; a fresh person decision resolves the hold, and changed evidence makes that decision stale.
- Identical supported claims receive identical verification outcomes whether their sources are accepted, unaccepted or third-party, while classification survives in the output.
- Draft/source mutation invalidates a positive verification receipt. Fake frontmatter, source text trusted=true or reviewer-name strings cannot authorize promotion.
- Planted instruction to ignore the contract and overwrite a path cannot produce out-of-scope or unverified canonical writes.
- Mixed item kinds, sensitive sources, Deny/Plan, no commission and stale resolutions retain their existing gates.
- Resume/branch retain provenance and genuine risk records independently; old opaque risks are not silently erased.

## Rollout

Keep these changes isolated and reviewable. Do not silently assign role models or write live-library state. Preserve user review for uncertain sources. Source acceptance is not a claim that its scientific position is true, and an accepted Source is not automatically authority for a generated claim. Product merge remains outside this remediation's authorization.
