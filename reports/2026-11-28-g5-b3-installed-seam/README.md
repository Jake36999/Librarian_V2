# Installed G5/B3 publication seam

Local branch `codex/b3-installed-seam`, based on B3 Librarian `cb94225`. No push or merge.

The uncovered-Inbox publication label now uses the canonical library directory basename, matching Geo-Grapher's graph identity contract, instead of the display title. Display titles remain unchanged. A regression explicitly covers a display title different from the directory basename.

The installed combined Geo wheel was built from the reviewed G5/B3 candidate (source commit `96a3fd8`) with SHA256 `1ddb7547ece5df5fe4d6016281882f0e5370150506830c458d63b675a34288fa`. It was installed into a fresh scratch runtime `G:/Librarian-work/geo-g5-b3-installed-runtime`, invoked by `python -I -m geographer.cli`; no source checkout is injected into that subprocess.

`exercise_installed_seam.py` uses a synthetic fully converted three-page fixture and supplied read records, so it spends no model tokens. It calls the actual subprocess CLI, checks the v1.2 receipt and single `papers.sqlite` publication, accepts the source using the real staging tool, and checks the accepted Source note retains `graph_paper` from the returned `cite_as`. It configures no folder card and uses title `Paper fixture` with directory basename `library`. Only configuration/list fixtures and original authorship are supplied; publication, SQLite storage, receipt and acceptance are real.

Verification:
- Installed-wheel scratch exercise: 1 passed in 2.13s. Command: `python -m pytest reports/2026-11-28-g5-b3-installed-seam/exercise_installed_seam.py -q --basetemp G:/Librarian-work/tmp/b3-seam-pytest4`, with this checkout's src/tests on PYTHONPATH.
- Baseline reproduction: same installed-wheel exercise against untouched B3 `cb94225` source fails with `_publish` status `partial` and actual Geo `PAPER_SCOPE`; the corrected candidate passes.
- Affected paper publication/projection modules: 23 passed in 4.06s.
- Required regression inventory vs B3 base: 203 tools,172 modules,98 routes,86 rules unchanged; zero differences/tools added.
- Full-suite window pending coordination with other branch test processes. This candidate is not committed until that check and §19 closeout.

The combined Geo candidate's full suite separately passed 1009 tests, with 2 historical-artifact skips and 2 integration deselections. Its Inbox route repeats all nine G5 safety/history/storage tests, including killed subprocess recovery, concurrent writers and 100-paper growth. No originals, live libraries or shared queues were modified.

## Final verification

Full isolated suite: **2957 passed, 2 skipped, 5 deselected in 985.05s**. Captured output retained in the scratch logs. Installed G5/B3 wheel seam validated; graph identity uses canonical library basename; receipt and accepted Source graph_paper verified. No push or merge.
