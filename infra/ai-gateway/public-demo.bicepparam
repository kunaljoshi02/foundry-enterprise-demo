using 'gateway.bicep'

// Explicit user-authorized public ingress; existing Foundry stays private.
param publicNetworkAccess = 'Enabled'
param backendSubnetId = '/subscriptions/b55aa044-0dd2-46bf-9ef5-31d5c3dee20c/resourceGroups/rg-foundry-demo/providers/Microsoft.Network/virtualNetworks/vnet-foundry-demo/subnets/aigateway-backend-subnet'
param dailyBudgetUsd = 5
param tokensPerMinute = 20000
