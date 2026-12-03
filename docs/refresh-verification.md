# Refresh evidence inventory

Recorded **2026-12-03**. This is a repository implementation handoff, **not an
Azure deployment certificate**. Historical evidence remains in the original
runbooks; it does not validate this changed source.

| Area | Observed result | Boundary |
| --- | --- | --- |
| A2A/retrieval/runtime/evaluation regression checks | Focused Python unittest suites exercised successfully with synthetic and mocked service responses | Not cloud invocation, source-permission, safety or grounding proof |
| Actual SDK integration | Baseline loaded and real Agent/ResponsesHostServer constructed without cloud calls; candidate model/instructions/temperature/tool-description wiring exercised | No model response, recovery, optimization job or release evidence |
| Dependency compatibility | Full triage dependencies restored in isolated x64 Python 3.13; `pip check` succeeded | Initial Windows ARM cryptography build lacked MSVC linker; Docker/Linux remote build not executed |
| Egress template | Official Bicep compiler accepted the corrected additive template | No ARM what-if/deployment/attachment/enforcement test |
| IQ dry run | CLI produced a no-auth `plan_only` report | No source/base was created; no existing index was changed |
| Azure preflight | Failed explicitly: `DefaultAzureCredential` had no usable Azure credential, including no cached Azure PowerShell account | No refresh Azure resources or roles were changed. Resume from the private jump host after approved sign-in |
| Dependency lock generation | `uv lock` failed on TLS handshake retrieving PyPI metadata with both system and bundled trust configurations | TLS validation was not disabled. Generate/verify `uv.lock` on the deployment host before the existing remote-build workflow |
| Documentation/assets | Local links and holdout JSONL checked; semantic Search/A2A/version claims reconciled | Preview access and tenant feature support still require live checks |

Locally exercised SDK versions: `agent-framework-foundry` **1.16.2**,
`agent-framework-foundry-hosting` **1.0.0b261112**, and
`azure-ai-agentserver-optimization` **1.0.0b1**. A platform feature's GA label
does not imply its Python package is non-beta.

## What remains

- Authenticate on the approved private host and inventory actual cloud
  state before applying [the deployment guide](refresh-deployment.md).
- Build/deploy the changed agents, provision/probe IQ, verify native A2A
  and negative caller/source-permission tests, then verify policy Audit/
  Enforced behavior and rollback.
- Complete live smoke/holdout runs, correlated tool/skill/retrieval traces,
  supported Insights/judges, optimization and human-reviewed release/
  actual-serving-version rollback.
- Implement the trusted approval/idempotent synthetic draft and supported
  resilient-background recovery exercise before describing those core
  modules as complete. They are documented acceptance contracts, not
  implemented enforcement.
- Optional voice/graph/router/Memory-lifecycle/governance/browser/shared-
  context/external-runtime integrations are gated lab guides, not newly
  deployed or live-verified features.

Do not convert any item above into passing evidence merely because the
repository has a configuration file or a text check passes.
