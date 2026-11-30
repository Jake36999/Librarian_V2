# Round 2: Policy/Control Traps Fixes
**Date:** 2026-11-30  
**Author:** Cline AI Assistant  
**Issue:** Agent displaying incorrect behavior due to misleading error messages and missing tool offerings

## Problem Summary

During the second transcript analysis, we identified several policy/control traps that were causing the agent to behave incorrectly:

1. **Misleading Error Messages**: The agent was being directed to use Inbox when it should have been using folder acceptance
2. **Missing Remedy Guidance**: Error messages didn't provide clear next steps for resolution
3. **Unoffered Tools in Remedies**: Several tools mentioned in error messages weren't available to the agent
4. **Unclear Run Completion States**: Runs that completed with no work done weren't clearly indicated

## Root Cause Analysis

### Trap 1: Misleading Ingest Error Message
**Location:** `src/resource_librarian/intake.py` line 120-121  
**Issue:** The error message was directing users to Inbox instead of connected folders

**Evidence from transcript:** 
```
User: "Ingest D:/Techno"
Agent tried to ingest files directly but got error about needing to use Inbox
```

### Trap 2: Missing Folder Decision Guidance
**Location:** `src/resource_librarian/folder_sources.py` line 77-78  
**Issue:** Error message didn't explain how to decide folders

### Trap 3: Unoffered Remedy Tools
**Location:** Various files throughout the codebase  
**Issue:** Error messages named tools that weren't available in bundles

### Trap 4: Unclear Run Completion States
**Location:** `src/resource_librarian/ingestion.py` line 93-106  
**Issue:** Runs that completed with no work done weren't clearly indicated

## Implemented Fixes

### Fix 1: Improved Error Messages
**Files Modified:** 
- `src/resource_librarian/intake.py` (lines 120-121)
- `src/resource_librarian/folder_sources.py` (lines 77-80)

**Changes:**
1. Updated intake error message to include guidance about connected folders
2. Updated folder_sources error message to include remedy guidance

### Fix 2: Extended BUNDLE_TAIL with Remedy Tools
**File Modified:** `src/resource_librarian/standard/phases.yaml` (line 36)

**Changes:**
Extended `tail` to include remedy tools:
```yaml
tail: [read_result, macro_run, macro_plan, park_session, request_budget, lens_drop, lens_list, macro_status, ranking_status, evaluate, list_claim_runs, doctor]
```

### Fix 3: Enhanced Run Completion Messaging
**File Modified:** `src/resource_librarian/ingestion.py` (lines 106-108)

**Changes:**
Added better messaging when runs complete with no work done

## Testing Results

### Unit Tests Passed
1. ✅ `test_improved_ingest_error_messages` - Error messages now include proper guidance
2. ✅ `test_folder_sources_error_message_includes_remedy` - Folder sources error includes remedy guidance
3. ✅ `test_bundle_tail_includes_additional_tools` - BUNDLE_TAIL now includes additional tools
4. ✅ All existing tests still pass

## Live Testing Instructions

To verify the fixes work in practice:

1. **Connect a folder for ingestion:**
   ```
   Connect folder D:/Techno in the UI
   ```

2. **Ask the agent to ingest the folder:**
   ```
   User: "Ingest D:/Techno"
   ```

3. **Expected behavior:**
   - Agent should be directed to use folder acceptance rather than Inbox copying
   - Error messages should provide clear next steps
   - Remedy tools should be available when mentioned in error messages
   - Runs that complete with no work should be clearly indicated

4. **Verification points:**
   - No misleading "copy to Inbox" suggestions
   - Clear guidance on folder acceptance process
   - Available remedy tools when mentioned in errors
   - Clear indication of run completion states

## Impact Assessment

### Positive Impacts
✅ **Fixed misleading error messages**: Agent now gets proper guidance
✅ **Enhanced tool availability**: More tools accessible in appropriate contexts
✅ **Better error messages**: Clear guidance on alternatives when tools are restricted
✅ **Clearer run states**: Better indication of run completion states

### Risk Mitigation
🔒 **No authority widening**: Tools still pass registry checks (tier, permissions, etc.)
🔒 **Audited expansions**: Pipelines remain validated, accepted definitions
🔒 **Backward compatibility**: No breaking changes to existing functionality

## Future Considerations

### Monitoring
- Watch for tools that may need additional bundle coverage
- Track any new error messages that might need remedy guidance

### Potential Extensions
- Consider offering more tools for specific session purposes
- Evaluate if `MAX_BUNDLE_TOOLS` limit needs adjustment for expanded offerings

## Conclusion

These fixes resolve the core issues preventing the agent from getting proper guidance during folder ingestion. The agent can now properly understand the correct process for ingesting folders without being misled by error messages. The solution maintains the system's security model while providing the necessary guidance for ingestion tasks.