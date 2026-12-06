# JRN-73 — same-library App Core process ownership and takeover

**Status:** PASS for this deterministic scratch lease scenario. This does not certify installed UI behavior or native agent task completion.

## Identity and preconditions

- Selected source checkout: `codex/branch-consolidation-2026-12-06@a7ba905a3a948888608eb793917500dd4810fcad`, tree `438446c9000d40073545bc9e9acfdc83e615e363`.
- Python 3.11.3 campaign environment, with imports forced to the selected `src` tree.
- A new disposable vault and distinct Core config directories; no provider credentials, provider calls, or pre-existing owner.

## Expected behavior and observed outcome

1. The first independent App Core acquires and records the OS-backed library lease. **Observed:** lease owner PID and `held_here` agree.
2. A second App Core process cannot acquire the same live library. **Observed:** `LeaseHeldError` named the holder Core PID and existing lease.
3. After the exact holder Core process is terminated without a graceful release, the stale lease identity remains visible. **Observed:** the recorded process start identity was no longer alive.
4. An explicit successor takeover acquires a distinct lease while the parent checks its process identity and ownership, then releases it cleanly. **Observed:** successor PID/lease matched, shutdown succeeded, and the post-close lease status was empty.

## Evidence and cleanup

The final result is EVI-108 `run-11`, exit 0. Ten earlier harness/setup attempts are retained and classified in EVI-108; they exposed PID-launcher and observer-script mistakes, not a Librarian defect. All EVI-108 manifest entries validate. Both Core process identities are confirmed stopped; synthetic vaults remain archived. No live data, adapter/provider configuration or product code changed.

## Limits

This card tests same-library concurrent process ownership and takeover. Ticket state/result recovery is separately evidenced by JRN-58 and EVI-105/EVI-106. Paid provider accounting, installed-plugin compatibility, and short/long in-app Lead tasks remain separate release gates.
