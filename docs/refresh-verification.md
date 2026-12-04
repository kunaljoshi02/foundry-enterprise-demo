# Refresh evidence inventory

Updated **2026-12-04**. This is an evidence inventory, **not an
Azure deployment certificate**. Historical evidence remains in the original
runbooks; it does not validate this changed source.

**Subsequent live access result:** Azure authentication now works. Deployment
`foundry-private-dns-refresh` in `rg-foundry-demo` created six private zones,
six VNet links and repaired four existing empty PE DNS groups. Normal private
Foundry agent metadata and Search schema reads returned 200 from the existing
jump host; no DNS/TLS overrides were used. Foundry, Search, Blob and Cosmos
resolve to their `10.100.1.x` private IPs. All four services retain public access
Disabled; Foundry is Deny with zero IP rules, and a public agent read returns 403.

**Dedicated gateway deployed:** `insurance-ai-gateway-public` succeeded in
`rg-foundry-demo`, with public ingress explicitly authorized on 2026-12-04.
Dedicated outbound subnet `10.100.4.0/27`, managed-identity Foundry provider,
existing-model registration and `insurance-chat` alias are deployed. Entra
Chat Completions and Responses returned 200 and expected synthetic answers;
anonymous and invalid-token calls returned 401. All four backend services still
have public access Disabled, and Foundry remains keyless with Deny/no IP rules.
The caller role is scoped to the alias; the gateway backend role is scoped to
the Foundry account. No application API key was created or retrieved; the
platform's built-in active `master` subscription exists. Token/cost policy
configuration matches 20K tokens/minute and $5/day per identity; limit exhaustion
and associated denial have not been tested.

Initial inference returned 503 `App replicas are not ready` despite ARM
Succeeded. An identical networking PATCH was accepted and later calls worked;
the evidence does not distinguish reconciliation from delayed startup.
The reviewed subnet deployment preserved prior subnet settings, VNet DNS and
peering (excluding changing ARM etags). Its empty-rule NSG was added automatically.
Gateway private ingress is deferred; feature enrollment is **Pending** Microsoft
approval. No Foundry gateway connection, application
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
| Dedicated AI Gateway | Reviewed create-only ARM what-if and successful deployment; alias policies read back; Entra Chat/Responses 200, anonymous/invalid-token 401 with Foundry private | BCP081 missing local schemas remain disclosed; real deployment/runtime now verified. No policy-exhaustion, inbound PE, project connection, advisor cutover or new exporter proof |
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
- Complete Foundry integration/connection and staged advisor migration after
  rollout confirmation. Gateway public ingress and private backend are deployed;
  policy denial, exporter and serving-route evidence remain. Obtain Microsoft
  approval of Pending PE enrollment only for the later private-ingress migration.
  No shared APIM migration has occurred.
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
