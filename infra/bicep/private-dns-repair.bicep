targetScope = 'resourceGroup'

type EndpointBinding = {
  privateEndpointName: string
  dnsZoneGroupName: string
  zones: string[]
}

param virtualNetworkName string = 'vnet-foundry-demo'

@description('Exact requiredZoneNames discovered from the existing services privateLinkResources. Review namespace ownership before deployment.')
@minLength(1)
param privateDnsZoneNames string[]

@description('Existing demo-owned endpoints and their inventoried empty DNS groups. Never use to replace a populated or centrally managed group.')
@minLength(1)
param privateEndpointBindings EndpointBinding[]

resource network 'Microsoft.Network/virtualNetworks@2024-05-01' existing = {
  name: virtualNetworkName
}
resource zones 'Microsoft.Network/privateDnsZones@2024-06-01' = [for zoneName in privateDnsZoneNames: {
  name: zoneName
  location: 'global'
}]
resource links 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = [for (zoneName, i) in privateDnsZoneNames: {
  parent: zones[i]
  name: 'foundry-demo'
  location: 'global'
  properties: {
    virtualNetwork: { id: network.id }
    registrationEnabled: false
  }
}]
resource endpoints 'Microsoft.Network/privateEndpoints@2024-05-01' existing = [for binding in privateEndpointBindings: {
  name: binding.privateEndpointName
}]
resource groups 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = [for (binding, i) in privateEndpointBindings: {
  parent: endpoints[i]
  name: binding.dnsZoneGroupName
  dependsOn: [links]
  properties: {
    privateDnsZoneConfigs: [for (zoneName, j) in binding.zones: {
      name: 'zone-${j}'
      properties: {
        privateDnsZoneId: resourceId('Microsoft.Network/privateDnsZones', zoneName)
      }
    }]
  }
}]

output linkedZoneCount int = length(zones)
output configuredEndpointCount int = length(groups)
