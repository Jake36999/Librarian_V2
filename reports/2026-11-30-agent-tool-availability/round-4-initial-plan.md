# Implementation Plan

## Overview & Findings

This implementation plan addresses several critical issues in the Librarian V2 system related to agent tool availability, UI behavior, and qualification management. The plan is organized into seven key steps that build upon each other to deliver a comprehensive solution.

## Issues Identified

### Deployment Verification Problem
The recurring "is it restarted?" problem stems from the inability to determine which code version a running Core is serving. After applying fixes, the system continues to serve pre-fix code because the long-lived application process (Librarian.bat runs python -m resource_librarian app) maintains stale state.

### Clerk Qualification Blocking
The clerk profile's `screened` floor per-role enforcement blocks person-triggered actions unnecessarily. Qualification records expire after 90 days, and the UI provides no way to qualify clerk/scribe/oracle roles specifically.

### UI Display Issues
Accepted items incorrectly show "Approve for ingestion" buttons due to missing branching logic in the view component. Additionally, rewind/branch buttons in no-session chats are rendered but non-functional.

### Qualification Campaign Requirements
Systematic qualification testing is needed across role slots (lead, scribe, clerk, research_helper, oracle, repair) with L1-L3 tier mappings.

## Implementation Steps

### Step 0: Documentation
Save this plan as `implementation_plan.md` at the repository root and commit it to the branch.

### Step 1: Runtime Code Stamp
Add a commit-hash stamp to `/api/state` output to eliminate deployment uncertainty:
- Read commit hash at startup from git, falling back to generated constant
- Show stamp in UI (Settings/footnote) 
- Assert stamp matches `1b69e50`-or-later in live-test checklist
- Verify running module path is `src/` (not `build/lib`)

### Step 2: Person-Triggered Clerk Unblock
Modify `app.py` to allow person-triggered clerk actions with reminders:
- Thread `caller_kind == "person"` through clerk dispatch context
- For non-lead roles, when person-triggered and qualification missing/expired:
  - Do not raise exception
  - Publish hub event `qualification_experimental_used`
  - Record "person used experimental clerk route" in call log
- Update staging queue message to show reminder instead of block

### Step 3: Achievable Qualification Remedies
Enhance UI to enable proper qualification:
- Replace hard-coded `probeRole` with role select (lead/scribe/clerk/research_helper/oracle/repair)
- Keep current profile role as default in settings
- Add "Qualify the clerk route now" button in staging warning
- Maintain spend-checkpoint flow for qualification runs

### Step 4: Accepted Item View Enhancement
Fix the UI display for accepted sources in `views.ts`:
- Add explicit `st === "accepted"` branch with no decision buttons
- Show stage note "Accepted into the library (coverage ...)"
- Add shortcuts: "Open in Obsidian" and "Find in Search"
- Make final `else` branch explicitly for `staged` only

### Step 5: Rewind/Branch Functionality Restoration
Restore proper conversation navigation:
- Add server endpoint `/api/conversation/rewind` to truncate `conversation.json`
- Wire `rewindMessage` to new endpoint when no session attached
- Hide branch button for no-session (no thread to fork)
- Add smoke test for in-session rewind/branch functionality

### Step 6: Qualification Campaign Execution
Systematically qualify models per directive:
- Read model notes in `D:\Resource-Library\10-Models`
- Select models with fully populated cards
- For each model and role (lead, scribe, clerk, research_helper, oracle, repair):
  - Run L1 qualification through enhanced probe path
  - Approve spend checkpoints as needed
  - Record pass/fail results with observed model and expiry dates

### Step 7: Testing and Documentation
Complete verification and documentation:
- Unit tests for person-trigger override (agent path remains gated)
- Test accepted-view branching logic
- Verify conversation rewind endpoint functionality
- Test code stamp identification
- Run focused test suites then full pytest suite
- Update `reports/2026-11-30-agent-tool-availability/` with Round 4 results

## Assumptions

- "tier 1-3" maps to lead / research_helper / clerk roles
- "doctor" maps to the `repair` role
- L1 (screened) level suffices for qualification campaign
- Person-trigger unblock applies to non-lead roles only
- Lead role maintains stricter release policy requirements

## Dependencies

This plan assumes continued work on the `fix/agent-tool-availability` branch and requires verification that the deployed application is running the latest code version before testing any fixes.