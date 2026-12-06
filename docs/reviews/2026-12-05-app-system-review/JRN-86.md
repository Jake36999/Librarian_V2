# JRN-86 — Installed wheel standalone smoke

The exact EVI-126 wheel was installed into a fresh Python 3.11 venv outside the source checkout. The packaged CLI help, scratch-vault initialization, Host start, packaged UI asset/API reads, MCP stdio discovery and a read-only vault_status call passed. The smoke listed 190 MCP tools and then stopped the scratch Host cleanly; a follow-up process scan found no process tied to the scratch work root.

The child processes had DEV_TOOLS, PYTHONPATH and PYTHONHOME unset. The package imported from the fresh venv, and neither the source checkout nor D:/Aletheia_project/DEV_TOOLS was on sys.path. This confirms import-path isolation for this scenario; it does not establish an OS access-control boundary against those filesystem paths.

Disposition: PASS for this exact installed-wheel startup/CLI/API/MCP scenario; REX-12 remains PARTIAL for physical filesystem isolation, all supported features, upgrade/rollback and visible build identity. This was not a browser rendering or agent task. No model or paid call occurred, and no live library, adapter, provider configuration, model assignment, or source code changed. See the [EVI-127 smoke addendum](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/installed-wheel-smoke-addendum.md).

Asset-hash follow-up: the fresh-vault Host deliberately substitutes the page-token placeholder in index.html. After accounting for that documented transform, its served bytes matched the installed package output, and app.js/app.css matched exactly. The first untransformed probe failure is preserved as a harness expectation error. The corrected run and clean shutdown are recorded in the external addendum and asset_identity_smoke.log.

The same fresh-venv import probe also confirmed that neither ToolSet nor toolset is importable. The structured result is preserved in the [EVI-127 ToolSet probe](file:///G:/Librarian-work/2026-12-05-system-review/EVI-127-work-route-readiness/toolset-import-probe.json). Filesystem access was not OS-sandboxed.
