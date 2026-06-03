# Conversion Report — `Custom_SIL_F_SALES_BACKLOG_LINES`

**Generated:** 2026-05-14 16:07 UTC by FabricShift Lite

## Parsed structure

| Element | Value |
|---|---|
| Mapping | `Custom_SIL_F_SALES_BACKLOG_LINES` |
| Description | _(empty)_ |
| Workflow | `wf_Sales_Backlog_lines` (folder `TAMS_Custom_Loads`) |
| Session | `Custom_SIL_F_SALES_BACKLOG_LINES` |
| Source | `DW.WC_CONTG_HOLD` (5 fields) |
| Target | `F_SALES_BACKLOG_LINES` (127 fields) |
| Source connection | `$DBConnection_OLTP` |
| Target connection | `$DBConnection_OLAP` |
| Target load mode | `Bulk` (truncate=True) |

## Schedule

**ONDEMAND** — no schedule in source. Generated as ADF manual trigger.

## Transformations

- **SQ_FS_SALES_BACKLOG_LINES** (`Source Qualifier`) — 104 ports, 0 derived
- **EXPTRANS** (`Expression`) — 113 ports, 10 derived
- **EXPTRANS1** (`Expression`) — 130 ports, 15 derived
- **UPDTRANS** (`Update Strategy`) — 119 ports, 0 derived
- **LKP_ITEM_WID** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_IB_WID** (`Lookup Procedure`) — 3 ports, 0 derived
- **LKP_MODALITY_WID** (`Lookup Procedure`) — 3 ports, 0 derived
- **LKP_PRICE_LIST_WID** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_CUSTOMER** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_CUSTOMER_ACCT** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_PRODUCT_WID** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_COST_CENTER_WID** (`Lookup Procedure`) — 3 ports, 0 derived
- **LKP_ORDER_WID** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_SHIP_TO_CUSTOMER_ACCT** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_BILL_TO_CUSTOMER_ACCT** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_SHIP_TO_CUSTOMER** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_BILL_TO_CUSTOMER** (`Lookup Procedure`) — 4 ports, 0 derived
- **LKP_CURRENT_BOOK_AMT** (`Lookup Procedure`) — 3 ports, 0 derived

## Mapping variables

_(none)_

## Engineer review — residual items

- Lookup `LKP_ITEM_WID`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_IB_WID`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_MODALITY_WID`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_PRICE_LIST_WID`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_CUSTOMER`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_CUSTOMER_ACCT`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_PRODUCT_WID`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_COST_CENTER_WID`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_ORDER_WID`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_SHIP_TO_CUSTOMER_ACCT`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_BILL_TO_CUSTOMER_ACCT`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_SHIP_TO_CUSTOMER`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_BILL_TO_CUSTOMER`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.
- Lookup `LKP_CURRENT_BOOK_AMT`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.

## Emitted artifacts

- `Custom_SIL_F_SALES_BACKLOG_LINES.ipynb` — PySpark notebook
- `Custom_SIL_F_SALES_BACKLOG_LINES_pipeline.json` — ADF pipeline JSON
- `F_SALES_BACKLOG_LINES.ddl.sql` — Fabric Warehouse target DDL
