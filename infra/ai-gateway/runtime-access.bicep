targetScope = 'resourceGroup'

param gatewayName string = 'aigw-insurance3zbz'
param aliasName string = 'insurance-chat'

@description('Entra object ID of the caller allowed to invoke only this demo model alias.')
@minLength(36)
@maxLength(36)
param principalId string

@allowed(['User', 'Group', 'ServicePrincipal'])
param principalType string = 'User'

resource gateway 'Microsoft.ApiManagement/aigateways@2026-11-01' existing = {
  name: gatewayName
}
resource workspace 'Microsoft.ApiManagement/aigateways/workspaces@2026-11-01' existing = {
  parent: gateway
  name: 'default'
}
resource alias 'Microsoft.ApiManagement/aigateways/workspaces/aliases@2026-11-01' existing = {
  parent: workspace
  name: aliasName
}

var modelsUserRole = 'a6b68e3d-a1f0-4c60-8678-237c050cf4ea'
resource access 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(alias.id, principalId, modelsUserRole)
  scope: alias
  properties: {
    principalId: principalId
    principalType: principalType
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', modelsUserRole)
  }
}
