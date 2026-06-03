# `infra/` — Canon Fabric POC dev environment

| File | Purpose |
|---|---|
| [`DEV_SETUP.md`](./DEV_SETUP.md) | **Start here.** Full runbook for the Azure infra engineer — context, prerequisites, deployment, smoke test, tear-down. |
| [`main.bicep`](./main.bicep) | One-command IaC: Key Vault, Storage, Function App, Data Factory, MIs, role assignments. |
| [`main.bicepparam.example`](./main.bicepparam.example) | Template for parameter file. Copy → `main.bicepparam`, fill in, **do not commit**. |

## TL;DR

```bash
cp main.bicepparam.example main.bicepparam   # fill in real values
az group create -n rg-canon-fabric-poc-dev -l eastus2
az deployment group create -g rg-canon-fabric-poc-dev -f main.bicep -p main.bicepparam
```

Then follow [`DEV_SETUP.md`](./DEV_SETUP.md) §3.6 to create the ADF linked services and §3.7 for the Fabric workspace (both still manual — no first-party IaC yet).
