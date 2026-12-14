# Approval Equivalence & Separation Review (`F-B4-6` and `F-B4-46`)

**Decision & Scope Anchor:** `docs/verification/owner-decisions.md`, `src/resource_librarian/broker.py`, `src/resource_librarian/tools/authoring.py`, `src/resource_librarian/tools/sessions.py`, `src/resource_librarian/geo_service.py`.

This record compares `CLOSEOUT:F-B4-6` (offering promotion confirmation) and `CLOSEOUT:F-B4-46-EDIT-GRANT` (`edit_note` session grant vs. tainted-turn downgrade) across every authorization dimension and keeps `CLOSEOUT:F-B4-46-GEO-SOURCES` explicitly separate.

---

## 1. Side-by-Side Comparison: `F-B4-6` vs `F-B4-46/edit-grant`

| Dimension | `CLOSEOUT:F-B4-6` (`promote_offering`) | `CLOSEOUT:F-B4-46/edit-grant` (`edit_note`) | Equivalent? |
|---|---|---|---|
| **Tool & Effect** | `promote_offering` — canonical publication of a staged offering (`sessions.py`) | `edit_note` — `effect="vault_write"`, `scope="session"`, incremental edit to `Notes/` or `Projects/` (`authoring.py:307-349`) | **No** (canonical publication vs. working note edit) |
| **Principal & Authority** | Session contributor (`contribute`); reserved person confirmation (`kind="confirm"`), non-delegable without explicit publication commission | Session contributor (`contribute`); subject to `PermissionBroker._policy` (`allow` / `ask` / `deny`, session grant `(session, "edit_note")`) | **No** (reserved exact confirm vs. session policy) |
| **Target Object & Revision Precondition** | Immutable staged offering ID (`offering=<offering_id>`) pinned after independent Oracle claim review (`_review_claims` / held-claims gate) | Existing Librarian-writable note path resolved via `resolve={"note": "note"}` + `_edit_note_intent`, protected by `revision` conflict check (`PreconditionChangedError` / `DOCUMENT_ACTIVE`) | **No** (staged draft identity vs. live note revision) |
| **Exact Arguments / Digest** | Exact `offering` draft hash + reviewed `claims` & `summary_review`; modified content invalidates prior confirm | Exact `note`, `section`, `text`, `mode` (`append`/`replace`), `fields` (excluding `PROTECTED_FIELDS`), `revision` | **No** (different schemas and digests) |
| **Session Reuse vs. Per-Call Confirm** | Never granted for a whole session; `broker.py:243-245` enforces `"allowed (exact offering confirmation required)"` on each distinct offering promotion | Clean turn: clicking `"Allow for this session"` stores `(session, "edit_note")` in `broker._session_grants` (`broker.py:186,195-196`) so clean subsequent edits proceed without re-prompting. Tainted turn: when `_publication_review` carries third-party/generated `review_sources` (`broker.py:246-248,268-274`) without `commissioned_publication`, `broker.check()` forces `verdict = "ask"` (`allow_once` downgrade) and attaches `taint_sources` | **No** (session grant applies only to clean `edit_note` turns; tainted turns & promotions always ask per exact payload) |
| **Durable Vault Effects** | Writes `Offerings/<topic>/<title>.md`, updates offering index entry, closes publication gate | Mutates single target note in `Notes/` or `Projects/` via coordinated writer, records `"edit_note"` operation entry | **No** |
| **Recorded Broker / Commission Decisions** | Reserved decision (`RESERVED_DECISIONS`); generic workflow/session blanket grants never authorize promotion; verified in Playwright + Broker (`BRANCH-EXACT-APPROVAL`, `BRANCH-UI-JOURNEYS-450`) | `edit_note` broker decision recorded as `"asked: ..."` or `"allowed (auto mode)"` / session grant; cannot escalate into `Sources/` or `Offerings/` writes | **No** |

---

## 2. Separation Ruling

1. **`F-B4-6` and `F-B4-46/edit-grant` MUST remain separate non-equivalent gates.**
   Granting `edit_note` for a clean session must never bypass `promote_offering` confirmation (`broker.py:243`), and tainting a turn (`_publication_review` non-empty in `broker.py:246-248`) must downgrade `edit_note` back to per-call `"ask"` rather than silently reusing `(session, "edit_note")`.
2. **`CLOSEOUT:F-B4-46-GEO-SOURCES` remains strictly separate (`geo_service.py:154-170`).**
   Under `docs/verification/owner-decisions.md`, Geo-Grapher directory browsing (`GeoService.browse_roots()`) is restricted exclusively to folders explicitly attached in `projects.state(vault)` while `enabled` is true. It shares neither target paths nor permission grants with `edit_note` or `promote_offering`.
