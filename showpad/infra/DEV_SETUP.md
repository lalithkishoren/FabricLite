# Canon Medical · Fabric POC — Dev Environment Setup

**Audience:** Azure infrastructure engineer provisioning the dev environment for the FabricShift Lite IDMC queue-drain pipeline.

**Goal:** stand up everything the auto-generated artifacts need to run end-to-end:
- 1× Fabric workspace (notebook + Warehouse) — created in the Fabric portal
- 1× Azure Function App hosting `sfdc_writer` (this guide)
- 1× Azure Data Factory with linked services to Oracle EBS, Fabric, and the Function App
- 1× Key Vault holding SFDC + Oracle credentials
- IAM role assignments wiring it all together

**Two ways to do this:**
1. **Bicep (recommended)** — `az deployment group create` against [`main.bicep`](./main.bicep). One command, ~3 minutes. Resource names + secret names + role assignments are guaranteed to match what `_pipeline.json` and `function_app.py` reference.
2. **Manual** — follow the §3 step-by-step below in the Azure portal / CLI. Use this only if your subscription policy blocks `Microsoft.Resources/deployments` writes.

> ⚠️ **Resource names matter.** The generated ADF pipeline JSON references linked-service names *by string* (`LS_AzureFunction_SfdcWriter`, `LS_Oracle_EBS`). The Function App reads Key Vault secrets *by name* (`sfdc-instance-url`, `sfdc-session-token`, `fabric-warehouse-conn`). If you deviate, regenerate the artifacts or hand-edit the pipeline JSON.

---

## 1. Prerequisites

| Item | Value / link |
|---|---|
| Azure subscription | Canon Medical / Sutherland POC subscription |
| Region | `eastus2` (matches existing Fabric capacity) |
| Resource group | `rg-canon-fabric-poc-dev` |
| Azure CLI | `az --version` ≥ 2.55 |
| Bicep | `az bicep version` ≥ 0.24 (`az bicep install` if missing) |
| Permissions | `Contributor` on the subscription **+** `User Access Administrator` (for role assignments) |
| SFDC sandbox | Connected App configured for OAuth client-credentials flow |
| Oracle EBS | A read-only service account with `SELECT` on the source views **and** `DELETE` on `XX_TAMS_TERRITORY_UPDATES` (the queue table) |

---

## 2. Quick start — Bicep (one command)

```bash
# 1. Login + select subscription
az login
az account set --subscription "<canon-poc-subscription-id>"

# 2. Create the resource group
az group create \
  --name rg-canon-fabric-poc-dev \
  --location eastus2

# 3. Deploy
az deployment group create \
  --resource-group rg-canon-fabric-poc-dev \
  --template-file infra/main.bicep \
  --parameters \
      env=dev \
      sfdcInstanceUrl="https://canon--sb.sandbox.my.salesforce.com" \
      oracleHost="<ebs-host>" \
      oraclePort=1521 \
      oracleService="<ebs-service-name>" \
      oracleUsername="<service-account>"
```

The Bicep template will prompt for these as `securestring`:
- `sfdcClientId`
- `sfdcClientSecret`
- `oraclePassword`

After ~3 min you'll get outputs:
- `functionAppName` — paste into the ADF linked service config
- `keyVaultName` — verify secrets exist in the portal
- `dataFactoryName` — open in the ADF Studio to verify linked services

---

## 3. Manual setup (if Bicep is blocked)

### 3.1 Resource group + Key Vault

```bash
az group create -n rg-canon-fabric-poc-dev -l eastus2

az keyvault create \
  -n kv-canon-poc-dev \
  -g rg-canon-fabric-poc-dev \
  -l eastus2 \
  --enable-rbac-authorization true
```

### 3.2 Secrets (names MUST match — referenced by `function_app.py`)

```bash
az keyvault secret set --vault-name kv-canon-poc-dev --name sfdc-instance-url     --value "https://canon--sb.sandbox.my.salesforce.com"
az keyvault secret set --vault-name kv-canon-poc-dev --name sfdc-client-id        --value "<sfdc connected app client id>"
az keyvault secret set --vault-name kv-canon-poc-dev --name sfdc-client-secret    --value "<sfdc connected app client secret>"
az keyvault secret set --vault-name kv-canon-poc-dev --name sfdc-session-token    --value "<initial token — Function refreshes>"
az keyvault secret set --vault-name kv-canon-poc-dev --name fabric-warehouse-conn --value "Driver={ODBC Driver 18 for SQL Server};Server=...;Database=...;Authentication=ActiveDirectoryMsi"
az keyvault secret set --vault-name kv-canon-poc-dev --name oracle-conn-string    --value "Data Source=<host>:1521/<service>;User Id=<user>;Password=<pwd>"
```

### 3.3 Storage + Function App

```bash
az storage account create -n stcanonpocdev01 -g rg-canon-fabric-poc-dev -l eastus2 --sku Standard_LRS

az functionapp plan create \
  -n asp-canon-poc-dev \
  -g rg-canon-fabric-poc-dev \
  -l eastus2 \
  --sku EP1 \
  --is-linux

az functionapp create \
  -n func-canon-sfdc-writer-dev \
  -g rg-canon-fabric-poc-dev \
  --storage-account stcanonpocdev01 \
  --plan asp-canon-poc-dev \
  --runtime python \
  --runtime-version 3.11 \
  --functions-version 4 \
  --os-type Linux \
  --assign-identity '[system]'
```

### 3.4 App settings (Key Vault references)

```bash
KV_URI="https://kv-canon-poc-dev.vault.azure.net/"

az functionapp config appsettings set \
  -n func-canon-sfdc-writer-dev \
  -g rg-canon-fabric-poc-dev \
  --settings \
    "KEY_VAULT_URI=$KV_URI" \
    "SFDC_INSTANCE_URL_SECRET=sfdc-instance-url" \
    "SFDC_CLIENT_ID_SECRET=sfdc-client-id" \
    "SFDC_CLIENT_SECRET_SECRET=sfdc-client-secret" \
    "SFDC_TOKEN_SECRET=sfdc-session-token" \
    "FABRIC_WAREHOUSE_CONN_SECRET=fabric-warehouse-conn" \
    "FUNCTIONS_WORKER_RUNTIME=python"
```

### 3.5 Grant Function App's identity access to Key Vault

```bash
FUNC_PRINCIPAL=$(az functionapp identity show -n func-canon-sfdc-writer-dev -g rg-canon-fabric-poc-dev --query principalId -o tsv)
KV_ID=$(az keyvault show -n kv-canon-poc-dev --query id -o tsv)

az role assignment create \
  --assignee "$FUNC_PRINCIPAL" \
  --role "Key Vault Secrets User" \
  --scope "$KV_ID"
```

### 3.6 Data Factory + linked services

```bash
az datafactory create -n adf-canon-poc-dev -g rg-canon-fabric-poc-dev -l eastus2 --identity SystemAssigned
```

Then in **ADF Studio → Manage → Linked services**, create exactly these (names referenced by the pipeline JSON):

| Linked service name | Type | Notes |
|---|---|---|
| `LS_AzureFunction_SfdcWriter` | Azure Function | URL = `https://func-canon-sfdc-writer-dev.azurewebsites.net`. Auth = System-assigned MI. Function key from Key Vault. |
| `LS_Oracle_EBS` | Oracle | Connection string from Key Vault secret `oracle-conn-string`. |
| `LS_Fabric_Workspace` | Microsoft Fabric | Workspace ID from the Fabric portal. MI auth. |
| `LS_KeyVault` | Azure Key Vault | URL = `$KV_URI`. MI auth. |

Grant ADF's MI:
```bash
ADF_PRINCIPAL=$(az datafactory show -n adf-canon-poc-dev -g rg-canon-fabric-poc-dev --query identity.principalId -o tsv)

az role assignment create --assignee "$ADF_PRINCIPAL" --role "Key Vault Secrets User" --scope "$KV_ID"
az role assignment create --assignee "$ADF_PRINCIPAL" --role "Contributor" --scope $(az functionapp show -n func-canon-sfdc-writer-dev -g rg-canon-fabric-poc-dev --query id -o tsv)
```

### 3.7 Fabric workspace (manual — no IaC support yet)

In `app.fabric.microsoft.com`:
1. Create workspace `ws-canon-poc-dev` on the existing capacity.
2. Create Lakehouse `lh_canon_staging` (holds `staging.*_pending` tables).
3. Create Warehouse `wh_canon_gold` (holds `gold.*` target + recon tables).
4. Note the workspace GUID — paste into the ADF `LS_Fabric_Workspace` config.

---

## 4. Deploy the auto-generated artifacts

After infra is up, for each IDMC mapping:

```bash
# 1. Unzip the FabricShift Lite bundle
unzip M_CMSU_ACCOUNTS_ORACLE_TO_SFDC_fabricshift.zip -d ./bundle

# 2. Deploy the Function App
cd ./bundle/function_app
func azure functionapp publish func-canon-sfdc-writer-dev --python

# 3. Create the Warehouse target table
# Run in Fabric Warehouse SQL editor:
#   <bundle>/Account.ddl.sql
#   <bundle>/recon_results.ddl.sql

# 4. Upload notebooks to the Fabric workspace
#    - M_CMSU_ACCOUNTS_ORACLE_TO_SFDC.ipynb
#    - M_CMSU_ACCOUNTS_ORACLE_TO_SFDC_test_runner.ipynb
#    (note their notebook IDs — paste into the pipeline JSON TODOs)

# 5. Import the pipeline JSON to ADF
#    - Replace <TODO: notebook id> + <TODO: Fabric workspace id> placeholders
#    - Save and validate
```

---

## 5. Smoke test

1. ADF → trigger `PL_M_CMSU_ACCOUNTS_ORACLE_TO_SFDC` manually.
2. Watch all 4 stages go green:
   - Stage 1: notebook writes ~N rows to `lh_canon_staging.staging.m_cmsu_accounts_oracle_to_sfdc_pending`
   - Stage 2: Function returns `{ "successful_external_ids": [...] }`
   - Stage 3: Oracle DELETE shows `Rows affected = N` (matching success count)
   - Stage 4: Test runner writes a recon row to `wh_canon_gold.gold.recon_results`
3. Query `gold.recon_results` — verify the row.
4. Query `gold.sfdc_writer_audit_log` — verify per-row outcomes from the Function.

---

## 6. Tear-down

```bash
az group delete -n rg-canon-fabric-poc-dev --yes --no-wait
```
Fabric workspace must be deleted manually in `app.fabric.microsoft.com`.

---

## 7. What this does *not* cover

- **Production environment** — replicate with `env=prod` and a separate RG. Add Private Endpoints for Function ↔ KV ↔ Storage, switch SFDC to live org, harden the Oracle service account.
- **Streaming upgrade** (see `pattern_library_roadmap.md` D-07) — would add Event Hubs + GoldenGate + a different Function trigger.
- **Network isolation** — current setup uses public endpoints with MI auth. Customer security review may require VNet integration; add `--vnet` to the Function plan + Private Endpoints to KV and Storage.
- **Cost guardrails** — the EP1 plan runs ~$150/month. Switch to Consumption (`Y1`) for dev if cost-sensitive; EP1 is recommended for prod for warm starts.

---

## Resource naming summary (what the auto-generated artifacts expect)

| Code reference | Resource | Configurable? |
|---|---|---|
| `LS_AzureFunction_SfdcWriter` | ADF linked service name | hand-edit pipeline JSON if changed |
| `LS_Oracle_EBS` | ADF linked service name | hand-edit pipeline JSON if changed |
| `sfdc-instance-url` | KV secret name | hand-edit `function_app.py` or `local.settings.json` |
| `sfdc-session-token` | KV secret name | same |
| `fabric-warehouse-conn` | KV secret name | same |
| `KEY_VAULT_URI` | App setting | required, no default |
| `staging.<mapping>_pending` | Lakehouse table | name derived from mapping; cannot rename without regenerating |

Keep this contract intact and the bundle deploys cleanly.
