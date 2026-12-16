# V1/V2 construction independence (PRE-03, 16 Dec 2026)

Owner test: V3 is complete only when it no longer needs V1 (`D:\Resource-Library`) or V2 material for its construction, so both can retire without losing features. Checked at `6765518` plus the PRE-06 working tree, read-only:

- **Product code (`src/`):** no V1 or V2 path and no import of V1/V2 code. The `aletheia_toolchain` mentions are comments recording Gate 2 incidents; `work_context.py` is native ("without a ToolSet dependency").
- **Build and release:** `build-release.ps1`, both smoke scripts and `verify-release.ps1` name no path outside the repository. `pyproject.toml` depends on no V1, V2, Aletheia or Geo package.
- **Tests:** no test names a V1 or V2 path.
- **V2 install:** the global editable `resource-librarian 2.0.0.dev0` (`D:\Resource-Library\.v2`) was uninstalled in Session C; the 3.0.0 venv is first on PATH. `D:\Librarian_V2` is this repository; the name is historical.
- **Capability map:** the reverse retention matrix in [selective-port.md](selective-port.md) (WS1).
- **Branches:** the ref-level half is [second-pass-20261216.md](second-pass-20261216.md) §1. No product capability is stranded on a branch except the Studio Track UI (tracker OPS-08).
- **V1 data, not code:** `v1_export.py` and the `v1_import_plan`/`v1_import_status` tools read V1's catalogue to stage it into a V3 library. This is a migration feature: V1's folder can retire once `v1_import_status` on D: shows its catalogue imported or deliberately left out. That check is a read through the app and has not been run. The 48 V1 stubs stay untouched.
- **One environment tie:** five dev and measurement scripts (`delegate_deepinfra`, `g5_measure`, `run_c3_commission`, `run_e_measured_research`, `validate_deepinfra_current`) take `DEEPINFRA_API_KEY` from the environment first, then default to a key file under the V1 folder (`.utility\.env`). None runs in the build, CI or the app; with the folder gone they stop with "key unavailable" and make no call. Before V1 retires, the Owner moves that key file and the default follows it.

**Result:** V3's construction does not need V1 or V2. BCR-16 (3.0.0) still needs the V1 catalogue check on D:, the key-file move, and OPS-08's destination.
