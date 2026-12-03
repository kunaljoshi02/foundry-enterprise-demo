targetScope = 'resourceGroup'

param gatewayName string = 'aigw-insurance3zbz'
param location string = 'swedencentral'
param virtualNetworkName string = 'vnet-foundry-demo'
param privateEndpointSubnetName string

@description('Discover the required zone from the deployed gateway privateLinkResources. Do not invent a hostname/zone or reuse the APIM DNS zone.')
@minLength(1)
param privateDnsZoneName string

resource gateway 'Microsoft.ApiManagement/aigateways@2026-11-01' existing = {
  name: gatewayName
}
resource network 'Microsoft.Network/virtualNetworks@2024-05-01' existing = {
  name: virtualNetworkName
}
resource subnet 'Microsoft.Network/virtualNetworks/subnets@2024-05-01' existing = {
  parent: network
  name: privateEndpointSubnetName
}
resource endpoint 'Microsoft.Network/privateEndpoints@2024-05-01' = {
  name: '${gatewayName}-pe'
  location: location
  properties: {
    subnet: { id: subnet.id }
    privateLinkServiceConnections: [{
      name: 'gateway'
      properties: {
        privateLinkServiceId: gateway.id
        groupIds: ['Gateway']
      }
    }]
  }
}
resource zone 'Microsoft.Network/privateDnsZones@2024-06-01' = {
  name: privateDnsZoneName
  location: 'global'
}
resource link 'Microsoft.Network/privateDnsZones/virtualNetworkLinks@2024-06-01' = {
  parent: zone
  name: '${gatewayName}-demo'
  location: 'global'
  properties: {
    virtualNetwork: { id: network.id }
    registrationEnabled: false
  }
}
resource zoneGroup 'Microsoft.Network/privateEndpoints/privateDnsZoneGroups@2024-05-01' = {
  parent: endpoint
  name: 'default'
  properties: {
    privateDnsZoneConfigs: [{
      name: 'gateway'
      properties: { privateDnsZoneId: zone.id }
    }]
  }
}
output privateEndpointId string = endpoint.id
