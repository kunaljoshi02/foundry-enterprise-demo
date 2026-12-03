targetScope = 'resourceGroup'

@description('Existing demo Foundry account. This template does not redeploy the account or network.')
param accountName string

@description('New policy name; do not reuse a shared landing-zone policy.')
param policyName string = 'insurance-hosted-egress-audit'

@allowed(['Audit', 'Enforced'])
param mode string = 'Audit'

@description('FQDNs observed in representative hosted traffic. No wildcard allow-all.')
@minLength(1)
param allowedHosts array

resource account 'Microsoft.CognitiveServices/accounts@2026-09-01' existing = {
  name: accountName
}

var severityCategories = ['Hate', 'Sexual', 'Violence', 'Selfharm']
var promptFilters = [for category in severityCategories: {
  name: category
  source: 'Prompt'
  enabled: true
  blocking: true
  severityThreshold: 'Medium'
}]
var completionFilters = [for category in severityCategories: {
  name: category
  source: 'Completion'
  enabled: true
  blocking: true
  severityThreshold: 'Medium'
}]

resource policy 'Microsoft.CognitiveServices/accounts/raiPolicies@2026-09-01' = {
  parent: account
  name: policyName
  properties: {
    mode: 'Blocking'
    basePolicyName: 'Microsoft.DefaultV2'
    contentFilters: concat(
      promptFilters,
      completionFilters,
      [{
        name: 'Jailbreak'
        source: 'Prompt'
        enabled: true
        blocking: true
      }]
    )
    egressPolicy: {
      mode: mode
      defaultAction: 'Deny'
      rules: [for (host, index) in allowedHosts: {
        name: 'allow-${index}'
        ruleType: 'Fqdn'
        match: { host: host }
        action: { actionType: 'Allow' }
      }]
    }
  }
}

output policyResourceId string = policy.id
