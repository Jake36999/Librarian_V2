# REX-20 and REX-21 dispositions (PRE-05)

Recorded 16 December 2026, after the second pass ([second-pass-20261216.md](../verification/second-pass-20261216.md) §3). Both are priority C. REX-20 asks, for each of six historical items, for a current implementation or a superseding accepted decision; where neither exists, a product objective, prerequisite and smallest acceptance scenario. Historical proposals are not all implemented in this campaign, and none of these items blocks unrelated UI repairs.

## REX-20

Sources: S2 `System completeness - 2026-12-04.md`, S4 `Librarian workflow development history.md`, S5 `late-development-findings.md`, S9 `Librarian History.md` (all in `reports/project-history/`).

| Item | Current state | Disposition |
|---|---|---|
| D5 reusable digest-pinned process repertoire | `manifests.py`, `commissions.py` (digest-pinned steps), `process_manifest`, Owner-configured repertoire mounts (`workflows.py`); WS4 tests | Implemented offline. Reuse across a sustained task is the GA-05 (LH-2) live gate |
| Topic bootstrap / regrouping | Topics are assigned at ingestion (`clerk.topic_kind`, `topic_warning`), written to topic indexes on promotion (`promote.topic_index_text`) and proposed with `topic_propose`; `topics_list` reads them. No bootstrap for an untopiced library and no regrouping workflow | Deferred, scoped below |
| Question-sized / federated interfaces | Bounded native comparison in Core; federated comparison is Geo-Grapher G6 (`tools/sessions.py`), and the Geo MCP offers `federated_search` as separately ranked results | Native part implemented; federated part is Geo scope |
| Verdict rechecks | Condition-transfer and summary-verdict Oracle checks (F-B4-41/53); Core recheck closes a ticket once a complete linked receipt exists (`batch.py`); REX-16 set | Implemented offline; strict REX-07 3/3 is the live gate |
| Retention | Traced: S5 lists "retention/pruning decisions" among the open November items, beside verdict rechecks and Web UI Broker bypass; S2 and S4 use "retain" only in its ordinary sense. The intended object is what stored material Core keeps or prunes, and who decides. Today: result-handle references lapse after 90 days (`result_handles.REFERENCE_RETENTION_DAYS`); rejected container exports stay in quarantine for a person; folder-card pruning is preview-then-apply with a fingerprint and a restorable journal, now an app action (`preview_folder_prune`/`apply_folder_prune`, f456212); checkpoints and broker requests expire | Partly implemented. A library-wide retention policy is deferred, scoped below |
| Native Obsidian rollout coverage | The vault is an Obsidian vault; `obsidian/` plugin and its tests exist. S5: native Obsidian loading and publication on the ACCEPT-02 vaults were unverified, and real-data desktop coverage is a distinct gap | Deferred, scoped below |

### Deferred items: objective, prerequisite, smallest acceptance scenario

**Topic bootstrap and regrouping**
- *Objective:* a library with few or no topics gets a proposed starting set from its accepted Sources, and an existing grouping can be regrouped (UC6: proposed moves, person approval, preserved Source/evidence/graph identity, undo, scoped re-survey).
- *Prerequisite:* a populated library. S5 records 0 of 1,286 read items with a topic across three libraries in November, so a fresh measurement of topic coverage on D: comes first. Folder groups are not a topic taxonomy and are not counted as one.
- *Smallest scenario:* on a scratch copy of a library with at least 50 accepted Sources and none topiced, the Lead proposes at most 10 topics with member Sources. The person accepts some and rejects others. Topic indexes are written only for accepted topics, Source identities are unchanged, and one undo restores the prior state.

**Retention policy**
- *Objective:* one stated policy for what Core keeps, expires or prunes (result references, quarantine, folder cards, checkpoints, broker requests, usage and offer logs), with person-decided pruning of anything that holds evidence.
- *Prerequisite:* an inventory of every store with its current expiry, which the table above starts; the folder-card criteria fix (tracker OPS-02) lands first.
- *Smallest scenario:* a doctor report lists each store with size, oldest entry and its rule. A prune of one store runs as preview, approval and a restorable journal, and no evidence-bearing record is removed without that approval.

**Native Obsidian rollout coverage**
- *Objective:* a statement of which Librarian outputs (Source, Concept, Project, topic index and offering notes, canvases, dot-folder material) load and link correctly in desktop Obsidian on a real library.
- *Prerequisite:* a real-data vault opened in desktop Obsidian. The visibility rule is that summaries are visible and agent/analysis material sits under dot-folders.
- *Smallest scenario:* open a copy of D: in desktop Obsidian, then sample 20 notes across the note kinds plus one canvas. Each renders, its wiki-links resolve, and none of the dot-folder material appears in the file tree or graph. Record per kind: passed, failed or not applicable.

## REX-21

REX-21 keeps the 72-run efficiency study deferred and asks this campaign to make its instrumentation ready. Per accepted task, the study needs: discovery, failed retrievals, preparation, reused context, calls, repairs, review, integration and unmetered outside Tier-0 effort.

| Measure | Recorded today | Where |
|---|---|---|
| Calls, tokens, cost | Yes | Usage ledger rows and their invocation receipts (contract 3), per session and per work ticket (`parent`) |
| Review | Yes | Receipt `review_outcome` (`returned`/`no_verdict`) on review calls; claim verdicts on the offering receipt |
| Failed retrievals | Yes, since PRE-06 | Offer trace `results`: each call's `callable` and `result` (`ok`, `error`, `refused` with its rule code) |
| Repairs | Yes | Repair tickets (`repair_ticket`, `tickets`) |
| Discovery | Derivable | Calls to search/list/read tools in the offer trace `results`; no separate counter |
| Preparation | Partly | Work-ticket preparation (`work_prepare`) and its events; chat sessions have no separate preparation measure |
| Reused context | Partly | Context manifests (contract 4) carry revisions and hashes; result-handle reads (`read_result`) show reuse; no per-task reuse total |
| Integration | Yes, for work tickets | Work-ticket landing and its events |
| Unmetered Tier-0 effort | No | Core cannot meter an outside agent's own turns or tokens. The study has to take them from the outside agent's session record, labelled self-reported |

**Result:** the study's metered measures are recorded or derivable from Core records. Discovery, preparation and reused context need a per-task roll-up computed when the study runs, from the records above. Tier-0 effort is outside Core by construction and is reported as self-reported data. Per REX-21's own acceptance: no productivity curve and no savings claim from call counts, and the October small-refactor ratios stay a baseline for that historical workflow only.
