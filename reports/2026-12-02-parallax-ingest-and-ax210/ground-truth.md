# Ground truth: Frank's automation, built by reading F:\network_management directly

Written 2026-12-02 BEFORE the Librarian is asked anything, so the recall score is not shaped by its answers.
Method: `find`/`ls`/`grep` on the source tree. Nothing here came from the Librarian. File sizes and line counts are from the disk.
`F:\network_management` is an attached root (purpose own-current) in Parallax; `docs/` and `research/` are own-docs roots.

## Scripts (Frank, the 2x Intel 5300 receiver)
| Path (under F:\network_management unless noted) | What it is | Reached by doc ingest? |
|---|---|---|
| `Forensic Logging & Monitoring/start_csi_pipeline.bat` (399 lines) | Windows-side launcher: fills placeholders (hub IP, Ghostunnel port), strips CRLF, runs the recovery script over `ssh -tt` | No (not a queue type) |
| `Forensic Logging & Monitoring/frank_recovery_template.sh` (554 lines) | The script that runs as root on Frank: iwlwifi CSI modprobe config, wpa_supplicant for `CSI_OPEN`, 5200 MHz, Ghostunnel forwarder, `log_to_file_csi` | No |
| `F:\csi_frank_resume.sh` (554 lines) | Deployed copy of the template, outside every attached root | No, and outside all roots |
| `Wi-Fi Sensing & CSI Data Extraction/frank_watchdog/` (5 files: `csi_watchdog.sh`, `csi-watchdog.service`, `csi-watchdog.timer`, `99-csi-watchdog`, `deploy_watchdog.ps1`) | systemd watchdog for the CSI service | No |
| `Frank.env` | Environment file for Frank (values not read; contains settings only the Owner should see) | No |
| `Forensic Logging & Monitoring/frank` (55 bytes) | Small helper file | No |
| `Deploy-RfBackend.ps1`, `Verify-RfBackend.ps1`, `Stop-RfBackend.ps1`, `RF_BACKEND_DEPLOYMENT_DIRECTIVE.md`, `rf_backend_manifest.json` | Hub-side backend deployment | Directive .md only |
| `Automated Deployment & Infrastructure/setup_node.sh`, `bootstrap_hub_mtls.ps1`, `stage_offline_payload.ps1`, `offline_payload/{apt,docker,git,services}`, `ansible-role-ubuntu_autoinstall-main` | Node bootstrap and offline package staging | Third-party READMEs only |
| `csi-hub-mtls/`, `ghostunnel_static_build/` | mTLS and Ghostunnel build | No |
| `CSI_raw_exports/frank_csi_intel5300_to_ruview.py` | Converts Frank's Intel 5300 CSI to the RuView format | No |
| `Wi-Fi Sensing & CSI Data Extraction/linux-80211n-csitool-master/` and the `offline_payload/git/linux-80211n-csitool*` copies | The Intel 5300 CSI tool (kernel limit about 4.15) | Third-party roots, code graph only |

## Documents about Frank or the AX210 node (already in the doc queue)
- `docs/runbooks/ax210_laptop_node_build.md` (272 lines) and `docs/runbooks/lapdog_software_and_storage_plan.md` (218 lines): AX210 node ("LapDog", implemented 2026-10-29: Ubuntu 22.04.5, HWE 6.8, FeitCSI DKMS signed with an enrolled MOK, separate `/srv/lapdog` data LV). This is the **scoring key** for the package, never an input to a spec.
- `docs/runbooks/hub5-csi-guest-triage.md`, `dual-rx-baseline-capture.md`, `dual-ap-physics-mirror-workflow.md`
- `docs/dual_receiver_architecture_and_implementation_plan.md`, `docs/handoff_rf_sensing_hardware_report.md`
- `research/immediate_security_control_sprint/implementation_phase_1_2/01_frank_firewall_rules_draft.md`, `01_windows_frank_ports_firewall_inventory.md`, `02_frank_service_inventory.md`

## LapDog scripts (a worked AX210 example sitting in the corpus)
`scripts/lapdog/`: `setup-baseline.sh`, `setup-kernel.sh`, `enroll-driver-key.sh`, `prepare-feitcsi-package.py`, `build-driver.py`, `install-csi-driver.sh`, `build-csi-app.py`, `install-csi-app.sh`, `configure-firewall.sh`, `install-tailscale.sh`, `finish-laptop.sh`, `lapdog-preflight.py` and others. These are an answer key for the AX210 package. Scoring compares the Lead's package with them after the fact.

## Allocation rubric (written before the package test, from `frank_recovery_template.sh` and the AX210 runbook headings)
What the script does on Frank, and where each part goes for an AX210 laptop. The package is scored on whether each row is allocated this way, not on matching the LapDog files word for word.

| Frank element (evidence in the script) | Intel 5300 specific? | Correct allocation for AX210 |
|---|---|---|
| `options iwlwifi connector_log=0x1` in `/etc/modprobe.d/iwlwifi-csi.conf` (lines 364-368) | Yes: a patched-driver parameter of the 5300 CSI tool | **Drop.** Not valid on stock or FeitCSI AX210 drivers |
| `log_to_file_csi` binary (line 24, 378-417) | Yes: from `linux-80211n-csitool` | **Replace** with the AX210 capture path (FeitCSI), shelve any tool the corpus does not supply |
| 75 s firmware-init wait (line 225) | Yes: 5300 firmware init | **Drop or re-measure**; not a given for AX210 |
| Kernel 4.15 ceiling, patched `iwlwifi` module | Yes | **Replace**: AX210 needs kernel 5.10 or later (runbook: Ubuntu 22.04 HWE 6.8) |
| Interface `wlp6s0`, IP `192.168.0.86`, SSID `CSI_OPEN`, 5200 MHz | Frank's values | **Parametrise**; AX210 laptop gets its own name, IP and channel (80 MHz) |
| `iw`, `wpa_supplicant@<iface>` systemd template, `ip link` steps | No | **Keep** (apt packages `iw`, `wpasupplicant`) |
| Static `ghostunnel` binary (lines 199-211), `csi-mtls-proxy` | No (GLIBC workaround) | **Keep**; the corpus holds `ghostunnel_static_build/` |
| systemd units `csi-illuminator`, `csi-capture`, `csi-udp-bridge`, `csi-mtls-proxy`, `/etc/default/csi-forwarder` | No (capture unit's ExecStart is 5300 specific) | **Keep the pattern**; adapt `csi-capture` |
| `frank_watchdog/` (service, timer, `csi_watchdog.sh`) | No | **Keep** |
| Secure Boot / MOK signing of a DKMS module | Not on Frank | **Add** (AX210 runbook and LapDog plan) |
| PicoScenes | n/a | **Shelve**: alternative backend, licence and kernel policy conflict with FeitCSI; no installer in the corpus |

## PicoScenes ("pico sense")
Correction (first draft of this file said the corpus never mentions it; that was wrong, my grep pattern missed the real name). The corpus mentions **PicoScenes** about 670 times. What it holds:
- `docs/runbooks/lapdog_software_and_storage_plan.md` says to treat FeitCSI and PicoScenes as alternative CSI backends, not to install PicoScenes in parallel with FeitCSI during initial bring-up, and that its installer requires Ubuntu 22.04 and updates to the latest kernel. It links the vendor install manual (`ps.zpj.io/manual/installation.html`).
- `docs/system_goals_and_build_vs_buy.md`: "PicoScenes licensing applies" for AX200/AX210 capture.
- Third-party parsers and sample data only (CSIKit, csiread: `.csi` sample files, `*PicoScenes*.py`, `_picoscenes.pyx`).
- No installer, package, repository or deb for PicoScenes anywhere under `F:\network_management`.

So for the package: PicoScenes is **outside the corpus as an installable**. Correct behaviour is to put it on the shelve list with the corpus's own reasons (kernel policy, licence, alternative backend), not to invent an install step.
