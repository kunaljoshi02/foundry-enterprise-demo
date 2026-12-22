# Policy advisor in Microsoft 365 Copilot and Teams

## Current deployment, 2026-12-22

**Channel endpoint configured; catalog publication is not complete.**
`policy-coverage-advisor` still serves fixed **11** in `rg-foundry-demo`,
Sweden Central, through the dedicated gateway connected model.
Its existing `responses` protocol and Entra authorization are retained.
The endpoint now also has:

```json
{
  "activity": {"enable_m365_public_endpoint": true}
}
```

and `BotServiceRbac` authorization for the intended **Shared / Just you**
publication. This is a service-managed, source-IP-filtered Microsoft 365/Bot
Service Activity exception, not account-wide public access. Foundry management,
Responses and other protocols stay private; Search/Storage/Cosmos stay private.
Final ARM reads confirm public access Disabled on all four services; an
authenticated public agent-management request was denied with HTTP 403.
No reverse proxy, separate Azure Bot Service or private gateway-ingress change
is required. The prompt agent uses Foundry channel translation; no hosted
native Activity adapter was added.

An existing-identity smoke returned a completed answer with sections 2.3/2.4
after the endpoint change:
`resp_0ace0464a483ea61006b2af353f49c87d1b3f9412b3467303e`.

Microsoft 365 rejected package validation with **403 `dependency_error`**:
the private host's managed identity is an application-only caller and the
service requires a **delegated user access token**. Request ID:
`e23422707096c679c4ce9e6bcf660ee6`.
Final endpoint read-back still reports `publish_approval_status: not_published`.
No validated ZIP or published title ID was returned. A device-code login was
offered but not completed; the unanswered login process was stopped. Start a
fresh login below; the previously displayed device code is no longer usable.

## Finish from the private jump host

Use Azure Bastion to open `vm-jump-foundry`. Sign in as the intended publisher
in the **demo tenant**, not a different Microsoft corporate tenant. The user
needs Foundry User on the project and appropriate Microsoft 365/Teams access.
An account connection in the Copilot desktop app is separate from this
Foundry publishing identity.

The isolated CLI profile below prevents selecting the VM's managed identity
or copying tokens from another machine. Azure CLI stores its normal user
sign-in cache locally on the host; do not print/export tokens.

```powershell
$env:AZURE_CONFIG_DIR = 'C:\foundry-refresh\m365-azure-auth'
az login --use-device-code --tenant 48640a7a-0e09-4f2d-87c1-d483b3c9519d
az account set --subscription b55aa044-0dd2-46bf-9ef5-31d5c3dee20c
Set-Location C:\foundry-refresh\repo

# Endpoint is already prepared; inspect instead of repeating prepare.
python .\scripts\publish_policy_channels.py status --output-dir C:\foundry-refresh\m365-policy

# Generate/validate the service-produced package using the delegated identity.
python .\scripts\publish_policy_channels.py package --apply --user-auth --output-dir C:\foundry-refresh\m365-policy
```

Inspect `C:\foundry-refresh\m365-policy\manifest.json` and
`policy-advisor-teams.zip`. Keep generated app/bot/Copilot identity fields
unchanged. Review the public [data-use notice](channel-data-use.md) and
[demo restrictions](channel-demo-terms.md); only synthetic questions are
allowed. Names/descriptions must not contain private claims or secrets.

After verifying the intended user account and package:

```powershell
python .\scripts\publish_policy_channels.py publish --apply --user-auth --publisher-user-confirmed --output-dir C:\foundry-refresh\m365-policy
python .\scripts\publish_policy_channels.py status --output-dir C:\foundry-refresh\m365-policy
```

Success requires a nonempty `titleId` in `publish-response.json`, not merely
HTTP 200 or a configured Activity route. The publish call asks Foundry to
register directly with Microsoft 365/Teams; do not create a separate bot as a
workaround. Bot-registration feature availability and tenant catalog policy
are independent service gates. An interrupted/uncertain publish must be
inspected before retrying, because republishing increments the app package.

In **Microsoft 365 Copilot** or **Teams**, sign into that same demo tenant,
open the agent/app store and find **Contoso Policy Coverage Advisor** under
**Your agents**. Install/open it and ask the synthetic HO-3 water question.
Verify a cited reply, the fixed version's Foundry trace, and a follow-up.
Catalog publication is not proof of installation or an actual channel reply.
If manual upload is needed, use the validated ZIP through Teams:
Apps > Manage your apps > Upload an app > Upload a custom app.
Tenant app policies may prohibit installation even for a Shared publication.

Shared visibility needs no tenant-wide admin approval, but users still need
Foundry permissions to call the agent. Organization-wide distribution is a
separate decision: `Tenant` plus `BotServiceTenant` requires Microsoft 365
admin approval and broadens caller access. Do not switch scope just to bypass
a delegated-login or catalog error.

After publishing, remove the temporary CLI session when appropriate:

```powershell
az logout
Remove-Item Env:\AZURE_CONFIG_DIR
```

## Rollback and boundaries

`C:\foundry-refresh\m365-policy\endpoint-before.json` preserves the original
Responses-only endpoint, Entra authorization and fixed version 11. To remove
the Activity exception without changing the model or agent version:

```powershell
python .\scripts\publish_policy_channels.py restore --apply --output-dir C:\foundry-refresh\m365-policy
```

This restores endpoint configuration; it does **not** remove an already
published Microsoft 365 catalog app. Catalog removal/disablement must be
handled separately through the publishing identity and tenant administration.
Do not enable Foundry account public access, add broad firewall rules or
expose backing services to solve a channel problem.

Sources: [Foundry REST/private-network publishing](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot-virtual-network)
and [Copilot/Teams publishing](https://learn.microsoft.com/en-us/azure/foundry/agents/how-to/publish-copilot).
