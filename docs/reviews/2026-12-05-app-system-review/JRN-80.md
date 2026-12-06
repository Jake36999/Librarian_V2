# JRN-80 — Code/project tool registration and bundle reachability

**Status:** PASS for the source registration/advertisement stages; callable results and agent task completion remain untested.

- **Build:** selected review source branch codex/branch-consolidation-2026-12-06, HEAD cc629ee1c73baecc383b4fa0130ab9d4cbb241eb, tree 662c7ee31c3a874e43ad4c03081af672e32c2db1. Runtime source hash is in EVI-122.
- **Environment:** Python 3.11.3, PYTHONPATH=src; built-in tool modules imported. No external MCP server was attached, so dynamic tool count was zero.
- **Registered:** 228 built-in tools.
- **No-session contributor:** 54 advertised tools under cap 56, including project_map, project_scan, read_project, run_workflow, and work_contract/work_create/work_get/work_list.
- **Project purposes:** add_project exposes project_map, project_scan and read_project in eight phases with 43–48 tools. start_pursuit exposes the same three in five phases with 43–45 tools. suggest/map exposes read_project in a 31-tool bundle.
- **Failure history:** an earlier survey invocation used len(REGISTRY), which is unsupported and stopped before any results; the preserved attempt and corrected output are in EVI-122.
- **Limits:** this checks registration and advertised reachability only. It does not call tools or verify permission outcomes, returned handles, omission/error visibility, context cost, result usability, real-model choice or completed project work. EVI-120's 35-test bundle regression is separate evidence.

The code catalog exists and the selected task-specific bundles include project tools where declared. This is evidence against “the code tools are absent,” but not enough to decide whether phase progression improves overall task performance. Use paired task-family evidence before changing the bundle architecture.

Evidence: external EVI-122 at G:\Librarian-work\2026-12-05-system-review\EVI-122-tool-reachability\.
