# Conversion Report — `TAMS_SDE_ORA_CUSTATTRFact`

**Generated:** 2026-05-14 16:05 UTC by FabricShift Lite

## Parsed structure

| Element | Value |
|---|---|
| Mapping | `TAMS_SDE_ORA_CUSTATTRFact` |
| Description | Custom TCA Customer details. |
| Workflow | `TAMS_SDE_ORA_CUSTATTRFact` (folder `Custom_SDE_ORAR1211_TAMS`) |
| Session | `TAMS_SDE_ORA_CUSTATTRFact` |
| Source | `XXTAMS_OBIEE.TAMS_QV_CUST_INFO` (63 fields) |
| Target | `WC_CUSTATTR_FS` (68 fields) |
| Source connection | `PROJ4` |
| Target connection | `Datawarehouse` |
| Target load mode | `Normal` (truncate=True) |

## Schedule

**ONSERVERINIT** — every 0d 6h 0m (start: 11/16/2022 17:00). Generated as ADF tumbling-window trigger.

## Transformations

- **SQ_TAMS_QV_CUST_INFO** (`Source Qualifier`) — 63 ports, 0 derived
- **EXP_TAMS_QV_CUST_INFO** (`Expression`) — 70 ports, 7 derived
- **LKP_MTL_PARAMETERS** (`Lookup Procedure`) — 3 ports, 0 derived
- **EXP_IB_WAREHOUSE_ORG** (`Expression`) — 70 ports, 1 derived
- **LKP_XE_TERR_NAME** (`Lookup Procedure`) — 3 ports, 0 derived

## Mapping variables

- `$$DATASOURCE_NUM_ID` (small integer) → ADF pipeline parameter `DATASOURCE_NUM_ID`

## Engineer review — residual items

- Lookup `LKP_MTL_PARAMETERS`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_XE_TERR_NAME`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Mapping variable `$$DATASOURCE_NUM_ID` → confirm ADF pipeline parameter value at runtime.

## Emitted artifacts

- `TAMS_SDE_ORA_CUSTATTRFact.ipynb` — PySpark notebook
- `TAMS_SDE_ORA_CUSTATTRFact_pipeline.json` — ADF pipeline JSON
- `WC_CUSTATTR_FS.ddl.sql` — Fabric Warehouse target DDL
