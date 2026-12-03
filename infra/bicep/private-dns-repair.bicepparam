using 'private-dns-repair.bicep'

// Discovered from the existing demo services' privateLinkResources.
// Review ownership and existing DNS-group contents before using in another environment.
param privateDnsZoneNames = [
  'privatelink.blob.core.windows.net'
  'privatelink.cognitiveservices.azure.com'
  'privatelink.documents.azure.com'
  'privatelink.openai.azure.com'
  'privatelink.search.windows.net'
  'privatelink.services.ai.azure.com'
]

param privateEndpointBindings = [
  {
    privateEndpointName: 'aifoundrydemo3zbz-private-endpoint'
    dnsZoneGroupName: 'aifoundrydemo3zbz-dns-group'
    zones: [
      'privatelink.cognitiveservices.azure.com'
      'privatelink.openai.azure.com'
      'privatelink.services.ai.azure.com'
    ]
  }
  {
    privateEndpointName: 'aifoundrydemo3zbzcosmosdb-private-endpoint'
    dnsZoneGroupName: 'aifoundrydemo3zbzcosmosdb-dns-group'
    zones: ['privatelink.documents.azure.com']
  }
  {
    privateEndpointName: 'aifoundrydemo3zbzsearch-private-endpoint'
    dnsZoneGroupName: 'aifoundrydemo3zbzsearch-dns-group'
    zones: ['privatelink.search.windows.net']
  }
  {
    privateEndpointName: 'aifoundrydemo3zbzstorage-private-endpoint'
    dnsZoneGroupName: 'aifoundrydemo3zbzstorage-dns-group'
    zones: ['privatelink.blob.core.windows.net']
  }
]
