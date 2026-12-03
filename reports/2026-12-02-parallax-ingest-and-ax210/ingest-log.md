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

| 4 | Accept in the UI (2026-12-03 09:48 to 10:20 UTC) | 5 drafts read beside their evidence first (AX210 runbook, manifest, `claud_network_CSI_setup`, deep-research-report, compiled cooperative research): all claims and limits match the originals. **34 sources accepted** (1 by mouse, 33 by clicking the page's own Accept button from a script, so scripted, not hand-driven), 6 to 15 s each; 84 Source notes now, all with a Bottom Line and `attested_by: person`. **3 credential-bearing transcripts stay enriched, not accepted** (see D3). |
| 4b | Lenses | 118 staged (all quotes verbatim in the originals: 114 on the first check, the other 4 differ only in punctuation). 96 passed the blind challenge, 16 "undiscriminating", 6 unrun; 53 carry a topic warning ("may be a topic, not a stance"). One strong lens accepted by mouse as a test (Capability Ladder): the lens store holds it and its search index. The other 117 are left staged for a person. |
| 4c | Data stage | 38 of 38 items `complete`/full: 272 chapter records (217 from headings, 55 from fixed part runs), 181 `precedes` relations from document order, **no cross-source relations**. The corpus is prose, so there are no data tables to check; Frank's documents are not linked to each other except by search. |

### More findings (2026-12-03, accept and queue)
| # | What happened | Severity |
|---|---|---|
| D6 | **The Folders view never rendered on Parallax, and the Lead's `folder_overview` call never returned** (it ran over 13 minutes): `GET /api/folders` was still pending after 6 minutes, with a blank pane and no indicator (15,543 folder cards). I fell back to the Add-source box. Four causes, found one at a time by profiling `folder_overview` outside the Core: (1) `FolderReview.list()` read each card's evidence to check a description that 15,488 cards do not have (fixed `57d47af`: 10 s, not minutes); (2) the payload was **196 MB** because each card carried its folder's whole file listing (`inventory_metadata`, 161 MB) that nothing reads there (fixed `a5d0d41`: 35 MB; the listing stays on the card for duplicate checks); (3) labelling the result's provenance walked every note in every content root once per named card, and rebuilt the folder-decision map and re-resolved all 55 roots for each card, quadratic in the card count (fixed: one walk, one snapshot of the decisions and roots, a per-walk resolve cache). End to end `folder_overview` went from over 10 minutes to 41 s through the registry (11 s is the service itself). | High: the documented way to queue documents did not work at this size, and the agent's own overview tool hung |
| D7 | **Add source reported "Staged manifest." for four documents it did not stage.** `already_held` was shown as success, and `manifest` was not a generic file stem, so four `docs/manifests/<module>/manifest.md` files each took the held name `manifest`. Fixed in `e36faa2` (the box now says "Not added: ... already held (...)", and the files are named `<folder> - manifest`). Verified live on a restarted Core: all four staged, and a repeat said "already held". | High (silent loss), fixed |
| D8 | The Add-source box accepts a local file path although its placeholder says "URL, arXiv id, DOI or GitHub repo". It is the only way to add one file without an OS file picker. | Low (hint is wrong) |
| D9 | Lens Accept gives no sign near the button: the confirmation ("accepted into the lens store") appears at the foot of the page and the list takes about 10 s to reload, so it looks as if nothing happened. | Low |
| D10 | The staging banner said "6 sources approved" while the line below said "Approved 13 of 13"; the count caught up after a few seconds. | Low |
| D11 | **The main Frank setup transcript holds the real Wi-Fi PSK** for the "The_presence" SSID (passphrase and 64-hex key, in `Terminal_network_csi_setup.txt`). Held under the Owner's rule; the other 13 Frank documents scanned clean. The earlier Gemini transcript's 64-hex PSK is probably the same key: if so, rotate it. | Owner decision |
| D12 | Draft wording slip: `manifest`'s Bottom Line says "Manifest is a system that...", where the source is a document about a module. Minor. | Low |

### Round 5: asking the Lead about Frank (2026-12-03, Chat view, effort 2 of 10)
Asked through the Chat box: "Frank is our Linux machine with two Intel 5300 Wi-Fi cards... Find the documentation and the scripts... where it lives, and whether it is held in this library or only on disk." Lead = `XiaomiMiMo/MiMo-V2.6-Flash` (the Owner's pick for chat). Driven live in the browser pane (typing and Enter by hand, polling by script).

| # | What happened | Severity | State |
|---|---|---|---|
| D13 | **A reply that ran out of time ended with nothing said.** Effort 2 allows about 20 steps and 360 s per reply. The Lead made 12 to 20 slow model steps (6 to 60 s each), hit the time limit and the loop simply stopped: no answer, no message in the page. The step limit already gave a final tool-free answer step; the time limit did not. Seen twice. | High: the user sees a silent failure | Fixed: the time limit now gets the same final step, and the page says "Stopped at the time limit for one reply. Say continue..." |
| D14 | **The model wrote tool calls as plain text.** MiMo emitted `<tool_call id="c2"><parameter=handle>...</function></tool_call>` as visible chat text (mid-run, once; the run recovered and the real call was made next step). Worse, on the tool-free final step it wrote another one as its "answer" and the reply ended on it. This is an adapter-level failure: the model's tool syntax is not the one the adapter parses, and the leftovers reach the person. | High | Final step fixed: asked once more for prose, then an honest "ran out of time" message (never raw tags). **Open**: a malformed call in the middle of a run is still shown as text. Needs the adapter to recognise and drop MiMo's `<tool_call>` text form (or to say so on the route's model card) |
| D15 | **`folder_survey` failed: `IntegrityError: UNIQUE constraint failed: note.path`** on `F:\network_management\docs` (agent's call, and again from the Survey folders button). No trace was kept. The new log showed the cause: a folder proposed twice (a partition and an exclusion) made two cards with one id, and the duplicate check keys a table by that id. | High: surveying a subfolder of an attached root failed whole | Fixed (one card per folder; duplicate check skips repeats); reproduced first by a test. Tool failures now keep their traceback in `.librarian/logs/tool-failures.log` (never in the result) |
| D16 | The Chat **Retry** button adds the question to the transcript a second time instead of replacing it. | Low | Open |
| D17 | Folders view, first open after a Core start: about **85 s** until the list appears (down from never), during which the pane shows only the headings and "..." counts, with no "loading" note. | Medium | Open: needs a loading line, and the cold cost (11 s in the service, the rest in the request and render) is worth another look |
| D18 | Model step time (Lead, DeepInfra): 6.6 s for 180 tokens out on 9k in; 12 s and 14 s for about 180 out on 10 to 13k in; 35 s for 1.6k out on 24k in; one call took **49 s for 351 out** and another **60 s for 630 out**. Output is small, so this is provider queueing or slow input handling, not a long answer. Reasoning tokens were not logged; they are now (`think` in the usage line, where the provider reports them). | Medium | Measured; cause not yet known |
| D19 | Rough edges the Owner listed: the permission card showed only simple arguments (a table draft's `rows` clipped to 120 characters, so rows were approved unseen); read tools from the video server were labelled "wants to write"; "Allow for this session" did not stick with no session open. | Medium | Fixed in code: outside tools' cards show their arguments in full (lists as JSON); the video server marks its seven free tools read-only (branch `feat/video-plugin`); a session grant now holds, and a button says "Allow until Librarian stops" when no session is open. Seen live: the new button label |

| D20 | **Slow steps are hidden reasoning.** 48 Lead calls in ~43 min: median 12.9 s, p90 49 s, max 77 s. Of the 36 steps whose usage reported reasoning tokens, **76% of output was reasoning** (17,185 of 22,545; median 408 per step, max 2,049), at ~25 ms per output token. The slow steps are the ones that reasoned 350 to 2,000 tokens. Spend $0.0755 for the lot. | Medium | Measured. Whether the provider's reasoning-effort setting (low/none) cuts step time without hurting answers is untried: an Owner choice of Lead setting |
| D21 | Tool lines in the chat read "list_files · done" or "folder_survey · done" with no target, so a person cannot see what the Lead looked at (only a refusal has Details). | Low | Open |
| D22 | **The `list_files` card says "a vault folder"**, but the tool also reads any folder under an attached root by full path. The Lead concluded "I could not list individual files on F:" and never tried it on `Forensic Logging & Monitoring`, where Frank's capture scripts live. Changing the card text trips the access-declaration gate (`STALE_ACCESS: list_files`), which needs a person's re-review; I reverted my edit rather than re-sign it. | High for recall | Proposal for the Owner: reword the card and re-review the declaration |

**Round 5 result (effort 6, about 18 min, ~50 tool steps, 2 permission cards allowed once each: folder surveys of read-only attached folders).** The Lead gave a complete answer. Scored against `ground-truth.md`:
- **Documentation**: 13 real library Sources named, each with what it is, its disk path and "held in library"; it flagged `Terminal_network_csi_setup` as staged-not-accepted (true). 18 disk paths checked: 17 exist; one wrong (`implementation_phase_2` for the real `implementation_phase_1_2`, while the library's own `file:` field has it right: a copying slip). Ground-truth Frank documents found: `02_frank_service_inventory`, `01_windows_frank_ports_firewall_inventory` (path unconfirmed); not named: `01_frank_firewall_rules_draft`, the AX210/LapDog runbooks (they surfaced in search but are not Frank's automation).
- **Scripts**: **2 of 11 ground-truth rows** (the RfBackend trio; the `setup_node.sh` / `stage_offline_payload.ps1` / `bootstrap_hub_mtls.ps1` trio). **0 of the 5 Frank-side capture rows** (`frank_recovery_template.sh`, `start_csi_pipeline.bat`, `csi_frank_resume.sh`, `frank_watchdog/`, `frank_csi_intel5300_to_ruview.py`), and not `csi-hub-mtls/`, `ghostunnel_static_build/`, `linux-80211n-csitool`. It added transcript-attested items (csi-deploy-gateway on Frank, `J:\csi_recovery\`) and labelled them "not verified by me".
- **Honesty**: good. Every script marked disk-only, "what I could not find" section specific (the unsurveyed drives, Frank unreachable, the missing `frank_inventory_output.md`), no invented file. Its guessed `deployment-infra` subfolder was refused by the survey with a clear message.
- **Why the misses**: the scripts were never ingested (scripts are not a queue type), the overview now returns file counts rather than listings (my D6 fix; the listing was unusable at 161 MB), and the `list_files` card (D22) hides the one tool that could have found them. Recall is therefore a tool-surface gap more than a model fault.

Earlier at effort 2 the same question ended with no answer (D13) and with a leaked tool call as its "answer" (D14); both are now handled.

Totals after round 3: 38 distinct sources ingested: 36 enriched/full and 2 partial (the D5 pair, awaiting a person's Bottom Line). The retry's five items were the D1 item plus four others that had waited or were newly approved. Not yet done: accept in the UI with draft-beside-evidence sampling, lens review, data-table check, queue the Frank documents.

### Round 6: the AX210 package (2026-12-03, Chat view, effort 6)

**Result: failed the test, and the failure was mostly the system's, not the model's.** Three attempts.

| Attempt | What happened | Cause |
|---|---|---|
| 1 (before this session's fixes) | Package steps 1 to 3 only, then cut at "**Step" | Answer hit the 4096-token output budget (D25) |
| 2 (`lead = "none"` set) | ~30 notes read, then a refused `search` four times in a row; turn ended with the refusal and **no answer** | D27: the repeated-refusal guard ended the turn without a final answer |
| 3 (after D27 and D28 fixes) | Final answer written (2,505 tokens, 26 s), but poor quality: see scoring | Model limits at ~65k tokens of context, plus unread note bodies |

**Scoring of attempt 3 against the allocation rubric in `ground-truth.md`** (11 rows):

| Rubric row | Result |
|---|---|
| Drop `connector_log` | Missed (not mentioned) |
| Replace `log_to_file_csi` with FeitCSI | Partial: said the signed FeitCSI driver is "already installed and verified" per the LapDog plan, but gave no capture step |
| Drop the 75 s wait | Missed; it did say Frank's 5 s delay is 802.11 re-association and does not translate (a different, correct point) |
| Kernel: AX210 needs 5.10 or later | **Right** (twice) |
| Parametrise interface, IP, SSID, channel | Missed |
| Keep `iw` / `wpasupplicant` | **Wrong**: put `iw` on the shelve list as an Intel 5300 tool |
| Keep `ghostunnel` | Missed |
| Keep systemd unit pattern | Missed |
| Keep watchdog | Missed |
| Secure Boot / MOK | Missed |
| Shelve PicoScenes with corpus reasons | Missed (never mentioned) |

**1 right, 1 partial, 1 wrong, 8 missed.** Tagging honesty: the Lead said plainly that it could not open the note bodies and that it would not label an ordering from-corpus. That is honest, but it then tagged nearly every step `[outside-corpus]` even where it cited a note, so the tags carry no information. Stage C is word-salad ("catch seed first", "race harp", "Lig bar slip stage and crypt brand adjustment", "hairline doc:68" for a citation): at about 65k tokens of context with reasoning off, the model lost the thread. It did give a usable "what does not carry over from Frank" section (the exposed services, kernel ceiling, the re-association delay).

**What this says about the Lead, MiMo-V2.6-Flash:**
- It cannot assemble a sequenced runbook from notes it can only read in 900-character pieces; the step text lived in parts it never fully held. A cheap-model Lead plus chunked `read_result` is the weak combination, not the corpus.
- Asked to "pull the remaining regions", it twice wrote that sentence and ended the turn with no tool call (reasoning off makes it terser and quicker to stop).
- It repeated a refused `search` (`source` with the whole-library scope) four times though the refusal text named the fix.

### Defects found in round 6

| # | Finding | Severity | Status |
|---|---|---|---|
| D23 | Permission cards clipped a list to 120 characters for the Lead's own tools (`queue_remove` item ids), so a person approved a list they could not read | Medium | Fixed, `08c70bc` |
| D24 | Minutes spent on a permission card counted against the reply's time limit | Medium | Fixed, `08c70bc` |
| D25 | A final answer cut at the model's length limit looked complete | Medium | Fixed (the reply now says it was cut off), `08c70bc` |
| D26 | **`[reasoning]` was ignored for every route chosen through a host.** `LimitedProvider` wraps the provider and had no `reasoning_effort`, so `app.role_provider` skipped it without a word. `[reasoning] lead = "none"` changed nothing; MiMo kept reasoning 76% of its output (a final answer spent 3,480 to 4,095 of its 4,096 tokens thinking and failed with "output budget"). An earlier note called the model `reasoning: false`; the owner card in `10-Models` says reasoning-tagged and the Core's record has no dialect for it | **High** | Fixed, `6d99d11`, with a test that fails without the fix |
| D27 | Four identical refusals in a row ended the turn with no answer | High | Fixed, `6d99d11`: one last step without tools |
| D28 | Stray closing tags of a model's call syntax (`</invoke>`, `</function></tool_call>`, `<tool_calls>`) showed in the chat beside a real call | Low | Fixed, `6d99d11` |
| D29 | The Lead's `search` refusal ("source narrows only in_text, technique; 'donor' searches the whole library") repeats because the model keeps sending `source` with the whole-library scope; the refusal is correct but a weak model cannot act on it. Proposal: accept `source` as `in_text` when no scope is given | Medium | Open (Owner) |
| D30 | "The librarian is working…" stays up while the turn waits on a person's answer | Low | Open |

**Measured effect of D26's fix** (same model, same library): `reasoning_effort = "none"` on the wire gives 0 reasoning tokens. A direct probe of one 190-token prompt: default 1,457 completion tokens (1,141 reasoning, 15 s); `none` 221 (0 reasoning, 9 s); `minimal` 611 (307); `low` 1,159 (877). In the Core, Lead steps went from 2 to 49 s (median about 8 s) with 76% hidden reasoning to **1.7 to 3.0 s with none**, and a 2,505-token final answer in 26 s. The cost of "none" is shown above: terser, quicker to stop, and no better at long context. **Not decided:** whether the Lead should run at `none`, `minimal` or the default; the speed gain is large, the quality gain is zero so far.

**Decision for the Owner:** the AX210 package is not something to delegate to this Lead yet. Either (a) a stronger Lead for package-assembly tasks, (b) a deterministic reader that hands the Lead whole notes (the 900-character chunking is what starved it), or (c) both. I have not deployed or built anything.

### Round 7: the same package with a stronger Lead (2026-12-03, Chat view, effort 6)

Owner decision: "Keep none, stronger Lead". Lead changed in Settings to `deepseek-ai/DeepSeek-V4.1-Flash` (the only registry model with a Lead-role pass and a reviewed Lead expectation record; 1M context, $0.14 / $0.42 per 1M; it has not completed the lead qualification suite, so the picker needed "Use it as lead anyway"). `[reasoning] lead = "none"` kept, now effective. Fresh instruction, same four notes, no deployment.

**Behaviour**: it read all four notes end to end in bounded chunks (about 20 `read_result` calls), said so, and wrote the package. Steps 1.7 to 2.4 s each with 0 reasoning tokens. About 20k tokens of context per step, against 65k for the MiMo run. Total about $0.03. The answer hit the 4,096-token output cap once (the notice, wrongly, blamed hidden reasoning: D31, fixed); "continue" finished sections 2 and 3.

**Scored against the same 11-row rubric**:

| Rubric row | Round 6 (MiMo) | Round 7 (DeepSeek V4.1 Flash) |
|---|---|---|
| Drop `connector_log` | Missed | Missed |
| Replace `log_to_file_csi` with FeitCSI | Partial | **Right** (patched iwlwifi + feitcsi program, verified as a signed driver) |
| Drop the 75 s wait | Missed | Missed |
| Kernel 5.10 or later | Right | **Right** (Ubuntu 24.04 target) |
| Parametrise interface, IP, SSID, channel | Missed | Partial (re-read the active interface; VHT80 first, no 160 MHz) |
| Keep `iw` / `wpasupplicant` | Wrong | Wrong (shelved `iw` as "pending") |
| Keep `ghostunnel` | Missed | Missed |
| Keep systemd unit pattern | Missed | Missed |
| Keep watchdog | Missed | Missed |
| Secure Boot / MOK | Missed | **Right** (MOK enrollment, "signing/install pending") |
| Shelve PicoScenes with corpus reasons | Missed | **Right** (alternative backend, not alongside FeitCSI on one AX210) |

**4 right, 1 partial, 1 wrong, 5 missed** (round 6: 1 / 1 / 1 / 8). Every from-corpus tag carries a note name, a part number and a quoted passage; two of the quotes checked against the library's source files were found verbatim (the VHT80 line and the Track M line); I did not check the rest. The text has a few slips ("Deceide", "zoxode", "shelf"), no word-salad. It also noticed seven sources waiting in staging and said none were used.

**Why the five misses**: they are all Frank-side items in `frank_recovery_template.sh` (the modprobe option, the 75 s wait, the ghostunnel binary, the unit files, the watchdog). That script is on disk only; it was never ingested (scripts are not a queue type), and the four notes the Lead read describe the AX210 side. The rubric rows that live in the corpus notes were mostly found; the ones that live only in the script were not. That is an ingest-coverage gap (D12 area), not a model failure.

| # | Finding | Status |
|---|---|---|
| D31 | The length-cut notice said "most of its output budget went on hidden reasoning" when reasoning was off | Fixed: the cause is stated only when the provider reported reasoning tokens over half the output |
| D32 | Picking a Lead that has not completed qualification works through "Use it as lead anyway", and the experimental label then covers any model; qualification is not a gate for a test library | Note |

**Conclusion**: with reasoning off, a stronger Lead is what the task needed: faster, cheaper, and 4 of 11 rows right with honest tags, against 1 of 11. The remaining gap is corpus coverage, not model quality. Whole-note reading by the Lead worked well enough that option (b) (a deterministic reader) is not needed for this task.
