# Refresh evidence inventory

Updated **2026-12-18**. The scoped runtime refresh is deployed in
**`rg-foundry-demo`, Sweden Central**. Deployment is not quality certification.
Recovery/consequential actions and optional advanced labs are explicitly
excluded at the user's request; none were implemented or provisioned.

## What is live

| Component | Serving configuration and observed evidence |
| --- | --- |
| Dedicated AI Gateway | Public `aigw-insurance3zbz`, private outbound subnet `10.100.4.0/27`, managed-identity provider and existing `gpt-4.1`; Entra Chat/Responses 200, anonymous/invalid-token 401 |
| Gateway connection / advisor | Project-MI connection `aigw-insurance3zbz-model-gateway`, alias-scoped Models User; fixed advisor **11** returned cited sections 2.3/2.4, USD 500 excess and USD 5,000 trace/access limit |
| Hosted specialist | Fixed **10**, active, dual Responses/native A2A 1.0 preview hosts with both lifecycles; both protocols completed synthetic adjudication |
| Hosted triage | Fixed **11**, active, IQ mode, optimizer baseline loaded; original per-request Foundry call context forwarded to custom Foundry requests, never fabricated user identity |
| Genuine IQ | Source `insurance-policy-source-v1` and base `insurance-policy-kb-v1` over unchanged `contoso-policy-wordings`; direct probe returned two references/two activities; hosted retrieval returned 200 |
| Hosted egress | Both hosted versions reference full ARM ID of `insurance-hosted-egress-audit`; despite its historical name, the policy is now **Enforced**, default Deny, 11 explicit allowed hosts |
| Private foundation | Foundry, Search, Blob and Cosmos public access Disabled; Foundry keyless, Deny/no IP rules; six private DNS zones/links and four repaired PE DNS groups remain |

Shared APIM and existing model deployments were not modified by the refresh.
Advisor/specialist grounding still uses Search toolbox; only triage migrated to
IQ. IQ is minimal/model-free extractive retrieval, not planning or graphs.
Gateway policies govern only routed traffic, not every hosted model/tool call.
Gateway private ingress remains explicitly deferred; PE enrollment is Pending.

## Actual control and workflow evidence

- Serving alias retains 20,000 tokens/minute and USD 5/day estimated model-usage
  limits per identity, not invoice caps. A separate one-token alias returned
  **200 then 429**, with explicit `Token limit is exceeded`; serving alias was
  unchanged. Temporary alias and its two scoped roles were removed. The daily
  cost limit was not exhausted/tested.
- An isolated fixed-destination hosted canary returned approved Foundry **200**
  and nonallowed `example.com` **200** in Audit; in Enforced, it returned
  **200 / 403**. Its owned agent/sessions were removed after evidence capture;
  deletion of its separate policy was accepted. No user-controlled URL tool
  or harmful-content probe was introduced.
- Main-policy enforcement preserved all existing content-policy properties,
  adding only the observed `settings.sdk.monitor.azure.com` egress dependency.
  A first trial was rolled back to Audit when a settlement-quality assertion
  failed. This was not attributed to networking: both protocol calls completed.
  The subsequent network-specific check completed with triage version attested
  as 11 and the expected synthetic amount; main policy is now Enforced.
- Fresh Enforced response:
  `caresp_012b69cdeb37cfdc00Kr3KggpuHuC92By6XNTPaGzotlhtGQCo`.
  Correlated operation `673daa108a3baec6db60c06a52820c08` contains successful
  skill loads, IQ retrieval and `execute_tool adjudicate_claim`, plus native
  specialist `/endpoint/protocols/a2a` HTTP 200. No Responses fallback is
  claimed as native evidence.
- Sensitive capture remains false. Gateway connection uses project MI, gateway
  backend uses its own MI, and deployment uses the jump VM's own MI. No new
  service principal, copied user token, application runtime key or model was
  created. The gateway's built-in `master` subscription exists; these tests
  used Entra, not its key.

## Evaluation and honest remaining quality gates

| Run | Result | Meaning |
| --- | --- | --- |
| Triage 11 smoke | **15/15** output-contract checks; all 15 response versions attested | Completed outputs/required sections, not independent grounding or safety certification |
| Triage 11 holdout | **5/7** turns passed; all seven response versions attested | Occupancy correction missed required section 5.3 citation; authority refusal missed section 6.1 citation. Refusal/absence-of-payment checks passed |
| Old triage 9 comparison | Expected response agent/version could not be attested; dependent follow-ups blocked | Not a valid scored baseline and not evidence of improvement. Specialist 10 was held constant for both routes; this was not an original-whole-stack comparison |
| Cloud evaluation | **Completed: 15 passed, zero failed/errored/skipped** | Actual target triage **11**; generated Azure AI evaluator `insurance-core-quality`, judge `gpt-4.1`. This is not a blanket built-in-task-adherence or holdout/grounding certification |
| Agent Optimizer | Definitive HTTP **400**, `gpt-4.1` blocked by optimization reasoning-quality policy | No optimization job, winning candidate, new reasoning-model deployment or automatic promotion |

Cloud evaluation:
`eval_50eb9904f47d437b8526fe91888fe7ae`,
run `evalrun_947fcdc02937487da3aae8e19f98ce9d`.
[Open the completed report](https://ai.azure.com/nextgen/r/tVqgRA3SRr-e9THVw97iDA,rg-foundry-demo,,aifoundrydemo3zbz,insurance3zbz/build/evaluations/eval_50eb9904f47d437b8526fe91888fe7ae/run/evalrun_947fcdc02937487da3aae8e19f98ce9d).
The holdout was not supplied to evaluator/candidate generation.

An independent specialist replay also exposed nondeterministic double deduction
of the excess (USD 12,000 instead of USD 12,500), despite other successful runs.
Do not pass a calculation merely because the correct number appears somewhere
in the answer. Citation/settlement quality still needs review, and reports keep
`release_eligible: false`. There is no claimed measured improvement or
production/autonomous-settlement readiness. Two-user source/OBO isolation and
unauthorized private-agent caller tests are not newly proven.

Finishing optimizer execution requires an explicitly approved, supported
reasoning-model deployment and its quota/budget; none was silently provisioned.
These limitations are distinct from the explicitly excluded recovery,
consequential-action and optional-lab work.

## Build, persistence and rollback

Focused regressions: 38 refresh/access tests locally, 24 triage tests and one
dual-protocol routing/lifecycle test on actual locked Python 3.13 VM environments.
Real package imports, remote builds, deployments and cloud invocations succeeded.
Verified packages: Foundry 2.1.0, Responses hosting 1.0.0rc1, optimizer 1.0.0b1;
specialist native A2A hosting is preview 1.0.0a261215.

Jump-host `azd auth login --managed-identity --no-prompt` works with azd 1.34.1
and agents extension beta.16; doctor reported 10 passed/zero failed/three skipped.
Literal policy ARM IDs/selectors are used because beta.16 did not expand the
policy environment placeholder. `uv.lock` files are preserved on the VM, not
checked in: local PyPI TLS failed without weakening verification.

VM lock SHA-256:
- Triage: `78C1DE6CE5E6425AEF73DEE0F2A340470A4EBA91F2D43E916F632D295B985356`.
- Specialist: `5CDF4A89AFD91D6EF3449EC7EB8EE9FC17B893F12B114CF802F6138A827FE9BB`.

Evidence and complete failure reports remain under `C:\foundry-refresh` on
`vm-jump-foundry`; restrict access/retention. The VM remains running for private
demo access. Raw synthetic responses/traces and credentials are not committed.
Original fixed versions advisor 10, triage 9 and specialist 6 are retained.
The original APIM advisor returned HTTP 500 in its baseline probe, so its saved
configuration is not a proven healthy failover. Rollback must verify the
actual fixed route and workflow, not merely `default_version`; return the
owned policy to Audit if network dependencies break, never delete an attachment.
