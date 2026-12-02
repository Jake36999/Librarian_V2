# Files Modified Summary

## Core Changes

1. **src/resource_librarian/tools/workflows.py**
   - Added `macro_expansion_depth` counter to `_run()` function (lines 126-127)
   - Added `macro_expansion_depth` counter to `run_resume()` function (lines 179-180)

2. **src/resource_librarian/registry.py**
   - Updated refusal message to include `run_pipeline/run_resume` alternatives (line 492)

3. **src/resource_librarian/agent_runtime.py**
   - Extended `FOLDER_INTAKE` tuple with additional tools (lines 494-497)
   - Added logic to offer FOLDER_INTAKE tools for ingestion sessions (lines 586-588)

## Test Files

1. **tests/test_g1_g3_fast_path_and_continue.py**
   - Added test for `run_resume` bundle exemption
   - Added tests for folder intake tool availability

## Branch Information

- **Branch:** `fix/agent-tool-availability`
- **Base:** `feat/geo-per-library-service` (commit `c78c07f`)
- **Status:** Ready for live testing and merge approval