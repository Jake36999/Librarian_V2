# Adapter/R6 interrupted-review closeout — 4 December 2026

Based on `b0bc864`, in isolated branch `codex/adapter-closeout-2026-12-04`.
This completes the interrupted review and adds bounded fixes; **R6 remains partial,
not approved for unattended rollout**.

## Changes

- Apply budget, authority, permission and cancellation exclusions before every
  automatic suitability pattern, including timeouts and output overruns.
- Prevent an Oracle from reviewing its own replacement, or the failing model from
  acting as that reviewer. Fail closed to independent/person review; do not silently
  assign an alternative reviewer.
- Enforce required JSON against an explicitly unsupported record in work-role probes,
  as the work-service call already does. No paid request is sent in that case.
- Make the permission-wait regression test deterministic using a Loop-local clock.
  Retain its original assertion and simulate actual five-second waiting time.

## Verification

- Original affected suites: 147 passed in 35.94 seconds.
- Eight new regression cases all failed before the three production fixes.
- After fixes: 155 affected cases passed in 33.13 seconds.
- Timing/boundary check: 22 passed in 6.56 seconds.
- Full isolated suite: **3,473 passed, 3 skipped, 5 deselected in 1,128.41 seconds**.
  Production fixes preceded collection. The timing test was strengthened during
  that run and its final version is covered by the separate 22-case check.
- Skips: Windows symlink privileges, unavailable Node/UI esbuild in this checkout,
  and the absent recorded Gemini trace. No new skips were added.
- Source-identity check and regression inventory retain 228 tools, 198 modules,
  108 routes and 119 rules. The intentional policy-exclusion constant expansion is
  the sole inventory difference. No tool or assertion is removed.

Artifacts: `G:/Librarian-work/adapter-takeover-before2-20261204.xml`,
`adapter-boundaries-before-20261204.log`, `adapter-takeover-after-20261204.xml`,
`adapter-closeout-full-20261204.{xml,log}` and
`r6-mandate-review-20261204.json` in the same directory.

## Remaining R6 acceptance work

The catalogue is first-party packaged data, not an arbitrary agent-installed mandate.
The repair loop resolves exact Owner/checkpoint/commission authority before elevating
its execution context. These observations do not certify unattended use.

The budget gap is reproducible: admission with `max_paid_calls=1` and `max_usd=0.01`
returns within-radius, drops the USD bound, and counts both workflow actions as
non-open-world. Qualification makes paid calls internally, outside that static
count. The per-probe estimates/default $0.50 input are not a strict shared ledger.
Actual qualification, review, fallback and retry attempts need one carried-down
reservation/call/deadline/cancellation boundary and uncertain-spend reconciliation.
Also prove the commissioned path with real stores, align qualification timeout
settings with live work and run an approved live failure-to-repair acceptance case.

## Earlier CI and scope

[Run 165](https://github.com/Jake36999/Librarian_V2/actions/runs/47289360734) for main
`0381e25` failed the timing-sensitive permission-wait test on Python 3.11.9; six
other jobs passed. This review fixes the test's dependence on host load. No new
hosted CI pass is claimed, and that earlier run is not relabeled as green.

No paid model calls, live role changes, production repairs, UI edits or deployment
were performed. The existing dirty ticket/UI worktree and unrelated analysis/card
changes were preserved. Full historical synthesis is in
`D:/Librarian_V2/reports/project-history/Librarian History - 2026-12.md`, with
separate weekly, completeness and interrupted-review notes and hashed source links.
