# Second pass on items carried forward without re-audit (PRE-04)

Owner request, 16 December 2026: complete the second pass on the 24-branch dispositions, REX-16, REX-20..22 and ChatGPT's orchestration consolidation before PRE-01..03 and any paid round. The Owner's assessment: ChatGPT's 30-hour iterative campaign was solid work. Sources: the four transcripts named by the Owner (`Antigrav librarian v3 preparation review closing transcript.txt`, `chatgpt librarian v3 preparation review transcript.txt`, `chatgpt librarian v3 preparation transcript short.txt`, `chatgpt librarian v3 preparation transcript.txt`), `reports/2026-12-06-branch-review/` on D:, and ChatGPT's `architecture-map.md` (G:/Librarian-work/2026-12-05-system-review). Candidate checked: `codex/checkpoint-1-v291@64b7240`. No paid calls.

## 1. Branch dispositions (BCR-05/09/11/16)

Method: all 45 refs in `branch-audit.json` (6 Dec) were fetched from the verified all-refs bundle (`E:/Librarian-archive/v3-final-2026-12-11/librarian-all-refs.bundle`) into a scratch repository and compared with the candidate by ancestry and `git cherry` patch equivalence; refs with unrepresented commits were then compared file by file.

- **All 45 tips are present in the archive.** 29 refs are ancestors of the candidate or fully patch-equivalent (including `analysis/2026-12-01-deep-analysis`, `adapter-closeout`, `wave4-pre-rebase`, `work-tickets`, `evi95-geo-status-fix`, `phase8-*`, `phase67-*`, `geo-per-library-service`, `master`, `v2-unified-plan`, `public/master-curated`).
- **e2/base and e2/run (12 refs):** benchmark experiment commits, not in the product by design (BCR-11). Preserved in the bundle.
- **feat/deepinfra-media-router (7) and feat/video-plugin (44):** ported by re-implementation, so `git cherry` reports them unmatched. File check: `media_client.py` and `service_routes.py` are byte-identical to the video-plugin tip; `media_router`, `review_router`, `tts`, `service_adapters`, `core.json`, `app.py`, `cli.py` differ as the documented supersets (library tags, ceiling guard, STT reservation). `docs/studio-repository.md` became `docs/plugin-discovery.md`. `extensions/video_pipeline` lives in the Digital Studio repository; the `.agents/skills` video skills are installed as agent skills. The 2026-11-25 systems-analysis pack is in `D:/Librarian_V2/reports` and the E: archive. **Represented.**
- **feat/studio-track-ui (4):** the generic backend (media allow-list, `byte_range`, Range/206/416, nosniff, sandbox CSP) is in Core (`app.py` media route, `media_view`). `studio_view.py`, `tracks.ts`, `videos.ts` and `test_studio_view.py` are Studio-plugin UI by Owner ruling (10 Dec), **but they exist in neither Core nor the Digital Studio repository** — only in the archived branch. Destination pending (tracker OPS-08).
- **wip/pre-phase67-release-2026-11-14 (5):** BCR-08 outside-tool offer re-implemented on current bundles (the 13 changed product files all differ by design). Absent files: three `reports/2026-11-05-ui-wave` notes (preserved, 16 files in the E: manifest) and `Theorising_transcription.md`, the Owner's notebook transcription, preserved only in the archived branch and bundle.
- **history-final-pass-2026-12-03 (3):** 223 `reports/project-history` files; untracked copy in `D:/Librarian_V2/reports/project-history` and verified copy on E:. Historical evidence, not product.
- **remotes/audit/branch-vs-master (1):** 2026-11-27 audit reports; preserved in the bundle only.

**Result:** no product capability from the 24 branches is missing except the Studio Track UI, whose destination is the Studio plugin and has not been built there. The carried-forward Codex dispositions hold.

## 2. REX-16 source trust and offering-review boundaries

Re-run at `64b7240`: 199 passed, 0 failed (`test_source_trust`, `test_phase8_session_taint`, `test_phase8_authorship`, `test_g4_source_label`, `test_offering_view`, `test_offering_receipts`, `test_review_gate`, `test_oracle`, `test_core_source_promotion`, `test_d4_actor_authority`, `test_reconciliation_review_gate`, `test_hardening`, `test_phase8_closure_boundary`). Covers untrusted text not altering permissions or approval, authorship/licence separate from instruction-risk, offering review, and recheck requests. **Holds.**

## 3. REX-20..22

REX-20 asks, for six historical items, for a current implementation or a superseding accepted decision; if absent, a product objective, prerequisite and smallest acceptance scenario. The ledger had marked it accepted without that table.

| REX-20 item | Finding at `64b7240` | Status |
|---|---|---|
| D5 reusable digest-pinned process repertoire | `manifests.py`, `commissions.py`, `tools/workflows.py` (`process_manifest`), stored/accepted process definitions; WS4 tests | Implemented offline; reuse lifecycle is GA-05 (LH-2) |
| Topic bootstrap / regrouping | `topics_list`, `topic_propose` only; no bootstrap or regrouping | Partial: needs objective and acceptance scenario |
| Question-sized / federated interfaces | Bounded native comparison exists; federated cross-project search explicitly deferred to Geo-Grapher G6 in `tools/sessions.py` | Native part implemented; federated part is additive Geo scope |
| Verdict rechecks | Verdict condition-transfer and summary-verdict Oracle checks (F-B4-41/53), recheck request tests (REX-16 set) | Implemented offline; live REX-07 pending |
| Retention | Term not defined in REX-20; scattered expiry/prune code (broker, checkpoints, containers, folder prune) | Unclear: trace sources S2/S4/S5/S9 for the intended object |
| Native Obsidian rollout coverage | `obsidian/` plugin and tests exist; rollout coverage unmeasured | Partial: needs a coverage statement |

REX-21 asks that this campaign make the 72-run study's instrumentation ready: per accepted task, discovery, failed retrievals, preparation, reused context, calls, repairs, review, integration and unmetered Tier-0 effort. Offer trace (contract 2) and invocation receipts (contract 3) record offers and calls; **discovery, failed retrievals, preparation, reused context and Tier-0 effort are not recorded.** Gap.

REX-22 asks only that existing comparison findings stay labelled and that no new external evaluations are implied. No new installs or comparisons were made. **Holds**, with one record to keep: old Graphify 0.9.26 results do not judge current versions.

## 4. ChatGPT's orchestration consolidation

ChatGPT's direction (short transcript, Architecture direction) was to centralise shared contracts where components must agree, keep domain orchestration local, and add no second scheduler; its four deliverables are in `architecture-map.md` §§1-5. The V3 work did not drop this: map §5 steps 1-5 correspond to contracts 1-5, all implemented (`docs/architecture-contracts.md`), and "no shared scheduler" is ChatGPT's own recommendation, not a later narrowing. Step 6 (extract further contracts once duplication causes drift) is conditional by design.

Parts of the map not yet delivered:
1. **Offer trace `callable` and `result` states** (map §4) — listed as a known limit.
2. **Invocation receipt `error envelope` and `review outcome`** (map §4) — not in `invocation_receipt()`.
3. **Studio handshake** (map §5 step 5: Core/Geo/Studio, one plugin at a time) — Core probes Geo only. Studio's manifest belongs to its repository, which this campaign does not edit.

## 5. Effect on PRE-01..03

- PRE-01 gains: the REX-20 disposition table entries marked partial/unclear, the REX-21 instrumentation fields, and the two contract fields in §4.
- PRE-02 is unaffected by the branch audit (no code-intelligence capability is stranded on a branch).
- PRE-03 can reuse §1 as the ref-level half of the BCR-16 retirement map.
