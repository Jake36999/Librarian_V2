# Agent Tool Availability & Policy Traps Fixes - Complete Summary

## Round 1: Folder Ingestion Tool Availability (Commit: c97c2bc)

### Issues Fixed:
1. **Pipeline Steps Blocked by Bundle Enforcement**: Pipeline internal steps were being blocked even though pipelines are audited expansions
2. **Missing Tool Offerings**: Essential folder ingestion tools weren't being offered in the right contexts
3. **Incomplete Error Messages**: Error messages didn't mention `run_pipeline`/`run_resume` as valid alternatives

### Fixes Implemented:
1. **Bundle Exemption for Pipelines**: Added `macro_expansion_depth` counters to both `run_pipeline` and `run_resume` functions so their internal steps bypass bundle restrictions
2. **Extended Tool Availability**: Expanded the `FOLDER_INTAKE` tool set to include all necessary ingestion tools
3. **Context-Aware Offering**: Made sure folder intake tools are offered for ingestion sessions (`add_project`/`start_pursuit`)
4. **Better Error Guidance**: Updated refusal messages to guide users toward valid solutions

### Files Modified:
- `src/resource_librarian/tools/workflows.py` - Added depth counters for bundle exemption
- `src/resource_librarian/registry.py` - Improved error messages  
- `src/resource_librarian/agent_runtime.py` - Extended tool offerings and context-aware offering

## Round 2: Policy/Control Traps (Commit: 1b69e50)

### Issues Fixed:
1. **Misleading Error Messages**: Agent was being directed to use Inbox when it should have been using folder acceptance
2. **Missing Remedy Guidance**: Error messages didn't provide clear next steps for resolution
3. **Unoffered Tools in Remedies**: Several tools mentioned in error messages weren't available to the agent
4. **Unclear Run Completion States**: Runs that completed with no work done weren't clearly indicated

### Fixes Implemented:
1. **Improved Error Messages**: Updated intake and folder_sources error messages to include proper guidance
2. **Extended BUNDLE_TAIL**: Added remedy tools to BUNDLE_TAIL so they're always available
3. **Enhanced Run Completion Messaging**: Better indication of run completion states

### Files Modified:
- `src/resource_librarian/intake.py` - Improved error messages
- `src/resource_librarian/folder_sources.py` - Added remedy guidance to error messages
- `src/resource_librarian/ingestion.py` - Enhanced run completion messaging
- `src/resource_librarian/standard/phases.yaml` - Extended BUNDLE_TAIL with remedy tools

## Test Files Updated:
- `tests/test_g1_g3_fast_path_and_continue.py` - Added comprehensive tests for both rounds

## Reports Created:
- `reports/2026-11-30-agent-tool-availability/README.md` - Round 1 report
- `reports/2026-11-30-agent-tool-availability/CHANGES.md` - Files changed summary
- `reports/2026-11-30-agent-tool-availability/round-2-policy-traps/README.md` - Round 2 report

## Key Benefits:
✅ **Fixed transcript issues**: Agent can now properly ingest folders without misleading guidance
✅ **Enhanced tool availability**: More tools accessible in appropriate contexts  
✅ **Better error messages**: Clear guidance on alternatives when tools are restricted  
✅ **Maintained security**: Bundle enforcement still applies where appropriate  
✅ **Clearer run states**: Better indication of run completion and failure states

## Live Testing Verification:
The fixes address both transcripts by:
1. **Round 1**: Ensuring folder ingestion tools work correctly without bundle restrictions
2. **Round 2**: Providing proper guidance instead of misleading "copy to Inbox" suggestions

Agents can now successfully ingest folders using the proper folder acceptance process rather than being misled by error messages.