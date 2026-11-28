**Security/semantic risks (design-only review):**

- **Capability replay across bindings:** A bearer capability bound to "accepted process/manifest/inputs/folder" must be checked against the *current* live state, not just at grant time. If any binding (e.g., folder contents, input hashes, manifest) changes after issuance, the capability must fail closed; otherwise a stale grant authorizes execution against mutated context.

- **Digest-to-question binding race:** Binding a consolidated question to a "live-state digest" requires the digest to be computed atomically with the answer recording. If state can change between digest computation, answer, and authority handover/retirement, the recorded answer may not correspond to the state the human actually authorized.

- **Hash-only capability storage and revocation lag:** Storing capabilities by hash prevents recovery of the raw token but means revocation must be checked synchronously on *every* dispatch, including in-flight background model calls already accepted. Otherwise a revoked capability's queued work still executes.

- **Attribution vs. authorization conflation:** Caller display names being "attribution only" is correct, but any code path that logs, displays, or transmits the display name must never feed it into authorization decisions or capability derivation — a predictable or attacker-chosen display name must not influence access.

- **Human-only decision enforcement at the boundary:** Reserved decisions must be structurally unreachable by tool/model dispatch, not merely filtered at the decision point. If the tool/decision sets are expressed as allow-lists with any wildcard or "default-allow" fallback, a new or mispriced tool could reach a reserved decision before the fail-closed pricing check applies.

**Assumptions:** No source access; review is of the stated design only. **Deterministic tests for the integrator:** (1) mutate a bound input after grant and confirm dispatch fails closed; (2) revoke mid-flight and confirm queued