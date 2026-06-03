// =============================================================================
// Canon Medical · Fabric POC — Dev Environment (IDMC queue-drain pipeline)
// =============================================================================
// Provisions the Azure side of the FabricShift Lite IDMC pipeline:
//   - Key Vault (RBAC mode) with all 6 secrets the Function App expects
//   - Storage account for the Function App
//   - App Service Plan (Linux, EP1) + Function App (Python 3.11)
//   - System-assigned MI on the Function App, granted "Key Vault Secrets User"
//   - Data Factory with system-assigned MI, granted KV Secrets User + Function Contributor
//
// NOT provisioned here (manual):
//   - Fabric workspace + Lakehouse + Warehouse (no first-party Bicep yet)
//   - ADF linked services (creates via ADF Studio after deployment — see DEV_SETUP.md §3.6)
//   - Oracle EBS service account (customer-side)
//
// Deploy:
//   az deployment group create -g rg-canon-fabric-poc-dev -f main.bicep \
//     --parameters env=dev sfdcInstanceUrl="..." oracleHost="..." ...
// =============================================================================

@description('Environment tag (dev | uat | prod)')
@allowed([ 'dev', 'uat', 'prod' ])
param env string = 'dev'

@description('Azure region. Must match Fabric capacity region.')
param location string = resourceGroup().location

@description('Suffix to disambiguate global resource names (3-6 lowercase chars)')
@minLength(3)
@maxLength(6)
param nameSuffix string = 'canon'

// -------------------- SFDC connection params ---------------------------------
@description('Salesforce instance URL (e.g., https://canon--sb.sandbox.my.salesforce.com)')
param sfdcInstanceUrl string

@description('Salesforce Connected App client ID')
@secure()
param sfdcClientId string

@description('Salesforce Connected App client secret')
@secure()
param sfdcClientSecret string

@description('Initial SFDC OAuth session token (Function will refresh)')
@secure()
param sfdcSessionToken string = 'initial-placeholder-token'

// -------------------- Oracle connection params -------------------------------
@description('Oracle EBS host')
param oracleHost string

@description('Oracle EBS port')
param oraclePort int = 1521

@description('Oracle service name')
param oracleService string

@description('Oracle read/delete service account username')
param oracleUsername string

@description('Oracle service account password')
@secure()
param oraclePassword string

// -------------------- Fabric ------------------------------------------------
@description('Fabric Warehouse ODBC connection string (filled in after Fabric workspace is created)')
@secure()
param fabricWarehouseConn string = 'PLACEHOLDER-fill-after-fabric-workspace-created'

// =============================================================================
// Variables
// =============================================================================
var rgUnique     = uniqueString(resourceGroup().id)
var kvName       = 'kv-${nameSuffix}-${env}-${substring(rgUnique, 0, 4)}'
var storageName  = toLower('st${nameSuffix}${env}${substring(rgUnique, 0, 6)}')
var planName     = 'asp-${nameSuffix}-${env}'
var funcAppName  = 'func-${nameSuffix}-sfdc-writer-${env}-${substring(rgUnique, 0, 4)}'
var adfName      = 'adf-${nameSuffix}-${env}-${substring(rgUnique, 0, 4)}'

var tags = {
  project: 'canon-fabric-poc'
  env: env
  ownedBy: 'sutherland-fabricshift'
  pattern: 'idmc-queue-drain'
}

// Built-in role IDs (don't change)
var roleIdKvSecretsUser     = '4633458b-17de-408a-b874-0445c86b69e6'
var roleIdContributor       = 'b24988ac-6180-42a0-ab88-20f7382dd24c'

// =============================================================================
// Key Vault (RBAC)
// =============================================================================
resource kv 'Microsoft.KeyVault/vaults@2023-07-01' = {
  name: kvName
  location: location
  tags: tags
  properties: {
    tenantId: tenant().tenantId
    sku: { family: 'A', name: 'standard' }
    enableRbacAuthorization: true
    enableSoftDelete: true
    softDeleteRetentionInDays: 7
    enablePurgeProtection: env == 'prod' ? true : null
    publicNetworkAccess: 'Enabled'  // dev only — lock down in prod via Private Endpoint
  }
}

// Secrets — names MUST match what function_app.py + DEV_SETUP.md reference.
var secretMap = {
  'sfdc-instance-url':     sfdcInstanceUrl
  'sfdc-client-id':        sfdcClientId
  'sfdc-client-secret':    sfdcClientSecret
  'sfdc-session-token':    sfdcSessionToken
  'fabric-warehouse-conn': fabricWarehouseConn
  'oracle-conn-string':    'Data Source=${oracleHost}:${oraclePort}/${oracleService};User Id=${oracleUsername};Password=${oraclePassword}'
}

resource secrets 'Microsoft.KeyVault/vaults/secrets@2023-07-01' = [for secretName in items(secretMap): {
  parent: kv
  name: secretName.key
  properties: {
    value: secretName.value
    contentType: 'text/plain'
  }
}]

// =============================================================================
// Storage (for Function App)
// =============================================================================
resource storage 'Microsoft.Storage/storageAccounts@2023-05-01' = {
  name: storageName
  location: location
  tags: tags
  sku: { name: 'Standard_LRS' }
  kind: 'StorageV2'
  properties: {
    minimumTlsVersion: 'TLS1_2'
    allowBlobPublicAccess: false
    supportsHttpsTrafficOnly: true
  }
}

// =============================================================================
// App Service Plan + Function App
// =============================================================================
resource plan 'Microsoft.Web/serverfarms@2023-12-01' = {
  name: planName
  location: location
  tags: tags
  sku: {
    name: env == 'prod' ? 'EP1' : 'Y1'  // Consumption for dev, Elastic Premium for prod
    tier: env == 'prod' ? 'ElasticPremium' : 'Dynamic'
  }
  kind: 'linux'
  properties: {
    reserved: true
  }
}

resource funcApp 'Microsoft.Web/sites@2023-12-01' = {
  name: funcAppName
  location: location
  tags: tags
  kind: 'functionapp,linux'
  identity: { type: 'SystemAssigned' }
  properties: {
    serverFarmId: plan.id
    httpsOnly: true
    siteConfig: {
      linuxFxVersion: 'Python|3.11'
      ftpsState: 'Disabled'
      minTlsVersion: '1.2'
      appSettings: [
        { name: 'AzureWebJobsStorage', value: 'DefaultEndpointsProtocol=https;AccountName=${storage.name};EndpointSuffix=${environment().suffixes.storage};AccountKey=${storage.listKeys().keys[0].value}' }
        { name: 'FUNCTIONS_EXTENSION_VERSION', value: '~4' }
        { name: 'FUNCTIONS_WORKER_RUNTIME', value: 'python' }
        { name: 'WEBSITE_RUN_FROM_PACKAGE', value: '1' }
        { name: 'KEY_VAULT_URI', value: kv.properties.vaultUri }
        // Secret-name app settings — function_app.py reads these to know which KV secrets to fetch
        { name: 'SFDC_INSTANCE_URL_SECRET', value: 'sfdc-instance-url' }
        { name: 'SFDC_CLIENT_ID_SECRET', value: 'sfdc-client-id' }
        { name: 'SFDC_CLIENT_SECRET_SECRET', value: 'sfdc-client-secret' }
        { name: 'SFDC_TOKEN_SECRET', value: 'sfdc-session-token' }
        { name: 'FABRIC_WAREHOUSE_CONN_SECRET', value: 'fabric-warehouse-conn' }
        { name: 'ORACLE_CONN_SECRET', value: 'oracle-conn-string' }
      ]
    }
  }
}

// =============================================================================
// Data Factory
// =============================================================================
resource adf 'Microsoft.DataFactory/factories@2018-06-01' = {
  name: adfName
  location: location
  tags: tags
  identity: { type: 'SystemAssigned' }
  properties: {}
}

// =============================================================================
// Role assignments
// =============================================================================
// Function App MI → KV Secrets User
resource raFuncKv 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(kv.id, funcApp.id, roleIdKvSecretsUser)
  scope: kv
  properties: {
    principalId: funcApp.identity.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleIdKvSecretsUser)
    principalType: 'ServicePrincipal'
  }
}

// ADF MI → KV Secrets User (so ADF can read Oracle conn string + function key from KV)
resource raAdfKv 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(kv.id, adf.id, roleIdKvSecretsUser)
  scope: kv
  properties: {
    principalId: adf.identity.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleIdKvSecretsUser)
    principalType: 'ServicePrincipal'
  }
}

// ADF MI → Contributor on Function App (so it can invoke as Azure Function Activity)
resource raAdfFunc 'Microsoft.Authorization/roleAssignments@2022-04-01' = {
  name: guid(funcApp.id, adf.id, roleIdContributor)
  scope: funcApp
  properties: {
    principalId: adf.identity.principalId
    roleDefinitionId: subscriptionResourceId('Microsoft.Authorization/roleDefinitions', roleIdContributor)
    principalType: 'ServicePrincipal'
  }
}

// =============================================================================
// Outputs
// =============================================================================
output keyVaultName     string = kv.name
output keyVaultUri      string = kv.properties.vaultUri
output storageAccount   string = storage.name
output functionAppName  string = funcApp.name
output functionAppUrl   string = 'https://${funcApp.properties.defaultHostName}'
output dataFactoryName  string = adf.name
output funcPrincipalId  string = funcApp.identity.principalId
output adfPrincipalId   string = adf.identity.principalId

output nextSteps string = '''
Next steps (see DEV_SETUP.md §3.6+):
  1. Create the Fabric workspace + Lakehouse + Warehouse in app.fabric.microsoft.com
  2. Update the fabric-warehouse-conn KV secret with the real ODBC string
  3. In ADF Studio (Manage → Linked services), create:
       - LS_AzureFunction_SfdcWriter (URL above, MI auth)
       - LS_Oracle_EBS                (conn string from KV)
       - LS_Fabric_Workspace          (workspace ID from step 1)
       - LS_KeyVault                  (URI above, MI auth)
  4. Deploy the FabricShift Lite bundle: func azure functionapp publish <functionAppName>
  5. Import the pipeline JSON and replace TODO placeholders
'''
