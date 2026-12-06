# JRN-72 — deterministic source-trust and license separation — EVI-101

**Scope:** REX-16 bounded source trust, authorship, license metadata and review behavior on the selected candidate source. Python 3.11.3, scripted fixtures, no provider credentials or model calls.

**Result:** the seven-module source-trust/review slice passed 90 tests. Three synthetic license classes (`Permissive`, `Copyleft`, `Source_Available`) were carried through third-party source acceptance without an Oracle or Geo gate. On model-card records, the same license labels stayed separate from section authorship and instruction risk: a benign third-party excerpt retained provenance without taint, while a planted instruction produced the positive risk signal for every license class. Canonical publication remained refused under the existing person-review boundary. The suite also covered uncertain-source user release and stale review, disagreement/rebuttal, reply-bound recheck, mixed-batch exemption boundaries, and staging safety.

**Outcome:** PASS for the bounded deterministic REX-16 contract. This does not establish legal license interpretation, a live UI review journey, or overall V3 readiness. No product runtime code, adapters, providers, routes, source library, or authority settings changed; no paid calls occurred.

**Evidence:** EVI-101 manifest, exact test source checkpoint, final pytest log/JUnit, and preserved earlier setup failures.
