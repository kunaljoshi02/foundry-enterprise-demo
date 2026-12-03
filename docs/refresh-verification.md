# Refresh evidence inventory

Recorded **2026-12-03**. This is a repository implementation handoff, **not an
Azure deployment certificate**. Historical evidence remains in the original
runbooks; it does not validate this changed source.

**Subsequent live access result:** Azure authentication now works. Deployment
`foundry-private-dns-refresh` in `rg-foundry-demo` created six private zones,
six VNet links and repaired four existing empty PE DNS groups. Normal private
Foundry agent metadata and Search schema reads returned 200 from the existing
jump host; no DNS/TLS overrides were used. Foundry, Search, Blob and Cosmos
resolve to their `10.100.1.x` private IPs. All four services retain public access
Disabled; Foundry is Deny with zero IP rules, and a public agent read returns 403.

The dedicated gateway itself is not created: its documented Private Endpoint
feature enrollment is now **Pending** Microsoft approval. No application
refresh, agent-version cutover, IQ provisioning or model deployment occurred.
Shared APIM and ACR DNS were not changed.

| Area | Observed result | Boundary |
| --- | --- | --- |
| A2A/retrieval/runtime/evaluation regression checks | Focused Python unittest suites exercised successfully with synthetic and mocked service responses | Not cloud invocation, source-permission, safety or grounding proof |
| Actual SDK integration | Baseline loaded and real Agent/ResponsesHostServer constructed without cloud calls; candidate model/instructions/temperature/tool-description wiring exercised | No model response, recovery, optimization job or release evidence |
| Dependency compatibility | Full triage dependencies restored in isolated x64 Python 3.13; `pip check` succeeded | Initial Windows ARM cryptography build lacked MSVC linker; Docker/Linux remote build not executed |
| Egress template | Official Bicep compiler accepted the corrected additive template | No ARM what-if/deployment/attachment/enforcement test |
| IQ dry run | CLI produced a no-auth `plan_only` report | No source/base was created; no existing index was changed |
| Initial Azure preflight | Originally failed with no usable Azure credential | Superseded for access by the live results above. SDK subprocess timeout needed increasing for cold PowerShell startup after sign-in |
| Dependency lock generation | `uv lock` failed on TLS handshake retrieving PyPI metadata with both system and bundled trust configurations | TLS validation was not disabled. Generate/verify `uv.lock` on the deployment host before the existing remote-build workflow |
| Documentation/assets | Local links and holdout JSONL checked; semantic Search/A2A/version claims reconciled | Preview access and tenant feature support still require live checks |
| Dedicated AI Gateway | Three new Bicep templates compiled; provider/model/alias/identity contracts checked against official Azure gateway labs and ARM reference | Compiler emits BCP081 because gateway resource types lack local type definitions: compilation is **not schema validation or deployment proof**. ARM what-if/validation and private-network/Foundry rollout gates remain pending |
| Reversible public access and gateway cutover | 23 focused mocked tests plus the existing 14 refresh-tool tests passed; authenticated ARM status read works | Two real windows restored original network state; temporary IPv4 rules removed. Public agent reads still firewall-denied, so no gateway/agent cutover was attempted |
| Private DNS repair | Official Bicep compilation, reviewed DNS-only ARM what-if, successful deployment, private DNS plus Foundry/Search 200, public 403 | Metadata/schema proof only. No insurance inference, full dependency permission, native A2A or optimization evidence |

Locally exercised SDK versions: `agent-framework-foundry` **1.16.2**,
`agent-framework-foundry-hosting` **1.0.0b261112**, and
`azure-ai-agentserver-optimization` **1.0.0b1**. A platform feature's GA label
does not imply its Python package is non-beta.

## What remains

- Azure sign-in and private metadata access are available. The user authorized an
  account-only exception, not public Search/Storage/Cosmos or relaxed authentication.
  Keep using the private jump host: public denial and private metadata success
  have been verified. Any future temporary public exception must use the journaled
  [access/cutover procedure](ai-gateway.md) with restoration and read-back.
- Obtain Microsoft approval of the Pending PE enrollment, then review a free dedicated outbound subnet and Foundry gateway
  rollout; ARM-validate/deploy the dedicated gateway in `rg-foundry-demo`, then
  capture real identity/policy/routing evidence. No shared APIM migration has occurred.
- Use the approved private host and inventory actual cloud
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
