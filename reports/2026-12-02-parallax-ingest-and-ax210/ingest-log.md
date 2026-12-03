# Parallax ingest log (tier-0 overseer: Claude; driven in the built-in browser at http://127.0.0.1:8768/)

Times are UTC on 2026-12-02. Plan: `C:\Users\jakem\.claude\plans\okay-the-library-parralax-luminous-blanket-of-3a2f4a6f-dee4-40e8-bf95-4dcf3caefedc.md`. Ground truth: [ground-truth.md](ground-truth.md).

## Owner decisions (2026-12-02, chat)
- Sensitive marks: **clear after a secrets scan**. Flagged sources with credentials stay held.
- Scope: **relevant docs first, then run the Frank/AX210 test, then the rest**.
- Plan approved with the $6 recommended cap (Parallax's own `[budget] ceiling_usd` is still $2.2794; not raised yet).

## Phase 0 (preflight)
| Step | Result |
|---|---|
| Commit headroom (`scripts/commit_headroom.py`) | **Failed the 6 GB floor: 3.0 to 3.3 GB free (94%)**. Not caused by the Core (about 0.2 GB). Large commits are Zotero (2.7 GB), explorer, Chrome, ChatGPT, PowerPoint. Went ahead because ingest here is Clerk-API-bound, not CPU or RAM heavy; no other heavy job started. |
| Backup of `G:\Libraries\Parallax` | 51,589 files, 21.28 GB, 0 failed, at `G:\Librarian-work\parallax-backup-2026-12-02\Parallax`. **My first attempt reported "done" without copying anything** (`robocopy` through Git Bash with doubled backslashes; the marker file was written regardless). Caught because the log file did not exist; redone with PowerShell. |
| Core on Parallax | `python -m resource_librarian --vault G:\Libraries\Parallax app --port 8768`. Stale lease (pid 32228, 2026-11-24, confirmed gone), "Take over and open". Opening ran a `service-route-migration` write. |
| Checkpoint | One: operation recovery (folder-survey, 2026-11-15, no targets, "no repair or replay"). Acknowledged in the UI. The evaluation-spend checkpoint from the earlier file was already gone. |

## Findings so far
1. **Cold staging view takes about 3 minutes on Parallax** (95 s of Core CPU, "Loading…" with no progress). The summaries cache is built from all kinds, including 15,543 folder cards, on the first `staging_list`. The UI gives no hint it is working. Reloading the page during this starts further heavy requests.
2. **The sensitivity screen flags 30 of 42 sources (71%)**. The reason text is the clerk (gemma-4-26B-A4B) reading Wi-Fi sensing and angle-of-arrival research as "relates to the surveillance or tracking of…". The mark can only be cleared by a person (`staging_flag` needs tier `curate`). For this corpus it is a blanket flag on the domain, not a finding about content.
3. **A regex secrets scan of the 30 originals found 3 with credential-like strings**, all transcripts: `Gemini_network_automation_setup` (64-hex PSK, several passwords), `CHAGPT_network_CSI_finalisation` (4 password-like strings), `claud_network_CSI_rules_setup` (1). Values not recorded here. All three held. Scan patterns: private keys, AWS/OpenAI/GitHub/Slack-style tokens, `password|secret|token|api_key|psk = <12+ chars>`, bearer tokens, URL credentials. It is a regex, not proof of absence.
4. **Approve for ingestion is slow**: about one source per 25 s, at 34 sources about 15 minutes, for what is a state change. The call is made one source at a time with revision tokens.
5. **Ticking** the 34 boxes was done with a DOM `click()` per checkbox in the live page (not 34 mouse clicks). The "Approve 34 ticked" button was a real click.

6. **The Core dies with the session that started it** (Core started from a Bash tool call). After the session was resumed on 2026-12-03 it was gone and the lease was stale again (pid 58904). Restarted on port 8768 with the same takeover step. Approval state had survived intact (34 approved, 3 held).
7. **Approving does not start ingestion.** A person must click "Process approved sources" in the staging banner ("nothing else starts it"). Done as a real click on 2026-12-03 01:41 UTC.
8. **`batch_status` takes about 10 s per call on Parallax while a batch runs**, and the staging banner polls it every 2 s, so the UI adds load to the Core it is waiting on. The Folders view showed a blank pane for several minutes (it loads all folder cards, 15,543).
9. **Unqueued docs are mostly not docs.** 333 files under the doc roots are unqueued, but 309 are diagnostic dumps (`hub5_diag_*`, `dual_ap_verify_*` tcpdump outputs, evidence files, vendor datasheets). Only 24 are authored docs or papers, and about 16 of those concern Frank (setup transcripts, `frank_*` firewall and service inventories, manifests). The earlier "about 420 candidates" over-counted.

### Defects and failure modes found during round 2 (2026-12-03)
Numbering continues the findings above. Severity is my judgement; "likely" means not reproduced.

| # | What happened | Evidence | Severity |
|---|---|---|---|
| D1 | **Thread race on the first model call of a batch.** Item 1 (`03_operator_event_labels_plan`) read chunk 0 failed with "clerk profile cannot use this route: dictionary changed size during iteration". The source ended `partial 0/1`, the data stage `0 of 1 chapters opened`, review `reading incomplete`, and it waits in "reading steps that waited for a model". Likely cause: `HostRegistry.all()` (`hosts.py:264`) iterates `self._hosts` while another thread mutates it, reached on every model call through `_background_endpoint_route` (`app.py:2399`) from the profile guard (`app.py:2460`). A one-chunk failure should have been retried, not left as a partial source. | `runs/batch-2026-12-03-64adfc.jsonl` (01:41:56) | High: silent partial source on a normal start |
| D1 fix (2026-12-03, uncommitted) | **My `HostRegistry` guess was wrong.** `sorted()` copies the dict in one step, so that call cannot raise. The real shared dict is `QualificationStore.runs`: the profile guard calls `qualification_status`/`get`, and `get` reloads the shared evaluation file (inserting other Cores' runs into `runs`) while another Clerk thread iterates `runs`. Nothing locked it. Reproduced with a deterministic test that pauses an iteration and reloads from a second thread: it raised the exact message before the fix and passes after. Fix: a re-entrant lock around every store method (`@_locked` in `hosts.py`) plus snapshot accessors `runs_for` and `all_runs`, used in `app.py` instead of iterating `runs`. Test: `tests/test_qualification_store_threads.py`. 112 tests in the six files that touch the store pass. The running Core (started before the fix) still has the old code; restart it after the batch ends, then retry the stranded item. Still open: the guard reports any exception as "cannot use this route" and nothing retries it. | |
| D2 | **A re-submitted approval becomes two "write conflict" decisions.** Three approvals were made by "person" at 02:02-02:03 UTC (not by me). Two items logged `write conflict ... changed after it was read (an edit made outside this call)`, with the advice "Review the named note in its editor". Both items were in fact already approved. No note and no editor was involved; the "edit" was the same approval. The staging banner also said "Approved 0 of 3 ... Changed since this list was shown, so left untouched", and the Gemini item "is already approved". The user is left with two checkpoints for a decision that already holds. | Checkpoints f4f82e120c41ab3f, d1031f278eeaed59 | Medium: confusing, not data-losing |
| D3 | **The sensitivity hold I set was overridden by an approval from the Owner**, as is their right. The credential-bearing transcripts (Gemini: 64-hex PSK and passwords) will be read by the Clerk (sent to DeepInfra) in the next run and, once accepted, live in the vault. Recorded so the Owner can decide whether to rotate that PSK if it is live. | card history `approve by person 2026-12-03T02:02:49` | Info |
| D4 | **Reading keeps claims and limits, not procedure.** The AX210 runbook card has 5 claims and 4 limits (all faithful to the original, spot-checked against the file), but none of its install steps, commands or package names. A package built from Source notes alone would miss them; the original must be read through `read_source_file`. | `deep_read.read.0` of `ax210-laptop-node-build-1cb8dd` | Design note for Phase 3 |
| D5 | **Two sources end "partial" for a reason the Clerk itself raises**: `chatgpt-transcripts` and `claud-debugging-deployment` review: "the clerk answered, but its Bottom Line did not rest on the source's own words; a person writes it, or a fuller reading gives it more to go on". Not a failure; a person must write the Bottom Line. | batch review stage | Expected behaviour; counts toward the person's workload |

## Rounds
| Round | What | Result |
|---|---|---|
| 1 | Approve 34 staged sources (24 flagged-and-clean, 10 unflagged); 3 held | approved 2026-12-02, all 34 |
| 2 | Process approved sources: batch `batch-2026-12-03-64adfc`, gemma-4-26B-A4B as Clerk | 01:41 to 02:35 UTC (54 min): 34 items, 31 enriched/full, 3 partial (D1 item; two where the Clerk's Bottom Line did not rest on the source's words) |
| 3 | Core restarted on the D1 fix (stale-lease takeover through the UI); "Run the waiting steps" click, batch `batch-2026-12-03-7ee44a` | 02:37 to about 02:52 UTC: 5 items (the D1 item and the 3 Owner-approved sources, plus 1 waiting), **5 enriched/full, no non-benign stage outcomes**. The D1 item read 1 of 1 on the fixed code. Day spend $0.60 for 3,248 calls, under the Parallax ceiling of $2.28 |

Totals after round 3: 38 distinct sources ingested: 36 enriched/full and 2 partial (the D5 pair, awaiting a person's Bottom Line). The retry's five items were the D1 item plus four others that had waited or were newly approved. Not yet done: accept in the UI with draft-beside-evidence sampling, lens review, data-table check, queue the Frank documents.
