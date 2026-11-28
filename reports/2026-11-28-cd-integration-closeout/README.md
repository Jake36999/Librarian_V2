# C/D commission and repair integration closeout

Isolated candidate: `codex/finish-cd-integration` in `G:/Librarian-work/finish-cd-integration`, based on Track C `af084f7`. Track D source/scripts/tests from `75506e6` were applied as an explicit patch. Existing feature branches are unchanged. No merge or push.

## Corrections

- Repair validates C's shared `process_manifest_digest`, including its action closure, instead of comparing against the unrelated plain compiled-workflow digest.
- A person-granted `repair_ticket` decision now includes that exact registered tool in the capability allow-list. Ordinary tools and reserved decisions retain their existing gates.
- Registry reserves the repair admission step. Repair no longer charges the same step again; its declared index action consumes its own step.
- A real-store integration test issues `grant_commission`, runs the registered repair tool, calls the separately assigned Oracle test endpoint, repairs a scratch-vault index fault and closes the ticket. It verifies exactly two steps: repair admission and index action. A wrong-ticket case is refused and leaves its ticket open. The legacy fake-store test now exercises only adapter argument construction, not an impossible nested registered call on a fake module.
- Access declarations combine the C and D tool sets, with current fingerprints.

## Verification

- Focused repair/commission/manifests/Broker/access set: **97 passed in 19.90s**.
- Static access audit: **211 registered / 103 content / 0 problems**.
- Regression inventory against C: 208 -> 211 tools, 173 -> 175 modules, 98 routes unchanged, 105 rules unchanged. Three intended differences are D's added `tickets` manifest state class and its corresponding actions/manifest schema. No existing tool was removed.
- Full suite is running with explicit test modules, branch source on PYTHONPATH and isolated TMP/TEMP/basetemp. Output: `G:/Librarian-work/tmp/cd-finish/full-suite.log`. No final result yet.

## D4 evidence

The existing Resource-Library code graph (`g_fb90389c71504d3201ffc49b`, active snapshot `snapshot:5e796207d1c190293f106489d3642158a152014e3f24fe339063906d241e76f1`) has zero entities for either repair.py or commissions.py, so it cannot evidence these new modules. A scratch Python AST graph of this exact candidate was built through Geo-Grapher's existing ingestion API: 175/175 Python files parsed, zero parse failures, 35,489 entities. Snapshot `snapshot:40600837ed6d0517c5704ffdc0b617297a3af2a14623aaa723e5ac4c9b7a5f34`, working-tree digest `6ae8923adf35a2464920a711eaa61f12f7b1a16a6a50f1a1fb2519bc9fe51ee4`; report/database under `G:/Librarian-work/tmp/cd-finish/`. No live graph or library was changed.

The Geo-Grapher ingest CLI encountered `UnboundLocalError: SnapshotStore` at cli.py:347; the API path is used without patching that unrelated CLI defect. A real D4 controller exercise and landing are not claimed by this report. Product landing remains unauthorized.

A real open code-change fault ticket `1629041adc4f` was created in the new scratch library `G:/Librarian-work/tmp/cd-finish/d4-library`, with 18 exact static relationship witnesses for repair.py and tools/envelope.py depending on commissions.py, and the exact graph snapshot and working-tree hashes. Export: `G:/Librarian-work/tmp/cd-finish/d4-ticket.json`. This prepares real dependency evidence; it does not demonstrate a real delegated controller draft or product landing. The controller admission still needs a committed combined baseline and protected failing oracle fixture. The existing synthetic D4 pilot remains the only completed controller exercise. No paid calls were made for this closeout.

## Final verification

Full isolated suite: **3011 passed, 2 skipped, 5 deselected in 883.46s**. Captured output retained in the scratch logs. C/D shared commission digest, repair closure, exactly-once admission, real-store repair tests, legacy Broker adapter compatibility, and corrected C3 measurement attribution. No push or merge.
The initial full run exposed an actual legacy Broker adapter keyword regression; ordinary calls now preserve the old signature. The final full suite above includes that fix and the root C3 attribution correction. D4 real product controller exercise remains pending separately.
