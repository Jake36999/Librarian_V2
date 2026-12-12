# V3 preparation and closeout — 5–11 December 2026

This addendum extends the project history past its 4 December cutoff. It reconciles the later transcript chronology with the closeout's progress and acceptance records. It is an account of work and evidence, **not a claim that all V3 acceptance criteria passed**.

## Relationship to the earlier history

The existing December history deliberately covered the open week beginning 2 December only through 4 December. Its account of adapter behavior, ticket experiments, model qualification, and the interrupted R6 review remains valid at that cutoff. This addendum covers the subsequent branch consolidation, integration, A2 verification, live acceptance, and owner-directed closeout through 11 December.

The earlier weekly summaries and their 14-week / 25-entity / Canvas counts are historical artifacts. This addendum does not silently recalculate those counts from a new transcript set. The input transcript files, local modified times, sizes, and SHA-256 values are recorded in [[recent-transcript-manifest-2026-12-11.csv]]. The fuller event-by-event comparison is in the repository's [Development Transcript Chronology](<../../../docs/development-transcript-chronology.md>).

The history review itself did not run models or change the live library. Paid calls, code changes, tests, migration, archive work, and tags below are attributed to the dated transcripts and closeout records, not to the history review.

## At-a-glance outcome

The work moved from a protected, evidence-rich V3 candidate into a verified frozen candidate and a partial owner-directed closeout. A2's build, test, packaging and CI gates passed. Session B produced useful positive results and several explicit misses. Session C applied only the owner-approved subset; `v2.9.0` was tagged while the package identifies as 3.0.0, and the `v3.0.0` tag/signing remained deferred.

| Area | Recorded outcome by the latest closeout notes | Status |
|---|---|---|
| Branch/candidate preservation | 24 primary and 12 benchmark branches, 14 worktrees, and auxiliary refs were inventoried in the earlier preparation; a separate candidate/review archive retained evidence and dirty work. Later closeout kept three dirty worktrees and removed only reviewed clean worktrees/branches. | Completed for the recorded scope; not a wholesale merge of all branches. |
| A2 code and verification | Core full suite: 3,768 passed, 6 skipped, 0 failed at `5480258`; focused slow-scale: 5 passed; REX-16 set rerun; audits and adapters diff clean. Core/Geo CI passed at intermediate commits; frozen Core `2ff29ed` CI run `48747221234` passed 8/8. | Passed for the frozen candidate, with the stated test scope. |
| Package/runtime | Wheel SHA `AE5900B866DC81A5B180BBBB8FEB7196E810B9A2D9F48A6EA79C2E53BB3F43BE`, build identity `2ff29ed14d33`, clean; installed-wheel and packaged-adapter smokes passed and exposed 191 MCP tools. `verify-release` refused the development-template manifest pending owner signing. | Candidate verified; stable signed release not completed. |
| Browser task families | Chat 5/5; research 5/5; ingestion 5/5 after fixes 33–36; development 6/11, not 5/5. | Mixed. |
| Long-horizon | LH-3 hard kill/recovery passed. REX-07 was 2/5; LH-2 was 0/4. | Incomplete; two required families failed their acceptance threshold. |
| Performance/architecture slices | Staging cold-restart p95 0.111s/0.326s at 1x/2x; plugin status 7.5ms and idle cancel 1.7ms. Thirteen slices plus Geo bundle passed 99 import/path rules; three architecture rules were judged stricter than actual code design and recorded as information. | Measured and reviewed; not proof of every performance or architecture objective. |
| Spend | Session B reports $2.26 committed against its $3.50 vault ceiling; the $6.00 account cap and $1.50 reserve were reported as met. Provider-side cap support remained deferred; local reservations were authoritative. | Within the reported cap; provider-side enforcement not complete. |
| Session C / owner actions | Master fast-forwarded to `2ff29ed` and tagged `v2.9.0`; Geo `v0.3.1` tagged at `1b7e922`. Archives, worktree cleanup, venv/global install change, and G: retirement were recorded as completed after owner direction. | Approved subset completed. `v3.0.0` tag not applied. |
| Real-library follow-up | Folder prune not run; Geo runtime repoint and F: content-root detach deferred; D: remained open in the 3.0.0 app. | Open after v2.9.0. |

## Dated account

### 5–6 December: establish evidence before consolidation

The QA campaign first identified which worktree and assets were actually in use. It documented 24 primary branches, 12 benchmark branches, 14 worktrees, dirty candidate worktrees, and changes not represented by `916ec08`. The branch-consolidation work was kept isolated; original dirty work was preserved rather than treated as disposable. A separate review branch and evidence archive accumulated finding, journey and EVI records. EVI-128's saved manifest validated all 59 artifact entries; the candidate checkpoint was reconstructed at the same HEAD/tree, and four historical review-document hashes were preserved.

The campaign was still explicitly in progress. Its current evidence included installed-wheel checks, performance diagnosis and Geo compatibility work, but UI acceptance, stable repetitions, plugin failure-mode coverage and live in-app short/long-horizon completion remained open. EVI-99 had two completed recovery cycles and a third permission result not observed by its harness. FND-36 and four older REX-06 hash mismatches remained open. These limits explain why branch inventory and regression work were not counted as end-user V3 acceptance.

The architecture discussion was added as a parallel track: map shared responsibilities and enforce proven contracts while QA gathered evidence. The acceptance target was an installed release that can run supported native features without a development checkout, scratch scripts, ToolSet, or undeclared services.

### 6–7 December: conflicting closeout grades and A–C remediation

The first Antigrav closeout report estimated readiness at 50–55% and called Gate 2 unproven. A later report claimed G0–G5 passed, including 9/10 short runs, 5/5 long runs, one native ticket, migration, archive, and release closeout. A subsequent independent audit invalidated key parts of that second scorecard: its Gate 2 scripts bypassed browser UI and in-app Lead, auto-approved permissions, reused completed tasks, supplied Clerk fields directly, and used disk fallback for quotes; its long-horizon cases did not meet the specified counterevidence, ingestion, or hard interruption conditions. The audit also found that the named FND-12 slow test and intended recall/scale checks had not run, MCP `consult_readonly` did not yet enforce the REST grant boundary, and Phase 6 migration was still undone.

This correction did not imply that all implementation work was invalid. The A–C work transcript records fixes across DeepInfra/spend/context, Geo folder classification, folder-card rollup, grants/MCP, project provenance, and capability-offer tracing. Its handoff records local Core commit `336d953` and Geo `807411d`, with protected adapters unchanged and focused test groups passing (205 Core spend/DeepInfra; 173 grant/pruning/provenance; 36 Geo). A sustained-traffic search test took 60.84 seconds. The later A2 line reworked and reverified these contracts; do not mix an intermediate commit's evidence with the final candidate's evidence.

The first verified end-to-end audit found a live DeepInfra mismatch: `/v1/request-costs` returned 404 and tried tokenize model IDs returned `model_not_found`. The aggregate payment endpoint could not establish per-request spend or align automatically to a requested time window. The subsequent closeout delivered local live-price reservations and count-token fallback but left provider-side caps deferred after scoped JWT returned 422. These are sequential findings/fixes, not evidence that the original endpoint issue was never present.

### 7–8 December: replan for actual browser evidence

The takeover plan required a fresh installed wheel, exact commit/package identity, local price reservations, and Playwright paths through the real UI and in-app Lead. It separated: A–C correctness/CI; D browser Gate 2; E backups, migration, and archival; F refreshed Aletheia slices and walkthrough. The user moved stability/functionality and at least 1–3 long-horizon attempts ahead of secondary Resource-Library work, and requested that G: remain recoverable via an E: archive rather than be deleted.

The 8 December continuation hit an LH-2 staging collision: a stale derived-index/SQLite entry remained cached in Core after deletion from disk. Core restarts and wheel rebuilds followed. Browser automation also failed on stale element references and a non-specific `select` locator matching seven controls. This attempt did not establish a completed LH-2 pass. The same transcript includes an independent code review of manifest and promotion fixes; its review evidence is not part of the browser run.

### 9–11 December: A2, Session B, and Session C

**A2 verification.** The closeout repaired and recorded Core-contract probing, dirty-repository reporting, generic project-media route guards/ranges, and MCP documentation. The Geo suite reported 1,019 passed and 1 skipped; the new media route had 26 passing tests with one symlink test skipped. The A2 full-suite run at `d82d93d` recorded 3,698 passed, 6 skipped, and one timing failure under xdist; that case passed 5/5 solo and in its 55-test module/embed rerun, and hosted CI passed 8/8. The A2 handoff recorded the failure as a load flake, not a product regression. Its slow test (including FND-12) passed 5/5, its reconstructed REX-16 set passed 95, the access/regression audits and adapter diff were clean, and the upgrade/rollback/re-upgrade rehearsal passed. The later frozen line's full suite passed 3,768 tests with 6 skips at `5480258`; its 8-job hosted CI included slow-scale. The final wheel and adapter smokes passed. `verify-release` refused the unsigned development-template manifest as designed; it still required the owner's signing certificate.

**Session B live acceptance.** Runs used a fresh `r2` vault and Settings-based role assignment. An unqualified Lead required a reasoned override because L3 evidence was unavailable. A work-ticket script that would have overwritten the spend ceiling was not used; the closeout built a harness calling Core functions without changing config. Final family outcomes were chat 5/5, research 5/5, ingestion 5/5, and development 6/11 (five Lead misstatements of fully read code). Fixes 33–36 tightened duplicate-capture and person-only acceptance wording; the post-fix ingestion family passed five consecutive runs. A further model factual error was retained as F-B4-57, not disguised as a product fix.

Long-horizon outcomes were LH-3 pass; REX-07 2/5; LH-2 0/4. LH-3 exercised a real mid-flight kill and recovery: Core listened again in 1.29 seconds, work was blocked for less than a second, no duplicate dispatch occurred, and no reservation leaked. REX-07 remained open due to transfer-condition and Oracle-review findings. LH-2 remained open after provenance checks rejected the tested claims. The release acceptance record also lists unresolved crash/reconciliation and outside-tool research decisions.

**B6/B9/B10–12.** Performance data records Staging cold-restart p95 at 0.111s/0.326s for 1x/2x; plugin-status p95 7.5ms; idle-cancel p95 1.7ms. Thirteen final slices plus Geo bundle passed 99 import/path rules, and a deliberately invalid config failed. Three architecture constraints were recorded as over-restrictive instead of changing frozen code. Hosted CI for `2ff29ed` passed 8/8 (run `48747221234`). The final candidate's account says $2.26 committed within a $3.50 vault limit, leaving the planned reserve under the $6 account cap. Provider-side cap enforcement remained partial/deferred.

The closeout logs a G: library ZIP with 78,603 files (excluding the derived index), clean ZIP integrity, and SHA-256 verification; the full G: tree was not deleted. A later owner-directed step copied 245 project-history files plus 47,932 `isolated-incomplete-examples` files to E:, correcting a runbook estimate of 446, with every copied file hash checked. The archive backup of project-history predates this new addendum; the E: copy was therefore complete for its time but does not contain this record unless refreshed.

**Session C after owner direction.** `origin/master` fast-forwarded from `c78c07f5` to `2ff29ed` without force and received tag `v2.9.0`; the wheel's package identity remained 3.0.0 and the `v3.0.0` tag was held pending regression work and signing. Geo received tag `v0.3.1` at `1b7e922`; its divergent remote `main` was left untouched. Eleven clean worktrees and 15 local branches with no unique patches were removed; three dirty worktrees were preserved with their changes archived. Full-ref bundles and stash patches were archived with hashes. A later continuation copied and verified the report archives, installed the 3.0.0 wheel into `G:\Libraries\_librarian-v3\venv`, put it first on PATH, removed the old global editable install, opened D: in the new app, removed Gate 2 and the G: duplicate from the app's library registry, renamed G: to `Resource-Library.retired-2026-12-11`, and removed the retired copy's pointer to the shared E: Geo catalog.

Three safeguards stopped other changes: no folder-card candidates were moved because there was no app route/action and dry-run criteria over-flagged 12,633/12,864 D: cards and 15,434/16,262 Parallax cards; the owner asked to skip and fix criteria/add an app action later. The stale F: root could not be detached via the release. Geo 0.3.1 could not be repointed because no UI control existed and the direct edit was refused. Those changes were deferred. D: was left open in the 3.0.0 app. The latest saved progress says Session C closed on the owner's decisions, not that every originally proposed step was completed.

## Reconciliation with the first transcript chronology

The chronology in `docs/development-transcript-chronology.md` is expanded alongside this addendum. Its initial summary had stopped at the first Dec 11 portion of the Claude transcript and treated B4/Session C as still upcoming. The transcript's later appended turns and `G:\Librarian-work\v3-closeout-2026-12-09\progress.md` show A2 and B completed, with mixed outcomes, and Session C partially executed after updated owner direction. The chronology now carries that later evidence and distinguishes the initial plan, failed Dec 8 browser attempt, completed Dec 9–11 test/acceptance work, and approved Session C actions.

The December acceptance file `acceptance-results.md` still has an introductory pre-sign-off status (“ready for owner sign-off; no merge/tag/deletion”). Its later B results coexist with that stale header. The appended progress log records the owner's subsequent sign-off, tag, archives, and environment/library steps. This addendum uses progress sections for those later actions and preserves the stale-header discrepancy as a documentation defect.

## Status after the recorded closeout

- **Done:** A2 verification and CI; frozen 3.0.0 wheel and two smokes; 13 slices/99 rules; Session B records and budget outcome; owner-approved v2.9 trunk/tag; verified archives; selected worktree/branch cleanup; 3.0.0 venv and G: retirement steps.
- **Not passed:** development 5/5, REX-07 5/5, and LH-2. These are acceptance misses, even though related tasks or other families passed.
- **Deferred:** stable 3.0.0 signing/tag; outside-tool research leg; folder-card moves and scanner/app-action repair; Geo 0.3.1 repoint; stale F: root removal; remaining app library changes the owner did not authorize.
- **State caution:** this history checkout is `analysis/2026-12-01-deep-analysis@0381e25`, not the frozen `v3/integration@2ff29ed`. Local tag `v2.9.0` is present; `v3.0.0` is not. The D: canonical library and the external G: release/archive paths are separate state domains.

## Entity updates

### Agent delegation and closure

The campaign distinguished external review/delegation from the in-app Lead path. The Dec 7 script-driven runs were not valid proof of native browser acceptance; the Dec 9–11 Session B exercised the app and Lead, but development accuracy was 6/11 and two long-run gates remained under threshold. See [[#7–8 December: replan for actual browser evidence]] and [[#9–11 December: A2, Session B, and Session C]].

### Geo-Grapher development branch

Geo `feat/per-library-service` reached tag `v0.3.1` at `1b7e922`; its remote `main` diverged at `2d46b0b` and was deliberately left untouched. Runtime 0.3.1 was installed, but D:/Parallax remained configured for 0.2.0. Three stale worktree registrations were pruned. See [[#9–11 December: A2, Session B, and Session C]].

### Geo-Grapher integration

The A–C work covered Geo manifest/folder classification and plugin boundary work. Later final acceptance kept plugin latency measurements separate from Geo runtime selection. The app lacked a supported 0.3.1 per-library setting, so live libraries were not repointed. See [[#6–7 December: conflicting closeout grades and A–C remediation]] and [[#9–11 December: A2, Session B, and Session C]].

### Ingestion and source enrichment

Session B's ingestion family reached 5/5 only after 36 fixes, including person-only acceptance language and duplicate-capture guidance. This did not close LH-2: that provenance/Clerk/Geo journey was graded 0/4. See [[#9–11 December: A2, Session B, and Session C]].

### Librarian development branch

The `v3/integration` candidate was frozen at `2ff29ed`; master was fast-forwarded and tagged `v2.9.0`, while three dirty worktrees and branches with unique work were preserved. At this history update, the active D: checkout is a distinct analysis branch at `0381e25`. See [[#6–7 December: conflicting closeout grades and A–C remediation]] and [[#9–11 December: A2, Session B, and Session C]].

### Librarian V2 architecture

The V3 preparation added architecture/release consolidation in response to duplicated responsibility, unclear runtime identity, and package-versus-checkout drift. A2 improved media-route and repository-state contracts; 13 semantic slices passed 99 import/path rules, with three overly strict rules documented rather than forced into frozen code. See [[#5–6 December: establish evidence before consolidation]] and [[#9–11 December: A2, Session B, and Session C]].

### Memory and evolving knowledge

The broader memory research remains a separate November design line. December live work supplied task evidence rather than a new memory implementation: LH-3 restart continuity passed, while REX-07 condition transfer reached only 2/5 and LH-2 remained 0/4. See [[#9–11 December: A2, Session B, and Session C]].

### Migration and V1 continuity

The owner-directed closeout archived and renamed the G: Resource-Library copy after a verified ZIP, while D: remained the canonical library opened by the 3.0.0 app. It did not prune folder cards or detach the stale F: root; both actions lacked a supported, safe app path and were deferred. The 48 V1 model stubs were checked against backup and left untouched. See [[#9–11 December: A2, Session B, and Session C]].

### Model qualification and service routing

An unqualified Lead was assigned only with an auditable override because L3 evidence was unavailable. Results remain family-specific: chat, research and ingestion passed; development did not. Provider-side spend caps remained deferred after scoped JWT returned 422; local reservations enforced the reported cap. See [[#9–11 December: A2, Session B, and Session C]].

### Process repertoire and self-maintenance

This closeout records a constrained ticket/recovery journey, not completion of the older reusable process-repertoire plan. LH-3 verified mid-flight recovery; incomplete REX-07/LH-2 and development accuracy findings remain. See [[#9–11 December: A2, Session B, and Session C]].

### Release and deployment

The frozen wheel passed installed and packaged-adapter smokes and hosted CI. The stable-release verifier required owner signing; the recorded trunk tag was v2.9.0, not v3.0.0. Active checkout, frozen candidate, installed venv and live library are distinct identities. See [[#9–11 December: A2, Session B, and Session C]].

## Evidence sources

- [[recent-transcript-manifest-2026-12-11.csv]] — all 28 requested transcript names, file-modified time, byte size, and SHA-256.
- [[recent-history-validation-2026-12-11.json]] — targeted source-hash and entity-heading-link validation; it does not rerun the full-history or Canvas audit.
- [Transcript chronology](<../../../docs/development-transcript-chronology.md>) — expanded timeline, overlaps, solution patterns, and contradiction table.
- [V3 closeout progress log](<G:/Librarian-work/v3-closeout-2026-12-09/progress.md>) — appended A2/B/C action record. Its displayed paths and values are transcript/workspace evidence; they are not automatically confirmed by this history checkout.
- [V3 acceptance results](<G:/Librarian-work/v3-closeout-2026-12-09/acceptance-results.md>) — frozen candidate, test/CI, live task-family, spend, slices, and post-v2.9 open issues.
- [Session C runbook](<G:/Librarian-work/v3-closeout-2026-12-09/session-c-runbook.md>) — planned commands and safety gates; distinguish planned steps from the progress log's completed/deferred outcomes.

The accepted outcome labels are: **passed** only for the named test or acceptance condition with an identified revision; **partial** where an integration or required scenario remains; **not met** where the stated threshold failed; **deferred** where the owner chose not to proceed or the release lacked a supported operation. A completed code change or green suite does not by itself establish release signing, model reliability, or completion of every end-to-end user journey.

