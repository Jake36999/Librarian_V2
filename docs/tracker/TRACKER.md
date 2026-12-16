# Work tracker

Generated from `items.json` and `../verification/requirements.json` by `render.py`; do not edit by hand.
Items record work and flags with their source. Policy lives in [Owner decisions](../verification/owner-decisions.md).

**By status:** open 8, waiting owner 3, held 4, deferred 2, done 2

## Milestones

| ID | Item | Status | Milestone | Source |
|---|---|---|---|---|
| M-2.9.9 | Paid r3 live acceptance campaign | waiting owner | 2.9.9 | Owner decisions, 13-16 Dec 2026 (docs/verification/owner-decisions.md) |
| M-3.0.0 | 3.0.0 freeze, Owner signing and tag | open | 3.0.0 | Consolidation plan milestones; Owner: v3 tag waits until regressions are addressed |

- **M-2.9.9:** Six sustained successes (REX-07 x3, LH-2 x1, LH-3/two-file Development x1, GA-08 x1); short families 5/5 consecutive. Budget: $6.00 working target, $15.00 hard ceiling, $3.00 DeepInfra reserve outside campaign spend. Paid runs start only on the Owner's go.
  Blocked by: PRE-01, PRE-02, PRE-03, PRE-05, PRE-06.
  Ledger requirements still to close at 2.9.9: 30 (12 open, 18 built, not yet qualified).
  GA:GA-05, GA:GA-08, GA:GA-12, GA:GA-13, GA:GA-14, GA:GA-16, GA:GA-23, XAUDIT:AC-01, XAUDIT:AC-02, XAUDIT:AC-03, XAUDIT:AC-04, XAUDIT:AC-05, XAUDIT:AC-06, XAUDIT:AC-07, XAUDIT:AC-08, XAUDIT:AC-09, XAUDIT:AC-10, XAUDIT:AC-11, XAUDIT:AC-12, XAUDIT:AC-13, XAUDIT:AC-14, XAUDIT:AC-15, ARCH:ARCHMAP-03, REX:REX-07, REX:REX-10, REX:REX-11, REX:REX-18, CLOSEOUT:F-B4-41, CLOSEOUT:F-B4-53, CLOSEOUT:F-B4-57.
- **M-3.0.0:** Follows M-2.9.9. Freeze the commit, final build and smokes, Owner signs and tags. No merge or tag without Owner sign-off.
  Blocked by: M-2.9.9.
  Ledger requirements still to close at 3.0.0: 5 (5 open, 0 built, not yet qualified).
  GA:GA-20, GA:GA-24, ARCH:ARCHMAP-18, BCR:BCR-13, BCR:BCR-16.

## Operations and held items

| ID | Item | Status | Milestone | Source |
|---|---|---|---|---|
| PRE-01 | Close the offline 2.9.9 ledger work before any paid round | open | 2.9.9 | Owner, 16 Dec 2026: all work completed before paid test rounds; ledger requirements.json |
| PRE-02 | Confirm Core's native code intelligence replaces the external toolchain | open | 2.9.9 | Owner prompts in the Gemini session review (docs/Development transcripts/gemini-session-transcript review.pdf), prompts 18-20 |
| PRE-03 | V3 builds without referring to V1 or V2 (retirement map) | open | 3.0.0 | Owner prompts in the Gemini session review (docs/Development transcripts/gemini-session-transcript review.pdf), prompt 22; BCR:BCR-16 |
| PRE-04 | Second pass on items carried forward without re-audit | done | 2.9.9 | Owner prompts in the Gemini session review (docs/Development transcripts/gemini-session-transcript review.pdf), prompt 7 |
| PRE-05 | REX-20 and REX-21 deliverables | open | 2.9.9 | Second pass, docs/verification/second-pass-20261216.md section 3 |
| PRE-06 | Finish the orchestration map's contract fields | open | 2.9.9 | Second pass section 4; ChatGPT architecture-map.md sections 4-5 |
| OPS-01 | Merge codex/checkpoint-1-v291 into master | waiting owner | 3.0.0 | Standing boundary: no merge or tag until Owner sign-off |
| OPS-02 | Folder-card backlog on D: and Parallax | held | post-2.9 | Owner, Session C: 'skip for now, but flag the issue as still present' |
| OPS-03 | Point D: and Parallax at the current Geo runtime | held | post-2.9 | Owner, Session C: 'flag it with the folder card issue' |
| OPS-04 | Remove D:'s stale F: content root | deferred | post-2.9 | Owner, Session C: 'Leave it, fix post-v2.9' |
| OPS-05 | Three dirty worktrees kept after archiving | held | post-2.9 | Session C record (G:/Librarian-work/v3-closeout-2026-12-09/progress.md) |
| OPS-06 | Geo main has diverged from feat/per-library-service | held | post-2.9 | Owner, Session C: 'Leave main as is' |
| OPS-07 | Reconcile GA-24's ledger disposition with Option 1B | done | 2.9.9 | Owner ruling 15-16 Dec 2026 vs docs/verification/requirements.json GA:GA-24 |
| OPS-08 | Studio Track UI has no home | waiting owner | post-2.9 | Second pass section 1; Owner ruling 10 Dec 2026 (Studio UI is plugin scope) |

- **PRE-01:** Offline items still open at 2.9.9: XAUDIT AC-01..15 scope and evidence reconciliation (AC-10 read_evidence and AC-11 Source Log are already settled by Owner rulings: audited-only, and Source Log retired, so they need closing, not work); AC-06 B6 artifact-identity trace; GA-16 offline end-to-end brief; REX-18 semantic integration check; ARCHMAP-03 caller check. GA-08 and GA-12 dispositions still say their offline ladder/WS7 checks are pending although WS3/WS7 receipts exist; refresh them. Add PRE-05 and PRE-06 from the second pass.
- **PRE-02:** Owner: code intelligence is central to Core (repository scanning and ingestion, workflows, context passing) and Core must not depend on an external Aletheia/ToolSet folder. Native pieces exist (repository_analysis, project_scan pinned snapshots, project_map paging, DIK records, native dispatch packets, the GA-08 ladder rungs), but no ledger row checks them as a whole against the toolchain's snapshot role. Map toolchain capabilities to native code and record gaps; ask the Owner whether a compiled snapshot export is required.
- **PRE-03:** Owner: V3 is complete only when it no longer needs V1 (Resource Library) or V2 material for its construction, so both can be retired without losing features. BCR-16's integration and retirement map is open; its offline part (every historical capability mapped to a V3 destination, PORT-REVERSE-RETENTION-295) should be finished before paid rounds.
- **PRE-04:** Done 16 Dec 2026, recorded in docs/verification/second-pass-20261216.md (event PRE04-SECOND-PASS-20261216). The Owner rated ChatGPT's campaign solid; the pass confirms it: all 45 audited refs are archived and represented except the Studio Track UI (OPS-08); REX-16 re-run 199/199; ChatGPT's orchestration map steps 1-5 are the five implemented contracts. Outstanding work moved to PRE-05 and PRE-06.
- **PRE-05:** REX-20: write objective, prerequisite and smallest acceptance scenario for topic bootstrap/regrouping and Obsidian rollout coverage; trace what 'retention' meant in sources S2/S4/S5/S9. REX-21: record discovery, failed retrievals, preparation, reused context and unmetered Tier-0 effort per accepted task so the deferred 72-run study has its instrumentation.
- **PRE-06:** Add callable and result states to the offer trace, and error envelope and review outcome to invocation receipts. The Core side of a Studio handshake is the remaining map step 5 item; Studio's own manifest needs work in the Studio repository, which this campaign does not edit.
- **OPS-01:** Branch is pushed and carries the 2.9.1 and 2.9.5 consolidation; master is at 2ff29ed (v2.9.0).
- **OPS-02:** The candidates are the legacy backlog (inherited/exclude cards), not scanner over-flagging; the Session C over-flagging diagnosis was wrong. No production caller prunes the backlog (GA-10). Card moves on real libraries need the Owner's yes.
- **OPS-03:** Both libraries still run Geo 0.2.0. The scripted geographer.json repoint was refused by the permission check; there was no app control for a library's Geo runtime then. Check whether GA-18 runtime selection on the branch now covers it.
- **OPS-04:** There was no content-root detach in the app. Check whether the WS2 detach work on the branch now covers it.
- **OPS-05:** park-worktree, evi95-geo-status-fix and work-tickets-20261203 were archived to E: and kept in place; removal needs the Owner's word.
- **OPS-06:** Geo main carries 2d46b0b, which feat/per-library-service (1b7e922, tagged v0.3.1) lacks. No force-push.
- **OPS-07:** Done 16 Dec 2026: GA-24's disposition no longer lists an OpenAI+Anthropic L3 release-lead qualification at 2.9.9 and now cites the Option 1B ruling (OWNER-CORRECTION-20261216) and the 2.9.5 signing rehearsal (MILESTONE-295-OFFLINE-GATE). No other disposition carried the stale wording.
- **OPS-08:** studio_view.py, Tracks and Videos UI and their tests (feat/studio-track-ui, aeefb5efc) exist only in the archived branch and bundle: not in Core (by ruling) and not yet in the Digital Studio repository. Porting them to Studio needs work in that repository.

## Flags

| ID | Item | Status | Milestone | Source |
|---|---|---|---|---|
| FLAG-01 | Session desync after an app update lost agent memory notes | open | process | Owner, 16 Dec 2026 |
| FLAG-02 | Agent-written text surfacing as design or policy | open | process | Owner, 16 Dec 2026 review of the bundle-and-review and policy-extraction transcripts |

- **FLAG-01:** Earlier sessions desynced after a recent update, and most project memory notes listed in the index went missing from disk, so corrections the Owner had made stopped carrying over. The Owner keeps development transcripts under docs/Development transcripts on D:, and those are the recovery source. Memory notes for tiers, roles, keys, harness and spend were rewritten from the transcripts and confirmed rulings on 16 Dec 2026. Other lost notes survive only as one-line index summaries until they are rebuilt.
- **FLAG-02:** Past or agent-proposed choices, architecture and restrictions were being treated as current rules. Repeated Owner corrections: agent tiers (Tier 0 outside agents; Lead 1, Scribe 2, Clerk 3; 'lead' means whoever acts for the Owner), roles and service assignments, models assigned not pinned, API key availability, the adaptive harness, spend limits, Geo-Grapher is not a ToolSet replacement, and the folder-card diagnosis. Authority order: Owner decisions, then specs, then code; agent reports are never policy.

## Research tickets

| ID | Item | Status | Milestone | Source |
|---|---|---|---|---|
| RES-01 | Memory compression and an agent 'sleep phase' for consolidation | deferred | post-3.0 | Owner, 16 Dec 2026 |

- **RES-01:** Research memory-compression methods and the recent Google paper on giving agents a sleep phase (cited by the Owner; not yet located or read, so unverified) as a fix for FLAG-01. Delegate to a separate session, or raise it as a ticket for a Librarian agent once the system is stable.
