# System architecture and V3.0.0 release gate

**Status:** normative Owner direction, 11 December 2026. This page records the current application boundaries and the conditions for earning V3.0.0.

## Three standalone applications

Librarian Core, Geo-Grapher and Digital Studio are independent standalone applications. Each must provide its own default capabilities without requiring a runtime connection to either of the other applications or to `DEV_TOOLS/ToolSet`. Integrations are additive; an unavailable or incompatible integration may reduce that integration's capabilities, but must not prevent the host application from operating its supported native features.

| Application | Owns | Relationship to the others |
|---|---|---|
| Librarian Core | Native repository intake, code intelligence, dependency-closed extraction, and the additive AM-01 multimodal service layer. | Core hosts optional integrations through explicit contracts. It does not require Geo-Grapher, Digital Studio or ToolSet for its native capabilities. |
| Geo-Grapher | Knowledge-graph construction and graph-library service. | A separately installable graph sidecar/plugin. Core may use its contract when available; Core's native operation does not depend on it. |
| Digital Studio | Studio library mode and its media workflows, including video-gallery and episode functionality. | A separately installable expansion/plugin. Studio capabilities do not become prerequisites for Core or Geo-Grapher. |

The existing V3 architecture record places Geo-Grapher in its own repository and Digital Studio outside Core's scope. This Owner rule makes their standalone independence and the no-ToolSet runtime boundary explicit.

## V1/V2 retirement gate

V3.0.0 is earned only when Librarian no longer has to look back to V1 (`D:\Resource-Library`) or V2 prototypes to recover mature capabilities. The release must include, as native and usable capabilities:

- transitive import/dependency closure;
- granular, bottom-up repository study that can progress to branch offerings;
- complete action → workflow → pipeline → sprint execution, compilation, pinning and plan-forward preflight;
- shared native context and template promotion;
- operator controls for the supported workflows.

The milestone sequence is `v2.9.0 → v2.9.1 → v2.9.5 → v2.9.9 → v3.0.0`. At every milestone, package metadata and the Git tag must agree. A version string alone does not satisfy the gate. V3.0.0 also remains subject to its live acceptance and release-signing requirements.
