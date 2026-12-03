targetScope = 'resourceGroup'

@description('Required operator confirmation of Foundry gateway integration rollout and supported private route; not a way to bypass a missing tenant feature.')
@allowed([true])
param foundryIntegrationAvailable bool
param gatewayName string = 'aigw-insurance3zbz'
param foundryAccountName string = 'aifoundrydemo3zbz'
param projectName string = 'insurance3zbz'
param aliasName string = 'insurance-chat'
param modelName string = 'gpt-4.1'

@description('Actual model version read from the existing deployment, not a guessed catalog version.')
param modelVersion string

var connectionName = '${gatewayName}-model-gateway'
resource gateway 'Microsoft.ApiManagement/aigateways@2026-11-01' existing = {
  name: gatewayName
}
resource workspace 'Microsoft.ApiManagement/aigateways/workspaces@2026-11-01' existing = {
  parent: gateway
  name: 'default'
}
resource account 'Microsoft.CognitiveServices/accounts@2026-09-01' existing = {
  name: foundryAccountName
}
resource project 'Microsoft.CognitiveServices/accounts/projects@2025-06-01' existing = {
  parent: account
  name: projectName
}
var modelsUserRole = 'a6b68e3d-a1f0-4c60-8678-237c050cf4ea'
resource callerRole 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(workspace.id, project.id, modelsUserRole)
  scope: workspace
  properties: {
    principalId: project.identity.principalId
    principalType: 'ServicePrincipal'
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', modelsUserRole)
  }
}
var gatewayUrl = 'https://${gateway.properties.frontend.defaultHostname}'
resource connection 'Microsoft.CognitiveServices/accounts/projects/connections@2025-06-01' = {
  parent: project
  name: connectionName
  dependsOn: [callerRole]
  properties: {
    category: 'ApiManagement'
    target: '${gatewayUrl}/default/models/openai/v1'
    #disable-next-line BCP036
    authType: 'ProjectManagedIdentity'
    audience: 'https://azure-api.net/aigateway'
    isSharedToAll: false
    metadata: {
      apimResourceKind: 'AiGateway'
      apimResource: string({
        id: gateway.id
        name: gateway.name
        gatewayUrl: gatewayUrl
        location: gateway.location
        subscriptionId: subscription().subscriptionId
        resourceGroup: resourceGroup().name
      })
      deploymentInPath: 'false'
      inferenceAPIVersion: ''
      upstreamSurface: 'responses'
      models: string([{
        name: aliasName
        properties: {
          model: { name: modelName, version: modelVersion, format: 'OpenAI' }
        }
      }])
    }
  }
}
output foundryModel string = '${connection.name}/${aliasName}'
output rolloutConfirmed bool = foundryIntegrationAvailable
