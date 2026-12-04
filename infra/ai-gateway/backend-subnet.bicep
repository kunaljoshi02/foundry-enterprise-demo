targetScope = 'resourceGroup'

param virtualNetworkName string = 'vnet-foundry-demo'
param subnetName string = 'aigateway-backend-subnet'

@description('Reviewed unused prefix within the existing VNet, at least /27. Never reuse an occupied subnet.')
@minLength(1)
param addressPrefix string

resource network 'Microsoft.Network/virtualNetworks@2024-05-01' existing = {
  name: virtualNetworkName
}

resource subnet 'Microsoft.Network/virtualNetworks/subnets@2024-05-01' = {
  parent: network
  name: subnetName
  properties: {
    addressPrefix: addressPrefix
    delegations: [
      {
        name: 'Microsoft.App.environments'
        properties: { serviceName: 'Microsoft.App/environments' }
      }
    ]
  }
}

output subnetId string = subnet.id
