# Conversion Report — `Custom_Extract_XX_OIC_RVP_DB_QLIK_V`

**Generated:** 2026-05-14 16:05 UTC by FabricShift Lite

## Parsed structure

| Element | Value |
|---|---|
| Mapping | `Custom_Extract_XX_OIC_RVP_DB_QLIK_V` |
| Description | _(empty)_ |
| Workflow | `Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V` (folder `TAMS_Custom_Loads_old`) |
| Session | `Custom_Extract_XX_OIC_RVP_DB_QLIK_V` |
| Source | `XXTAMS_OBIEE.XX_OIC_RVP_DB_QLIK_V` (8 fields) |
| Target | `WC_XX_OIC_RVP_DB_QLIK_V` (8 fields) |
| Source connection | `HRQA` |
| Target connection | `Datawarehouse` |
| Target load mode | `Bulk` (truncate=True) |

## Schedule

**ONSERVERINIT** — every 1d 0h 0m (start: 4/25/2024 06:00). Generated as ADF tumbling-window trigger.

## Transformations

- **SQ_XX_OIC_RVP_DB_QLIK_V** (`Source Qualifier`) — 8 ports, 0 derived
- **EXPTRANS** (`Expression`) — 8 ports, 0 derived

## Mapping variables

_(none)_

## Engineer review — residual items

_None._ FabricShift Lite was able to auto-emit all transformations.

## Emitted artifacts

- `Custom_Extract_XX_OIC_RVP_DB_QLIK_V.ipynb` — PySpark notebook
- `Custom_Extract_XX_OIC_RVP_DB_QLIK_V_pipeline.json` — ADF pipeline JSON
- `WC_XX_OIC_RVP_DB_QLIK_V.ddl.sql` — Fabric Warehouse target DDL
