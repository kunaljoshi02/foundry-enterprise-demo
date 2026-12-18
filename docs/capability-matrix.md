# Ignite 2026 refresh: capability and evidence matrix

Checked against official sources on **2026-12-03**. Availability describes the
platform contract, not verified support in this tenant, region, model or private
topology. Repository implementation is not deployment evidence.

**Deployment status, 2026-12-18:** advisor 11 uses the connected dedicated gateway;
triage 11 uses genuine IQ and native A2A delegation to specialist 10. The gateway is deployed with explicitly authorized
public ingress and private backend routing. Entra Chat/Responses calls returned
200; anonymous and invalid-token calls returned 401. Application refresh,
Foundry gateway connection and advisor cutover are deployed. Azure
sign-in now works. Two bounded public-access probes were restored after firewall
denials; Foundry and its dependencies remain private. A separate demo-owned DNS
repair is deployed: private Foundry metadata and Search schema reads return 200
without overrides. New gateway PE enrollment is **Pending** Microsoft approval.
Original agent/inference evidence remains historical. Current quality and
enforcement outcomes are in the [verification inventory](refresh-verification.md).
Recovery/consequential actions and optional advanced labs are explicitly excluded.

| Capability | Platform status / source | Repository implementation | Live gate / alternative |
| --- | --- | --- | --- |
| Private hosted core and APIM/BYOM | Existing build | Preserved; no foundation, DNS or APIM policy replacement | Reinvoke original advisor and both hosted agents from private host. APIM governs routed inference only |
| Standalone Azure AI Gateway | [GA service announcement][gateway] | **Deployed:** public ingress, private managed-identity backend, `insurance-chat` alias and identity token/cost policies; authenticated Chat/Responses 200, anonymous/invalid-token 401 | Advisor 11 connected-model route and cited answer verified. Only routed traffic is governed; denial evidence is separately recorded |
| Gateway private network / Foundry connected models | [Private networking preview][gateway-network]; [Foundry integration rolling out][gateway-foundry] | Outbound integration and project-MI connected model work with Foundry public access Disabled; advisor 11 serves through it | Later private ingress needs PE approval. Other tenants still need rollout validation; deployment cannot bypass rollout |
| Temporary public Foundry deployment access | Explicitly authorized account-only exception | Journal before mutation; keyless-only account; optional single-IP allowance; bounded command and restoration/recovery | Two live windows restored to Disabled/Deny/no IP rules; public metadata still denied. Normal private metadata now works after DNS repair; no inference/agent-version rollout claim |
| Existing private endpoint DNS | Standard Azure Private DNS | Six demo-owned zones/links and four previously empty group repairs; ARM-deployed | Verified private DNS and Foundry/Search metadata 200; no overrides, shared APIM/DNS or public backing-service access changes. Not full insurance-workflow proof |
| Incoming A2A 1.0 | Hosted **native passthrough preview**; [current endpoint contract][a2a] | Specialist has dual A2A/Responses ASGI hosts and both lifecycles; triage forwards original platform call context. Blocking single-turn `SendMessage` and terminal-state checks exercised | Native calls and correlated successful delegation verified. No task recovery/continuation claim; separate unauthorized-caller/source-user tests still needed |
| Tools, Toolbox and versioned skills | [Tools announcement][tools] | Existing shared toolbox and five skills retained | Trace actual skill loads and tool calls; a catalog listing is not execution evidence. Private Copilot client needs the same network and identity access |
| Foundry IQ source/base retrieval | GA [knowledge bases][iq] | Source/base deployed, probe returned two references/two activities; triage 11 uses IQ. Existing index unchanged; stable Search API `2026-10-01` | Advisor/specialist retain Search toolbox. Model-free extractive mode only; not planning, graphs or cross-user source-isolation proof |
| LLM query planning | [IQ retrieval][retrieve] | Not enabled: IQ uses `minimal` + semantic intents + `extractiveData` | Supported planning model, Search identity permissions and private model connectivity. Existing `gpt-4.1` is not silently repurposed as a stable planner |
| IQ graphs / Microsoft Retriever 1 | Public preview [Ignite roundup][ignite] | Gated extension guide; no graph/model deployment | Explicit access and permission-aware source validation; ordinary IQ/Search alternative |
| Managed IQ / IQ Serverless | Limited preview / announced rollout targets [Ignite roundup][ignite] | Roadmap only | Verify actual regional/service availability; do not infer availability from a target date |
| Hosted egress | GA [guardrails][egress] | Real scoped policy attached to specialist 10 and triage 11; canary Audit allowed both hosts, Enforced allowed Foundry and denied the nonallowed host with 403 | See current main-policy mode/quality gate in verification inventory. Rollback preserves content filters and policy attachment; no rewrite transforms or shared-policy changes |
| Egress transforms / secret references / policy governance | Preview; [guardrails][egress] | Gated guide, disabled | Check exact regional support; Sweden Central is not assumed to support governance preview |
| Resilient execution / idle timeout | GA; [resilience][resilience] | Recovery exercise and acceptance contract documented, **server opt-in and durable side-effect exercise not implemented** | Stored background responses + explicit server opt-in + durable application checkpoints/idempotency. Foreground continuity is not crash recovery |
| Insights / multi-turn evaluation | GA [continuous improvement][improve] | Live smoke 15/15; holdout 5/7 with seven attested versions; completed cloud generated-judge run 15/15 targeting triage 11 | Two missing-citation checks and independent arithmetic instability remain. Old baseline could not attest expected version; no measured improvement or production release claim |
| Agent Optimizer | GA [optimizer setup][optimizer] | Runtime loads baseline/candidate model, instructions and tool descriptions; bounded two-candidate submission attempted | Definitive HTTP 400: existing `gpt-4.1` blocked by reasoning-quality policy. An approved supported reasoning deployment is needed; no job/winner, new model, claimed improvement or automatic promotion |
| Annotation / skill and cost optimization | Preview [Ignite roundup][ignite] | Gated extension guide | Synthetic annotations only; holdout excluded from generation; optimizer tools execute for real |
| Identity / OBO | [A2A endpoint roles][a2a] and existing OBO path | Isolated `UserEntraToken` toolbox retained; identity test matrix in learning series | Two synthetic end users plus application identity; OBO plumbing is not proof of permission isolation |
| Business authority / agent controls | Native controls preview [Ignite roundup][ignite] | Core remains recommendation-only; **no payment/claim-write tool is exposed** | Consequential-action endpoint, trusted approval enforcement and replay-safe draft test remain unimplemented; instructions are not an authorization boundary |
| Managed Memory lifecycle | Preview [Memory][memory] | Existing public showcase retained; lifecycle lab added | Inspect/update/forget/isolation/retention require live proof. Do not copy private claims or assume VNet/BYOM compatibility |
| Voice FNOL | Voice agents GA; model-specific previews [Ignite roundup][ignite] | Gated extension guide, text workflow fallback | Model/region, consent, retention, private tool path and channel support; no voice resource provisioned |
| Router / Decision-1.1 | Router preview / Decision-1.1 GA [Ignite roundup][ignite] | Same-dataset comparison workflow documented; fixed model preserved | Approved deployments, measured selected model/usage and private-path compatibility; no predicted savings |
| Browser Automation | GA foundation; private-site features preview [Ignite roundup][ignite] | Draft-only lab contract | Isolated test portal, supported keyless auth/network and human submission. No browser connection provisioned |
| Work IQ / Fabric IQ | Preview Foundry integrations [Ignite roundup][ignite] | Gated extension guide | Licensing, consent, source permissions; existing synthetic corpus/calculator alternative |
| Fleet / cost / runtime controls | Public preview; caller attribution private preview [Ignite roundup][ignite] | Operational lab guide, APIM metrics retained | Tenant access and covered billing meters; budgets are not invoice caps |
| External-agent registration | GA [Ignite roundup][ignite] | Extension guide only | Register a separate existing runtime and correlate traces; registration is not hosting or proxying |
| Shell / autonomous agents / alternate harnesses | Feature-specific preview [Ignite roundup][ignite] | Roadmap with existing authored-skill alternative | Separate access, authority and isolation review; not installed into the core |
| AKS / Agent Grid / training / snapshots / private CA | Feature-specific GA/preview [Ignite roundup][ignite] | Architecture roadmap only | Customer-operated path and explicit access/cost gates; no AKS/GPU/CA changes |

## Evidence rules

- `plan_only`: no mutation. `configuration_verified`: read-back matches desired
  configuration, not successful runtime execution.
- `retrieval_returned_evidence`: retrieval returned content/references; not
  proof of answer correctness or permission isolation.
- `output_contract_pass`: completed output met stated text checks. Delegation,
  safety, grounding, permission isolation and serving version still need
  independent trace/control evidence. Reports deliberately retain
  `release_eligible: false`.
- `failed`, `blocked_by_prior_turn`, incomplete or empty runs never pass.
  Latency and reported token usage are not total cost.
- Capture resource/version IDs, configuration hashes and redacted correlated
  run/trace IDs after deployment. Do not commit credentials, claims or raw traces.

[ignite]: https://devblogs.microsoft.com/foundry/whats-new-in-microsoft-foundry-ignite-2026/
[tools]: https://devblogs.microsoft.com/foundry/build-once-reuse-across-your-agent-fleet-tools-and-toolboxes-in-foundry/
[a2a]: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/enable-agent-to-agent-endpoint
[iq]: https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-create-knowledge-base
[retrieve]: https://learn.microsoft.com/en-us/azure/search/agentic-retrieval-how-to-retrieve
[egress]: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/add-hosted-agent-guardrails
[resilience]: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/long-running-agent-resilience
[improve]: https://azure.microsoft.com/en-us/blog/continuous-improvement-comes-to-microsoft-foundry/
[optimizer]: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/make-agent-optimizer-ready
[memory]: https://learn.microsoft.com/en-us/azure/foundry/agents/concepts/what-is-memory
[gateway]: https://techcommunity.microsoft.com/blog/IntegrationsonAzureBlog/azure-ai-gateway-is-now-generally-available-ship-faster-stay-in-control/4572644
[gateway-network]: https://github.com/Azure/aigateway/tree/main/labs/18-private-networking
[gateway-foundry]: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/ai-gateway
