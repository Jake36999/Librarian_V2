# Sprint closeout — 29 November 2026

Candidate: Librarian `d3d57f0`, isolated branch `codex/sprint-closeout-2026-11-29`. Geo source is exactly `96a3fd8231acd9ebc05da841e7ea419746636565`. No merge or push. The Owner explicitly requested **keep live configuration unchanged**; no live runtime, role assignment, enforcement or retention settings were modified. Existing main-checkout edits are untouched.

## Completed local checks

| Check | Result | Evidence |
|---|---|---|
| Complete landed-code suite | 3,082 passed, 1 skipped, 5 deselected; 920.27 seconds | `G:/Librarian-work/tmp/sprint-closeout-full.log` |
| Obsidian bundle | TypeScript check and rebuild passed | `obsidian/dist/main.js` regenerated from current shared UI |
| Obsidian adapter contract | 10 passed | `tests/test_obsidian_adapter_contract.py` |
| Bundled view lifecycle | Passed retry, takeover, protocol recovery and disposal | `node ui/obsidian-view-smoke.mjs` |
| Complete browser smoke | 56/56 passed | `G:/Librarian-work/tmp/sprint-closeout-ui-smoke.log` |
| Folder browser journey | Passed against real Core and installed Geo wheel, synthetic source | `folders-smoke.mjs.log`, `folders-smoke/` screenshots |
| M1a browser journey | All 4 checks passed; zero model calls | `m1a-smoke.mjs.log`, `m1a-smoke/` screenshots |
| Installed Geo reference | All 75 Python files matched the pinned source; publication/acceptance seam passed | Existing verified isolated runtime |
| Fully rebuilt Geo wheel | Root `npm ci --offline` and `npm run build`, then wheel packaging passed | `G:/Librarian-work/tmp/sprint-closeout-geo-frontend.log`, `sprint-closeout-wheel.log` |
| Fresh final wheel runtime | Installed successfully; real CLI publication and accepted Source `graph_paper` link passed | `exercise_fresh_runtime.py`; 1 passed in 1.54s |

Final runtime: `G:/Librarian-work/sprint-closeout-geo-runtime-final/Scripts/python.exe`. Package version remains 0.2.0, so use the source commit and artifact SHA-256, not the version number alone. The wheel and rebuilt plugin ZIP are in `artifacts/`; exact checksums are in `artifact-manifest.json`. The wheel's SHA-256 is `fd638fdf0d8fb3592cd7b226f3468e3a59b02d959b2bcd50eb991ec21f35fb24`.

The first packaging attempt used the wrong frontend working directory. It was corrected to the tracked root lockfile and CI build commands. The final wheel uses freshly built assets, not the copied assets used during the preliminary packaging probe. The real-data trial began on the preliminary scratch runtime, whose Python sources also match `96a3fd8`; that running runtime was not replaced underneath the trial.

## Real-data acceptance

The selected DataManagement cohort contains eight PDFs recursively under `baseline/` and `external/`. An initial top-level-only inspection was incorrect and was corrected before the qualified processing trial. The first harness probe attempted person-only acceptance with a declared agent; Core correctly refused. The policy retry correctly held undrafted sensitivity judgments. Those probes processed zero sources and spent zero model tokens.

The qualified trial uses a new library at `G:/Librarian-work/sprint-closeout-real-data-qualified/library`, truthful agent attribution, agent promotion mode, scratch-only drafting approval, the installed 96a3fd8 backend and a $0.50 processing ceiling. All three folder drafts passed and policy acceptance held none. Eight sources were captured and approved. Processing and publication results are pending final reconciliation in this report.

The Owner later selected retained PDFs in response to the input question. No additional original-folder runs were started after that response. No retained PDFs were found in the checked prior M5/C3 scratch acceptance locations; their source references must not be relabelled as retained files. The already-running original-cohort trial remains separately identified. Its logs are `G:/Librarian-work/tmp/sprint-closeout-real-data-qualified.log`, and its summary is `G:/Librarian-work/sprint-closeout-real-data-qualified/summary.json`.

This is a scripted Core acceptance run. It is not evidence of native Tier-0 model turns/tokens, a live Resource-Library run or an end-to-end real-data browser trial. No shared intake queue was consumed.

## Outstanding checks and decisions

- Desktop Obsidian itself has not been driven. The bundled lifecycle test uses host/transport test doubles; it cannot certify native desktop console behavior or the requested real-data repeat in the plugin.
- Oracle-present/absent offering policy and cancellation/resume have regression coverage; this pass has not claimed those as model-backed real-data Web UI journeys.
- No live Oracle was assigned, no live runtime upgraded, and no enforcement switched to refuse, per the Owner's instruction. Source ingestion remains independent of Oracle assignment.
- C3 native model turns/tokens and comparative token savings remain unmeasured. The historical scripted count is not substituted for telemetry. The installed Codex CLI exists, but no extra native model invocation is claimed.
- Retention numbers remain unset and pruning remains disabled. No old generation was deleted.
- D5 repertoire, remaining M4/G6/M1b work, open policy decisions, public master reconciliation and UC refits remain the explicitly listed later backlog, not silently marked complete here.

## Deployment handover

Do not deploy automatically. After approval, use a separate versioned runtime with the pinned wheel; quiesce writers and back up the current runtime configuration and complete library state, including SQLite WAL/SHM, before a first G5 publication. Preserve every legacy generation and pin. Copy only `main.js`, `manifest.json` and `styles.css` from the verified plugin bundle after backing up the installed files; preserve `data.json`. Confirm native plugin views, one scoped paper publication and its Source link, and the desired independent Oracle route before broad use. Do not enable enforcement merely because unit tests passed: the required real-data/ACCEPT-02 acceptance and reserved policy decisions still apply.

**Release verdict: Not ready for unqualified live rollout.** Local build and synthetic UI gates passed, but mandatory real-data browser/native-plugin coverage and native Tier-0 telemetry are not proven. The live deployment remains intentionally held by the Owner's configuration choice. This verdict is not a claim that the green code failed, and does not authorize a deployment.

## Addendum (Claude, 29 November): the real-data trial's final result

The qualified trial finished after this report was written: 8 sources staged, read, reviewed, published and accepted, each note with its `graph_paper` link; $0.1594 in 1,260 seconds (`G:/Librarian-work/tmp/sprint-closeout-real-data-qualified.log`, `G:/Librarian-work/sprint-closeout-real-data-qualified/summary.json`). The release, the Antigravity brief and the switch-over steps are in `reports/2026-11-29-release-and-handoff/README.md`. The wheel, the plugin ZIP, the screenshots and the logs stay under `G:\Librarian-work\sprint-closeout-2026-11-29\reports\2026-11-29-sprint-closeout\`; they are not committed.
