targetScope = 'resourceGroup'

@minLength(3)
@maxLength(24)
param gatewayName string = 'aigw-insurance3zbz'

param location string = 'swedencentral'
param foundryAccountName string = 'aifoundrydemo3zbz'
param modelDeploymentName string = 'gpt-4.1'
param aliasName string = 'insurance-chat'

@description('Required reviewed subnet ID: empty dedicated /27 or larger, same region/subscription, delegated to Microsoft.App/environments.')
@minLength(1)
param backendSubnetId string

@description('Explicitly reviewed daily estimated model-usage allowance per identity in USD. Does not cap gateway service/network/compute charges.')
@minValue(1)
param dailyBudgetUsd int

@minValue(1)
param tokensPerMinute int = 20000

@description('Disabled by default. Enabled is an explicit temporary public-ingress deployment choice; backend routing stays private.')
@allowed(['Disabled', 'Enabled'])
param publicNetworkAccess string = 'Disabled'

resource account 'Microsoft.CognitiveServices/accounts@2026-09-01' existing = {
  name: foundryAccountName
}

// Standalone service, not Microsoft.ApiManagement/service with a renamed SKU.
// Contract: https://learn.microsoft.com/azure/templates/microsoft.apimanagement/2026-11-01/aigateways
resource gateway 'Microsoft.ApiManagement/aigateways@2026-11-01' = {
  name: gatewayName
  location: location
  identity: { type: 'SystemAssigned' }
  tags: { workload: 'foundry-insurance-demo' }
  properties: {
    publicNetworkAccess: publicNetworkAccess
    backend: { subnet: { id: backendSubnetId } }
  }
}

var foundryUserRole = '53ca6127-db72-4b80-b1b0-d745d6d5456d'
resource backendRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(account.id, gateway.id, foundryUserRole)
  scope: account
  properties: {
    principalId: gateway.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', foundryUserRole)
  }
}

resource workspace 'Microsoft.ApiManagement/aigateways/workspaces@2026-11-01' existing = {
  parent: gateway
  name: 'default'
}

var backendEndpoint = account.properties.endpoint
resource provider 'Microsoft.ApiManagement/aigateways/workspaces/modelProviders@2026-11-01' = {
  parent: workspace
  name: 'insurance-foundry'
  dependsOn: [backendRole]
  properties: {
    modelProviderType: 'Foundry'
    displayName: 'Existing private insurance Foundry account'
    foundry: {
      endpoint: {
        url: endsWith(backendEndpoint, '/') ? backendEndpoint : '${backendEndpoint}/'
      }
      resourceIds: [account.id]
    }
    authentication: {
      managedIdentity: { resource: 'https://cognitiveservices.azure.com/' }
    }
  }
}

resource model 'Microsoft.ApiManagement/aigateways/workspaces/modelProviders/models@2026-11-01' = {
  parent: provider
  name: modelDeploymentName
  properties: {
    displayName: modelDeploymentName
    supportedEndpoints: [
      '/openai/v1/chat/completions'
      '/openai/v1/responses'
    ]
    deployment: {
      resourceId: '${account.id}/deployments/${modelDeploymentName}'
      modelName: modelDeploymentName
    }
  }
}

resource alias 'Microsoft.ApiManagement/aigateways/workspaces/aliases@2026-11-01' = {
  parent: workspace
  name: aliasName
  properties: {
    aliasName: aliasName
    backendModels: [{ resourceId: model.id, priority: 0, weight: 100 }]
    policies: [
      {
        type: 'tokenLimit'
        id: guid(gateway.id, aliasName, 'tokenLimit')
        period: 'minute'
        count: tokensPerMinute
        counterKey: ['identity']
      }
      {
        type: 'costLimit'
        id: guid(gateway.id, aliasName, 'costLimit')
        period: 'day'
        amount: dailyBudgetUsd
        counterKey: ['identity']
      }
    ]
  }
}

output gatewayId string = gateway.id
output gatewayPrincipalId string = gateway.identity.principalId
output gatewayUrl string = 'https://${gateway.properties.frontend.defaultHostname}'
output modelBaseUrl string = 'https://${gateway.properties.frontend.defaultHostname}/default/models/openai/v1'
output modelAlias string = alias.name
