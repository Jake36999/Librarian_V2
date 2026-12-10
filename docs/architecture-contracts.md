# Architecture contracts: what V3.0 implements

Updated 2026-12-10 (V3 closeout, Session A2). Five cross-cutting contracts from the
architecture map. They are additive and test-protected. There is no shared scheduler and
no orchestration rewrite: each dispatch owner keeps its own loop and ledger, and agrees on
the record it writes.

| # | Contract | V3.0 status | Where | Tests |
|---|---|---|---|---|
| 1 | Build identity | Implemented | `build_identity.py`; `/api/meta` `build_info` (with `tool_import_errors`); `librarian --version`, `librarian identity`; MCP instructions `Build: ...`; `scripts/write_build_info.py` records `dirty` | `test_build_identity.py` |
| 2 | Capability-offer trace | Implemented (bounded) | `BundleSelection.offer_trace()`; persisted per call as `offer` in the usage ledger (`usage_log._bounded_offer`, at most 80 names); `GET /api/diagnostics/offer?session=&limit=` | `test_invocation_receipts.py`, `test_external_bundles.py` |
| 3 | Unified invocation receipt | Implemented | `usage_log.invocation_receipt()`; written into its own ledger row by each owner: invocation runtime, work service, direct callers (embed, STT), media router, review router, TTS. `session_totals` and `budget_details` read all three ledgers | `test_invocation_receipts.py`, `test_spend_integrity.py` |
| 4 | Context manifest | Implemented for source reads | `work_context.page_fields`: `offset`, `next_offset`, `total_chars`, `truncated`, `omission`, `revision`, `original_sha256`, `dirty` on `read_project`, `read_source_file` and work-ticket contexts; contexts carry `dirty_state` | `test_read_project_boundary.py`, `test_work_context_provenance.py`, `test_work_dirty_base.py` |
| 5 | Plugin handshake | Implemented for Geo-Grapher | `plugin_contract.py`; `GeoService._probe_contract`; Geo `GET /api/contract`, `geographer contract` | `test_geo_service.py`, `test_plugin_contract_and_grants.py`; Geo `tests/test_plugin_contract.py` |

## Known limits, deferred past V3.0

- **Offer trace:** records what was offered, omitted (by reason), called and called-but-not-offered;
  it does not record each call's result state. The loop's `turn.calls[].ok` has that.
- **Receipt session attribution:** media and TTS rows count toward a session only when the
  caller passes one; the app's own TTS chunks do not carry a session.
- **STT:** two entry points (`stt.py` for capture, `review_router` for review) write to two
  ledgers. They share one price source, the service pack.
- **Untagged historic spend:** media and TTS rows written before library tags existed count
  against every library's ceiling; status reports them as `shared_untagged_usd`. An
  attribution record was not built; the owner decides.
- **Exact tokenizer counts:** estimates use `token_estimate.py` (3 characters per token,
  25% tool-schema headroom) everywhere; provider tokenizers are not used.
- **OS-level tool sandboxing** (REX-12): only import-path isolation is proven.
- **Studio manifest:** the Digital Studio's own plugin manifest belongs to its repository.
