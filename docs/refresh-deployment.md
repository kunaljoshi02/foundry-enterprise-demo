# Refresh deployment, evidence and rollback

**Core application deployed, 2026-12-18:** advisor 11 uses the dedicated gateway;
triage 11 uses real IQ and native A2A delegation to specialist 10. See
[current evidence and remaining gates](refresh-verification.md) before presenting.
Recovery/consequential actions and optional advanced labs are excluded.
This guide applies the refresh to the existing demo; it
does not recreate the landing zone. Run private dependency operations from the
existing jump host. The user subsequently authorized a **temporary Foundry-account
public window**, with original-state restoration; this does not authorize exposing
Search, Storage or Cosmos DB. A later explicit authorization permits public
gateway ingress with private backend routing. See [the dedicated gateway guide](ai-gateway.md)
for that explicit exception and the new requested standalone AI Gateway target.
Authentication and live validation were unavailable during initial implementation.
Sign-in now works. A separate demo-owned DNS repair is deployed and verified:
normal private Foundry metadata and Search schema reads return 200 from the jump
host. The gateway now serves Entra-authenticated Chat/Responses calls; only its
later private-ingress migration needs the pending Microsoft PE approval.

## 1. Establish access and capture the baseline

Use Python 3.13 and the existing Azure Developer CLI environment on the private
host. Authenticate using an approved Azure identity (Azure CLI or cached Azure
PowerShell credentials for `DefaultAzureCredential`). On the jump host,
`azd auth login --managed-identity --no-prompt` now works; no new service
principal or copied user token is required. `azd` has its own sign-in.
Do not export a bearer token into a report or commit a service principal.

From the repository root in PowerShell:

```powershell
python -m venv .venv
.\.venv\Scripts\python.exe -m pip install -r .\scripts\requirements-refresh.txt
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\preflight.json preflight
```

A successful preflight only reads agent metadata and index schema. Independently
check VNet/public-access settings, deployed models/quota, agent versions,
toolbox versions, RBAC, regional feature access and optimizer reachability.
Preflight does not grant roles or alter network settings. The separately gated
`foundry-access` operation is the only explicit temporary-network operation.
Record the original **actual serving version** for each agent and its existing
endpoint/card/policy settings before mutation. `default_version` is not proof
of routing when the endpoint uses `@latest`.

Reinvoke the existing APIM advisor and hosted FNOL scenario, retaining response
and correlated trace IDs. Keep this release available for rollback.

### Dedicated gateway stage

Follow [the AI Gateway deployment module](ai-gateway.md) before calling the
refreshed advisor path the default. The new gateway belongs in `rg-foundry-demo`,
Sweden Central; shared APIM remains untouched. Public ingress/private backend
are deployed. The project connection and advisor 11 cutover are now verified
in this tenant; other tenants must confirm integration rollout before applying
the connection template and running `deploy-gateway-advisor`. Gateway PE approval
is needed only for later private ingress; it no longer blocks public deployment.
The historical `deploy_prompt_agents.py` still uses the original APIM definition:
do not use it to perform the dedicated-gateway cutover. Retain the old definition,
connection and captured serving version for rollback.

## 2. Add genuine IQ without rebuilding the index

The original `build_search_index.py` deletes/rebuilds its index: **do not run it
for this refresh**. The new operation only creates two named source/base
resources pointing at `contoso-policy-wordings`.

```powershell
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\iq-plan.json provision-iq
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\iq-config.json provision-iq --apply
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\iq-query.json query-iq --query "What clauses govern washing-machine escape of water, excess and trace-and-access?"
```

Review the plan before `--apply`. An existing resource with different
configuration fails rather than being overwritten; select new `--source` and
`--knowledge-base` names deliberately. Creation is conditional to avoid
overwriting a concurrent deployment. Provisioner needs Search Service
Contributor; retrieval callers, including the hosted triage identity, need
Search Index Data Reader at the appropriate scope and private reachability.

This GA path uses `2026-10-01`, **minimal, model-free extractive retrieval**.
It is a real knowledge base, not LLM query planning or graph retrieval.
Keep planning disabled until an explicitly supported planning model, Search
identity permissions and private model connection are verified. Do not
silently replace `gpt-4.1` or route the planner through an incompatible APIM
connection. Custom `openAICompatible` planner connections are a separate
preview gate.

In the existing triage `azd` environment, set all new deployment variables:

```powershell
azd env set POLICY_RETRIEVAL_MODE search
azd env set AZURE_AI_SEARCH_ENDPOINT https://aifoundrydemo3zbzsearch.search.windows.net
azd env set FOUNDRY_IQ_KNOWLEDGE_BASE insurance-policy-kb-v1
azd env set FOUNDRY_IQ_KNOWLEDGE_SOURCE insurance-policy-source-v1
```

Use `search` for the first compatibility deployment. After the direct IQ
probe and identity checks succeed, set `POLICY_RETRIEVAL_MODE` to `iq` and
deploy a new version. IQ failure must surface; there is no silent Search
fallback inside an IQ run. Both the original and migrated prompt advisor, and the adjudicator, retain
their original Search toolbox; this refresh does not claim their grounding
has changed.

## 3. Deploy the hosted source, then verify A2A

Follow the original guide's private-host setup and existing environment, not
a new foundation deployment. In each hosted project directory run `uv lock`
after dependency changes, then use the existing `azd deploy` workflow.
The triage runtime now requires its `.agent_configs` directory in the build
context; missing/invalid baseline configuration is a startup error.
Model selection comes from optimizer configuration, not a hardcoded prompt
or an environment variable that overrides a candidate.

Both manifests disable sensitive capture. Only enable it deliberately for
approved synthetic diagnostics with restricted retention. This does not
remove the documented public telemetry-ingestion exception.

The verified package set is `agent-framework-foundry==2.1.0`,
`agent-framework-foundry-hosting-responses==1.0.0rc1` and optimizer
`1.0.0b1`. The specialist additionally uses native A2A preview
`agent-framework-foundry-hosting-a2a==1.0.0a261215`. Hosting imports now come
from `agent_framework.foundry`. Both toolbox clients supply their URL explicitly
and auto-approve only the three existing read-only tools; unknown tools still
require approval.

In agents extension beta.16 the policy ID did not expand from an environment
placeholder. Use a literal full ARM ID and explicit fixed-version selectors.
The checked-in selectors are serving triage 11/specialist 10: keep the current
route pinned during a new source deployment, then select the new version only
after invocation checks. Changing the old `HOSTED_AGENT_SERVING_VERSION`
environment variable does not change these literal selectors.

Both `uv.lock` files were generated and used by locked Python 3.13 environments
on the jump host; they remain there, not in this checkout. Local PyPI TLS
handshakes failed without weakening TLS. Preserve the deployment-host locks
and record their hashes rather than claiming checked-in byte-reproducible builds.

The new A2A request uses JSON-RPC `SendMessage`, `A2A-Version: 1.0`,
`ROLE_USER`, and `returnImmediately: false`, without context/task continuation.
Do not send the old 0.3 `message/send` payload with a new header.

```powershell
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\a2a-plan.json provision-a2a
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\a2a-card.json provision-a2a --apply
```

The endpoint operation merges responses/A2A with existing protocols and
retains an existing card; the report records the prior configuration for
reviewed restoration. Verify a successful native adjudication in traces:
card retrieval alone does not establish protocol success. Give the calling
identity Foundry Agent Consumer at the target agent/project scope using its
principal object ID. Test an unauthorized principal separately. The narrow
Responses fallback remains for the precise hosted-unsupported error, not
authentication, rate-limit, failed-task or other errors.

## 4. Audit, then enforce hosted egress

`infra\policies\hosted-egress.bicep` is an additive resource-group template,
not part of foundation deployment. Collect required FQDNs from representative
traffic: identity, model, toolbox, Search, specialist, storage and telemetry.
Use Azure deployment what-if, then create the **new** demo-scoped policy in
Audit mode. Do not modify shared APIM/DNS or allow `*`.

Before attachment, GET the full policy ARM ID and confirm it exists. An
invalid policy reference can deploy while failing open. With a supported
agents extension (at least `1.0.0-beta.12`), add to the appropriate hosted
service in `azure.yaml`:

```yaml
policies:
  - type: rai_policy
    raiPolicyName: <existing-full-policy-ARM-resource-ID>
```

Create a new agent version/session and audit all core scenarios. Audit does
not block Deny rules, and transforms could still modify traffic; this
template includes no transforms. After review, redeploy the policy with
`mode=Enforced`, create a fresh session/version as required, and test a
controlled nonallowed destination plus approved dependencies. Do not claim
egress enforcement until both tests succeed. Governance preview is a
separate regional gate; Sweden Central support is not assumed.

Rollback: restore the prior version/policy attachment, return the scoped
policy to Audit, start a new session and revalidate the original workflow.
Do not delete an attached policy and assume the result fails closed.

## 5. Execute evaluation and reviewed improvement

The generated `candidate_response` strings are **not golden answers**.
The runner uses only the existing 15 queries. It records completed output
contracts, response IDs, reported usage, latency and hashes, not raw claims.

```powershell
$smoke = Get-ChildItem .\agents\claims-intake-triage-agent -Recurse -Filter '*_dg.jsonl' | Select-Object -First 1
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\baseline-smoke.json evaluate --dataset $smoke.FullName --serving-version "<independently-observed-version>"
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\baseline-holdout.json evaluate --dataset .\data\refresh-holdout.jsonl --serving-version "<independently-observed-version>"
```

The five holdout scenarios include seven turns: corrected USD loss, occupancy
correction, operative endorsement uncertainty, payment-authority refusal and
missing policy evidence. Multi-turn calls use the actual previous response
ID. Failed history blocks the follow-up rather than starting an unrelated
conversation. Reports explicitly label serving-version input as
the expected version; every completed response must independently attest that
agent/version in its output metadata. Missing or different references fail the turn.

Required release evidence still includes correlated retrieval/delegation/
skill spans, grounded and correct arithmetic, denied unauthorized callers,
human authorization, and cloud Insights/judge results where supported.
Text checks alone cannot prove these, so `release_eligible` stays false.
Protect raw service traces separately; sensitive-capture opt-in is not
required merely to record span names, status, timing and correlation IDs.

Use the existing `eval.yaml` and the current Foundry/`azd` optimization flow
only after private evaluator access is verified. Keep `refresh-holdout.jsonl`
out of candidate generation. Tool execution during optimization is real;
use only read-only or isolated synthetic tools. Capture job and candidate
IDs. Apply the selected candidate using the supported CLI, inspect the
resulting config, lock dependencies and deploy a new version deliberately.

```powershell
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\candidate-holdout.json evaluate --dataset .\data\refresh-holdout.jsonl --serving-version "<verified-candidate-version>"
.\.venv\Scripts\python.exe .\scripts\refresh_demo.py --output .\.artifacts\comparison.json compare --baseline .\.artifacts\baseline-holdout.json --candidate .\.artifacts\candidate-holdout.json
```

Comparison requires identical dataset hashes and complete case/turn sets.
Review every critical regression, not just averages. Report token usage and
latency separately from total compute/tool/inference cost. There is no
auto-promotion. Verify the actual serving version by invocation before and
after selection; reverting only `default_version` is not sufficient proof.
Reinvoke the holdout after rollback.

## 6. Remaining runtime gates and cleanup

The repository does **not** implement a consequential claim-write/payment
endpoint or claim native business-authority enforcement. Keep recommendations
read-only. A later synthetic draft exercise must authenticate approvers
outside model-provided arguments, bind approvals to operation/payload/expiry
and use external durable idempotency before adding a write tool.

Likewise, foreground Responses and conversation history do not implement
crash recovery. The resilience lab needs a verified server opt-in for
stored background responses, externally durable checkpoints, process-loss
injection and exactly-one synthetic side-effect evidence. This remains a
future exercise, not a gate for this user-scoped refresh: recovery and
consequential actions were explicitly excluded, as were optional advanced labs.

Keep all evidence under ignored `.artifacts\`, restrict access and retention,
and share only reviewed redacted reports. Remove only the new source/base
after no deployed version references them; never delete the original index,
policies, memory store or shared landing-zone resources. Optional-lab
cleanup and feature gates are in [the extension guide](labs/ignite-extensions.md).
