# Dedicated Azure AI Gateway: deployment and learning module

**Deployment target:** `aigw-insurance3zbz` in **`rg-foundry-demo`,
Sweden Central**. Keep the existing shared `apim-ailz-kj` in `rg-ai-landing-zone`
and its Foundry connection untouched for rollback. The existing advisor JSON
is the historical APIM definition; the new deployment operation reuses its
instructions/Search tool while explicitly selecting the dedicated connection.
No new model deployment, application runtime key or subscription-wide role is created.

**Live deployment, 2026-12-04:** `insurance-ai-gateway-public` succeeded.
The runtime base URL is
`https://aigw-insur-irenxk7v5qclw.swedencentral-01.ai.gateway.azure.com/default/models/openai/v1`,
model alias `insurance-chat`. Entra-authenticated Chat Completions and Responses
both returned 200 with the expected synthetic answers; anonymous and invalid-token
requests returned 401. The gateway's managed identity reaches existing
`gpt-4.1-2025-04-14` over the dedicated outbound subnet while Foundry, Search,
Storage and Cosmos public access remain Disabled.

The initial runtime returned 503 `App replicas are not ready` despite ARM
Succeeded. After an identical networking PATCH and subsequent startup, inference
worked; this does not establish whether the PATCH or elapsed startup time fixed
readiness. Do not equate ARM success with runtime readiness.
The signed-in user has AI Gateway Models User on the alias only. No application
runtime key was created or retrieved; the service did create its built-in active
`master` subscription. These checks used Entra tokens, not that built-in key;
this is not a claim that the service disables all key authentication.
Serving token/cost policies were read back, not deliberately exhausted.
A separate temporary one-token alias later returned 200 then explicit
token-limit 429. It and its two alias-scoped roles were removed; `insurance-chat`
was unchanged. Daily cost-limit denial remains untested.
**Application update, 2026-12-18:** Foundry connection
`aigw-insurance3zbz-model-gateway` is deployed using project managed identity.
Its connected-model probe succeeded, and advisor **11** now serves through
`insurance-chat`, returning sections 2.3/2.4, USD 500 excess and USD 5,000
trace/access limit. The project identity has alias-scoped Models User; the old
advisor version 10 and shared APIM are retained for rollback. Shared APIM is
unchanged. Private ingress is deferred, not required for this public phase.
The original APIM advisor returned HTTP 500 in the refreshed baseline probe:
its saved version is a configuration rollback, not a proven healthy failover.
Do not silently switch back to it during a demo.

**Public-ingress decision, 2026-12-04:** the user explicitly authorized deploying
the gateway publicly now, with private ingress later. This supersedes the
private-ingress deployment gate below, not the private Foundry backend or Entra
authentication. `gateway.bicep` retains a safe `Disabled` default;
`public-demo.bicepparam` explicitly selects `Enabled`, 20,000 tokens/minute and
$5/day in estimated model usage per identity. These are demo allowances, not a
total invoice cap. No public Foundry window is needed.

**Live access update, 2026-12-03:** Azure sign-in now works. Local public
Foundry probes still received `403` firewall denials, including a bounded
single-IP attempt; both windows restored the original private-only state
and removed their temporary rule. A separate private-path diagnosis found
four existing **empty** endpoint DNS groups. Deployment
`foundry-private-dns-refresh` repaired them using six new demo-owned private
zones/links. The existing jump host now resolves Foundry, Search, Blob and
Cosmos DB to private addresses; normal authenticated Foundry agent metadata
and Search schema reads returned **200 without DNS overrides**. An
authenticated request from outside the private network still returned 403.

At the end of the 2026-12-03 access-repair stage, the gateway was not created. Its documented
`Microsoft.Network/AllowPrivateEndpoints` enrollment was requested and is
**Pending** Microsoft approval. Request support for **Azure AI Gateway** with
summary **Enable private endpoints for Azure AI Gateway**; registration is
not approval. No shared APIM, ACR DNS, models, agent versions or gateway
connections were changed in this access-repair stage.

## Product and availability boundary

[Azure AI Gateway is now a standalone GA service][announcement], previously
previewed as the APIM AI Gateway tier. Provision
`Microsoft.ApiManagement/aigateways@2026-11-01`, **not** an APIM `service`
resource with an invented SKU. The template omits `sku`, as the official
[provisioning example][provision] does, to use the service default.

Service GA is not networking GA: outbound VNet integration and inbound Private
Link are preview. Private endpoints require subscription access approved by
Microsoft. The [official networking lab][network] documents
`Microsoft.Network/AllowPrivateEndpoints`; registering it yourself does not
bypass approval. **Do not deploy an unusable private gateway before checking
this access.** The explicitly authorized public-ingress alternative above skips
gateway Private Link only; outbound VNet integration still reaches private Foundry.

Foundry's connected-model integration is rolling out. [Microsoft Learn][foundry]
explicitly says aliases cannot be exposed to Agent Service until that integration
is available in the Foundry experience. The connection template and
`--integration-confirmed` switch are operator gates, not rollout bypasses.
If gated, retain the historical demo, label this module blocked, and request access.
Check regional pricing before deployment: model budgets do not cap gateway,
private-endpoint, networking or hosted-compute charges.

## 1. Authenticate and review the network

Use an approved interactive identity. On this Windows host, Azure PowerShell
can populate the credential cache used by the Python helper:

```powershell
Connect-AzAccount -Tenant '48640a7a-0e09-4f2d-87c1-d483b3c9519d' -Subscription 'b55aa044-0dd2-46bf-9ef5-31d5c3dee20c'
```

For the gateway commands, install/sign in to Azure CLI separately if absent,
and install the published `aigateway` extension using its [official setup][setup].
Use CLI >= 2.75; verify `az aigateway version` and the selected subscription.
Do not paste tokens, keys or passwords into chat.

Inventory before mutation:

```powershell
$RG = 'rg-foundry-demo'
$Gateway = 'aigw-insurance3zbz'
$VNet = 'vnet-foundry-demo'
$Account = 'aifoundrydemo3zbz'
az account show --query '{subscription:id,tenant:tenantId}' -o json
az feature show --namespace Microsoft.Network --name AllowPrivateEndpoints --query properties.state -o tsv
$subnets = az network vnet subnet list -g $RG --vnet-name $VNet -o json | ConvertFrom-Json
$subnets | Select-Object name,addressPrefix,addressPrefixes,delegations
az cognitiveservices account show -g $RG -n $Account --query '{id:id,endpoint:properties.endpoint,public:properties.publicNetworkAccess,localAuthDisabled:properties.disableLocalAuth}' -o json
az cognitiveservices account deployment show -g $RG -n $Account --deployment-name gpt-4.1 --query properties.model -o json
```

Stop on a nonzero command exit, wrong subscription, missing managed identities,
missing Responses support or an unapproved region/model/preview.
Create a **new empty outbound subnet**, same subscription/region, minimum /27,
delegated to `Microsoft.App/environments`. Select its prefix only after checking
all existing allocations, address spaces and routes; no CIDR is guessed here.
Never reuse the occupied agent or MCP subnet or replace the VNet/subnet collection.
Use a different, nondelegated existing PE subnet for inbound Private Link.
Verify the existing Foundry private DNS zones resolve from this VNet; do not
reconfigure shared landing-zone DNS.

## 2. Provision only demo-owned gateway assets

For a new environment, required inputs below must not use guessed network/budget
values. Set `$BackendSubnetId`, `$DailyBudgetUsd`, and `$PeSubnetName` from the
reviewed inventory. The budget is an **estimated daily model cost per authenticated
identity in USD**, not a total invoice cap.

For this demo's authorized public phase, the reviewed new subnet is
`aigateway-backend-subnet`, `10.100.4.0/27`, in the existing `vnet-foundry-demo`.
It does not overlap any inventoried subnet. `backend-subnet.bicep` adds that child
resource without replacing the VNet or existing subnet collection. Public ingress
does not require the pending inbound Private Endpoint feature:

The subnet command below is initial provisioning only. Azure automatically
attached an empty-rule NSG during deployment. Before any subnet redeployment,
preserve that NSG and other live properties in the reviewed inputs/template;
stop if what-if would remove or replace them. Do not rerun an empty-subnet
definition against an integrated subnet without reviewing the diff.

```powershell
az deployment group what-if -g $RG --template-file .\infra\ai-gateway\backend-subnet.bicep --parameters addressPrefix=10.100.4.0/27
az deployment group create -g $RG -n insurance-gateway-backend-subnet --template-file .\infra\ai-gateway\backend-subnet.bicep --parameters addressPrefix=10.100.4.0/27
az deployment group what-if -g $RG --parameters .\infra\ai-gateway\public-demo.bicepparam
az deployment group create -g $RG -n insurance-ai-gateway-public --parameters .\infra\ai-gateway\public-demo.bicepparam
# Grant only the intended caller access to the model alias; no application key.
az deployment group create -g $RG -n insurance-gateway-runtime-access --template-file .\infra\ai-gateway\runtime-access.bicep --parameters principalId="<signed-in-user-object-id>"
```

In Azure PowerShell, compile the Bicep/parameters first and use
`Get-AzResourceGroupDeploymentWhatIfResult` / `New-AzResourceGroupDeployment`
with Incremental mode. `modelDeploymentName` is intentionally distinct from the
deployment operation's `DeploymentName` parameter alias.
Review only new demo gateway, dedicated subnet and account/alias-scoped role changes.

For private ingress later, first obtain approval and create the gateway PE:

```powershell
az deployment group what-if -g $RG --template-file .\infra\ai-gateway\gateway.bicep --parameters backendSubnetId=$BackendSubnetId dailyBudgetUsd=$DailyBudgetUsd
# Apply only after reviewing the diff: no shared APIM, new models, keys or foundation.
az deployment group create -g $RG -n insurance-ai-gateway --template-file .\infra\ai-gateway\gateway.bicep --parameters backendSubnetId=$BackendSubnetId dailyBudgetUsd=$DailyBudgetUsd
$GatewayId = az aigateway show -g $RG -n $Gateway --query id -o tsv
$links = az rest --method get --url "https://management.azure.com$GatewayId/privateLinkResources?api-version=2026-11-01" -o json | ConvertFrom-Json
$gatewayLinks = @($links.value | Where-Object { $_.properties.groupId -eq 'Gateway' })
if ($gatewayLinks.Count -ne 1) { throw 'Expected exactly one Gateway Private Link resource.' }
$zones = @($gatewayLinks[0].properties.requiredZoneNames)
if ($zones.Count -ne 1) { throw 'Review the required private DNS zones before continuing.' }
$Zone = $zones[0]
az deployment group what-if -g $RG --template-file .\infra\ai-gateway\private-endpoint.bicep --parameters privateEndpointSubnetName=$PeSubnetName privateDnsZoneName=$Zone
az deployment group create -g $RG -n insurance-gateway-pe --template-file .\infra\ai-gateway\private-endpoint.bicep --parameters privateEndpointSubnetName=$PeSubnetName privateDnsZoneName=$Zone
```

This PE template creates a **demo-owned** required DNS zone/link. First check
for an existing linked zone of that name. If DNS is centrally owned or already
linked, stop and use the approved existing zone for the PE's DNS zone group
instead; do not create a competing zone/link or take ownership of shared DNS.
Only run these templates against their reviewed demo-owned resource names.
Rerunning them replaces this alias's full route/policy arrays; preserve any
subsequent deliberate changes rather than overwriting them.

For the final private topology, set `publicNetworkAccess=Disabled` **after**
the private route works. Verify resource completion,
PE **Approved** state, private DNS resolution and connectivity from the private
client/project network. A successful ARM deployment alone proves none of these.
The backend provider reads the account endpoint from ARM; no `.openai.azure.com`
hostname is guessed. Its managed identity gets Foundry User on this account only.
Native token and cost policies count validated `identity`, not `x-user-id`.

During the public phase, validate an authenticated completion against
`<gatewayUrl>/default/models/openai/v1/chat/completions` with model
`insurance-chat`, and verify an unauthenticated request is rejected. No application
API key is provisioned or retrieved. The platform's built-in `master` subscription
exists separately. The public endpoint is internet-routable, not anonymous.
Keep Foundry public access Disabled throughout.

### Later private-ingress migration

Once `AllowPrivateEndpoints` is Registered, discover the gateway's required
private DNS zone and deploy the reviewed PE/DNS template above. Prove a model
call from the jump host through normal private DNS first. Then change
`public-demo.bicepparam` to `publicNetworkAccess = 'Disabled'` (or use an
equivalent private parameter file), review and redeploy. Verify private model
calls still work and the public endpoint rejects calls. Do not retain an
Enabled deployment parameter that would accidentally reopen ingress later.
Outbound integration, the existing Foundry private endpoint and model alias stay.

## 3. Add the Foundry connection, then stage the advisor cutover

After confirming the Foundry integration and its private route are supported,
set `$ModelVersion` to the actual existing deployment version from step 1:

```powershell
az deployment group what-if -g $RG --template-file .\infra\ai-gateway\foundry-connection.bicep --parameters foundryIntegrationAvailable=true modelVersion=$ModelVersion
az deployment group create -g $RG -n insurance-gateway-connection --template-file .\infra\ai-gateway\foundry-connection.bicep --parameters foundryIntegrationAvailable=true modelVersion=$ModelVersion
python .\scripts\refresh_demo.py --output .\.artifacts\gateway-advisor-plan.json deploy-gateway-advisor
python .\scripts\refresh_demo.py --output .\.artifacts\gateway-advisor.json deploy-gateway-advisor --integration-confirmed --previous-serving-version "<independently-observed-version>" --apply
```

The connection uses project managed identity and
`https://azure-api.net/aigateway`, with the gateway **AI Gateway Models User**
role on its dedicated workspace. Direct gateway clients instead use the
current [runtime Entra contract][identity] (`https://ai.gateway.azure.com`);
do not interchange the Foundry connector audience and direct-client scope.
Gateway-to-Foundry managed identity separately uses
`https://cognitiveservices.azure.com/`.

The operation captures the previous version, probes the connected model through
Foundry Responses, saves a local rollback definition **before** creating a new
advisor version, and reads that version back. The target model is
`aigw-insurance3zbz-model-gateway/insurance-chat`. Verify the actually served
version and a cited coverage answer afterward. Configuration read-back is not
serving-route or Search-tool proof.

## 4. Authorized temporary public Foundry window

The user explicitly authorized a temporary exception for the **existing Foundry
account only**. This supersedes the earlier blanket "never enable public" rollout
instruction, not the final private architecture. Sign-in remains mandatory.
By default the helper changes only `publicNetworkAccess`; it requires key authentication
already disabled, keeps Entra/RBAC, existing firewall rules and private endpoints intact,
and does not touch Search, Storage, Cosmos DB, the gateway or the public Memory
project. Existing firewall denies and local private DNS can still block access.
Do not widen them or expose dependencies silently.

An explicit `--allow-ip <public-IPv4>` temporarily appends one rule to an
existing deny-by-default firewall, without changing its default action.
Restoration removes only that added rule, preserving pre-existing and concurrent
rules; unexpected concurrent changes are reported for review. CIDR ranges,
private addresses and IPv6 are rejected. This is a limited public-network
exception, not evidence that a VNet-injected project accepts public agent calls.
The deployment client also allows a longer SDK subprocess timeout for cold
Azure PowerShell starts; that timeout persisted after the user signed in.

```powershell
python .\scripts\refresh_demo.py --output .\.artifacts\access-status.json foundry-access --action status
# Explicit metadata-only scope: never probes or opens the private Search endpoint.
python .\scripts\refresh_demo.py --output .\.artifacts\metadata-only.json preflight --foundry-only
# No --apply: plan only, no Azure authentication or changes.
python .\scripts\refresh_demo.py --output .\.artifacts\access-plan.json foundry-access --action run --run python .\scripts\refresh_demo.py --output .\.artifacts\gateway-advisor.json deploy-gateway-advisor --integration-confirmed --previous-serving-version "<version>" --apply
# Actual bounded window: records original state BEFORE opening, restores in finally.
python .\scripts\refresh_demo.py --output .\.artifacts\access-window.json foundry-access --action run --apply --window-seconds 900 --run python .\scripts\refresh_demo.py --output .\.artifacts\gateway-advisor.json deploy-gateway-advisor --integration-confirmed --previous-serving-version "<version>" --apply
# Recovery after process termination, lost connectivity or a failed restoration:
python .\scripts\refresh_demo.py --output .\.artifacts\access-restore.json foundry-access --action restore --apply
```

Normal exit, command failure and timeout all attempt restoration and read-back.
A process/host crash or revoked ARM access can defeat `finally`: the recovery
journal is durable, not an Azure-side automatic expiry. **Treat a restoration
failure as urgent; do not claim the account is private.** Preserve the journal
and restore through an authenticated ARM/portal session if necessary.
After a completed window, keep its journal as evidence; use a new `--journal`
path for another window (the helper refuses to overwrite an existing journal).
Verify public access is denied and the private workflow still works afterward.
Restoring `Disabled` does not remove existing private endpoints.

Public Foundry access can support local agent configuration/Foundry calls, but
does **not** make direct private Search/IQ operations, the jump host, or the new
gateway publicly reachable. Continue those stages from the private network.

### Private DNS repair and rollback

The deployed repair is reproducible from
`infra\bicep\private-dns-repair.bicep` and its `.bicepparam` file. Inputs were
discovered from each existing service's `privateLinkResources`, checked against
subscription DNS ownership, and reviewed in ARM what-if: six new zones, six new
VNet links, four existing empty DNS-group updates, **no other resource changes**.
The deployment uses Incremental mode in `rg-foundry-demo`. It does not modify
the shared landing zone, existing ACR DNS group or any public-access setting.

Before reusing these files elsewhere, inventory actual groups and namespaces;
never overwrite a populated/centrally managed group. DNS zones are billable.
For this deployment's rollback, restore only the four groups' previously empty
`privateDnsZoneConfigs`, then remove only these six new links/zones after checking
references. Do not delete the private endpoints, VNet or resource group.
That rollback restores the previously broken DNS baseline; it is not a recovery
to a working private application.

## 5. Show the new capabilities with evidence

| Exercise | Required observed result / rollback |
| --- | --- |
| Stable alias + keyless inference | Correlate a synthetic advisor response through `insurance-chat`, project identity and backend deployment. Unauthorized caller denied. Keep the original APIM version/connection available |
| Token and estimated-cost policies | Use an isolated test alias/identity and a deliberately low limit; observe a real 429 and identity attribution. Demonstrate another authorized identity's separate counter. Restore the reviewed complete policy array; cost accounting is estimated |
| Priority/weighted routing and failover | Register a second **already approved existing** deployment first. Use native alias targets, lower numeric priority first and weights within a tier. Inject controlled failure; observe the actual backend selected. One backend is not failover evidence; snapshot/restore the complete route array |
| MCP federation + tool allow/block lists | Follow [labs 04/05][mcp] with an isolated synthetic, read-only MCP backend and Tools User authorization. Observe actual discovery, an allowed call and a blocked call before adding a Foundry toolbox connection. Not provisioned here; do not proxy a consequential tool or claim all tools are governed |
| Monitoring and chargeback | Configure an approved exporter using [labs 13/14][telemetry], correlate gateway/request/identity/model traces and usage. Review retention and exclude prompt/body capture. No exporter is deployed by these templates |
| Advanced safety / automatic model selection | Explicitly gated extension: router and poisoned-tool protections have preview constraints. Content-safety CLI commands are disabled in extension 1.0.0b34; use current verified portal/API contracts, not invented switches |

Only the selected advisor route is migrated. Hosted triage/adjudicator direct
model calls and direct tools remain outside gateway governance until separately
wired and evidenced.

Rollback the advisor first: use the saved prior immutable version where explicit
version routing is supported, or create a new version from the saved prior
`description`/`definition` and independently verify that it is serving. Setting
`default_version` alone is not proof for `@latest`. Restore any public window.
Leave the shared APIM untouched. Remove only specifically inventoried new
gateway/PE/DNS-link/role/connection/subnet resources after checking references;
**never delete `rg-foundry-demo` or `rg-ai-landing-zone`**.

[announcement]: https://techcommunity.microsoft.com/blog/IntegrationsonAzureBlog/azure-ai-gateway-is-now-generally-available-ship-faster-stay-in-control/4572644
[provision]: https://github.com/Azure/aigateway/blob/main/labs/01-provision-gateway/infra/gateway.bicep
[network]: https://github.com/Azure/aigateway/tree/main/labs/18-private-networking
[foundry]: https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/ai-gateway
[setup]: https://github.com/Azure/aigateway/blob/main/labs/SETUP.md
[identity]: https://github.com/Azure/aigateway/tree/main/labs/11-entra-rbac
[mcp]: https://github.com/Azure/aigateway/tree/main/labs/04-federate-mcp-tools
[telemetry]: https://github.com/Azure/aigateway/tree/main/labs/14-otel-chargeback
