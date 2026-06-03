# Canon Medical — Fabric POC: Informatica Workload Findings

Living analysis of the 6 sample Informatica jobs (4 PowerCenter + 2 IDMC) that represent Canon's 600+-job migration estate. Each section captures source-of-truth observations from the XML/IICS exports plus the recommended Fabric target design and open questions for Canon.

**References:**
- SOW v2.1 — [Canon_Medical_FabricPOC_SOW_v2_1.md](Canon_Medical_FabricPOC_SOW_v2_1.md)
- Inventory — [Informatica Identified Workflow.xlsx](Informatica%20Identified%20Workflow.xlsx)
- PowerCenter XMLs — [Informatica Wf XML/](Informatica%20Wf%20XML/Informatica%20Wf%20XML/)
- IDMC packages — [M_CMSU_ACCOUNTS_ORACLE_TO_SFDC/](M_CMSU_ACCOUNTS_ORACLE_TO_SFDC/), [M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC/](M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC/)

---

## Global design decisions (locked with Lalith)

| # | Decision | Notes |
|---|---|---|
| G-01 | Scope = 6 sample jobs from a 600+-job estate | Pattern set here drives FabricShift automation for the rest |
| G-02 | Source and target **schemas preserved** | Oracle DDL → T-SQL types 1:1: `NUMBER(p,s)`→`DECIMAL(p,s)`, `VARCHAR2`→`VARCHAR`, `NVARCHAR2`→`VARCHAR` UTF-8, `CLOB`→`VARCHAR(MAX)`, `DATE`→`DATETIME2` |
| G-03 | Gold layer = **Fabric Warehouse (Synapse-style T-SQL tables)** | Bronze layer (Lakehouse vs Warehouse landing) deferred to dev time |
| G-04 | BI scope removed from POC | Pipelines deliver to the warehouse table; downstream BI deferred |
| G-05 | PowerCenter (4 jobs) → batch redesign in Fabric Data Factory / pipelines + T-SQL Warehouse procs | ADF as orchestrator |
| G-06 | IDMC (2 jobs) = **real-time OCI ↔ SFDC** integration | Event-driven path (Fabric Eventstream / Azure Functions / SFDC CDC + Platform Events), ADF for orchestration & exception replay |
| G-07 | Fabric Warehouse has no enforced PK/FK/UNIQUE | Enforce uniqueness in ELT via `MERGE` keyed on natural key |
| G-08 | Surrogate-key continuity vs existing Oracle DW sequences | **Open risk** — Canon dev team to confirm whether existing sequence values must be preserved, or whether `IDENTITY` is acceptable. Raise per SIL job |

---

## Carry-forward open questions (project-wide)

- Is `FS_SALES_BACKLOG_LINES2` a real second staging table or a typo in the Excel inventory? (Pending XML #4 verification)
- Is the `Test_` prefix on workflow #3 a production artifact or a dev test? (See XML #1 finding Q-1.1)
- What does "OCI" mean in the IDMC context — Oracle EBS hosted on Oracle Cloud Infrastructure, or a separate OCI-resident system?
- Sequence-based surrogate-key continuity strategy with Canon dev team (per G-08)

---

## XML #1 — `Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V.XML`

**File:** `docs/Informatica Wf XML/Informatica Wf XML/Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V.XML`
**Inventory row:** Folder `TAMS_Custom_Loads` · Workflow `Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V` · Mapping `Custom_Extract_XX_OIC_RVP_DB_QLIK_V` · SRC `XX_OIC_RVP_DB_QLIK_V` · TGT `WC_XX_OIC_RVP_DB_QLIK_V`
**Pattern:** Single-hop SDE pass-through — Oracle view → Oracle warehouse table, full refresh
**FabricShift classification:** **Simple**

### What it does

Daily full-refresh extract of one Oracle view into one Oracle warehouse table with **no transformation logic**. Source → Source Qualifier (no SQL override / filter / join) → Expression (every port literally `EMPLOYEE_NUMBER`, `SALESREP`, ... — pure passthrough) → Target.

### Anatomy

| Element | Value |
|---|---|
| Folder | `TAMS_Custom_Loads_old`  ⚠️ inventory says `TAMS_Custom_Loads` |
| Workflow | `Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V` (⚠️ `Test_` prefix) |
| Session | `Custom_Extract_XX_OIC_RVP_DB_QLIK_V` |
| Mapping | `Custom_Extract_XX_OIC_RVP_DB_QLIK_V` |
| Source DB | Oracle, conn `HRQA` (session) / `PROJ4` (overridden at workflow task) — owner `XXTAMS_OBIEE`, DB `HR_QA` |
| Source object | View `XX_OIC_RVP_DB_QLIK_V` (8 columns) |
| Target DB | Oracle, connection `Datawarehouse` |
| Target table | `WC_XX_OIC_RVP_DB_QLIK_V` (same 8 columns) |
| Schedule | Daily, recurring forever, server-init 06:00 |
| Load mode | `Truncate target=YES`, `Treat rows as=Insert`, `Bulk` load, commit 10 000 |
| SQ overrides | None |

### Column mapping (1:1)

| # | Column | Source type | Fabric Warehouse type |
|---|---|---|---|
| 1 | `EMPLOYEE_NUMBER` | `VARCHAR2(30)` | `VARCHAR(30)` |
| 2 | `SALESREP` | `VARCHAR2(360)` | `VARCHAR(360)` |
| 3 | `PERIOD_NAME` | `VARCHAR2(30)` | `VARCHAR(30)` |
| 4 | `PERIOD_ID` | `NUMBER(15,0)` NOT NULL | `DECIMAL(15,0)` |
| 5 | `YEAR` | `NUMBER(15,0)` | `DECIMAL(15,0)` |
| 6 | `QUOTA` | `NUMBER(15,0)` NOT NULL | `DECIMAL(15,0)` |
| 7 | `VOLUME_ATTAINED` | `NUMBER(15,0)` | `DECIMAL(15,0)` |
| 8 | `KAM_SAM_OVERLAY_VOLUME_ATTAINED` | `NUMBER(15,0)` | `DECIMAL(15,0)` |

### Recommended Fabric design

- **Pipeline:** Single Fabric Data Factory **Copy activity**
- **Source linked service:** Oracle (`PROJ4` / `HRQA` — TBC)
- **Sink:** Fabric Warehouse table `WC_XX_OIC_RVP_DB_QLIK_V`
- **Pre-copy script on sink:** `TRUNCATE TABLE WC_XX_OIC_RVP_DB_QLIK_V;`
- **Trigger:** Tumbling-window daily at 06:00
- **Manual residual:** None — FabricShift can auto-generate end-to-end

### Open questions

| Ref | Question | For |
|---|---|---|
| Q-1.1 | Folder is `TAMS_Custom_Loads_old` and workflow is `Test_*` — is this the production artifact or a deprecated copy? Need current `TAMS_Custom_Loads` folder XML if different. | Canon Dev / Integration Lead |
| Q-1.2 | Production source connection: `HRQA` (session) or `PROJ4` (workflow override)? Workflow override wins at runtime. | Canon DBA / Integration Lead |
| Q-1.3 | Source `XX_OIC_RVP_DB_QLIK_V` is an Oracle view owned by `XXTAMS_OBIEE`. The real logic lives in the view's SQL — invisible to PowerCenter and FabricShift. Need view DDL. Recommend keeping the view on Oracle source unchanged for the POC. | Canon DBA |
| Q-1.4 | Current row count + run duration of this extract? Drives full-refresh vs incremental decision. | Canon Integration Lead |
| Q-1.5 | Confirm `QUOTA` is never fractional (declared `NUMBER(15,0)`). | Canon Finance SME |
| Q-1.6 | Migrate workflow name as-is (preserving `Test_` prefix) or rename to production convention? | Canon Dev / Architect |

---

## XML #2 — `Custom_SDE_ECBillingDimension.XML`

**File:** `docs/Informatica Wf XML/Informatica Wf XML/Custom_SDE_ECBillingDimension.XML`
**Inventory rows:** Folder `Custom` · Workflow `Custom_SDE_ECBillingDimension` (2 dependent sessions)
- Seq 1: Session `Custom_SDE_ECBillingDimension` / Mapping `Custom_SDE_ECBillingDimension` · SRC `OS_OE_ORDER_HEADERS_ALL` · TGT `WC_ECBILLING_DS`
- Seq 2: Session `Custom_SIL_ECBillingDimension` / Mapping `Custom_SIL_ECBillingCamera` · SRC `WC_ECBILLING_DS` · TGT `WC_ECBILLING_D`

**Pattern:** Two-stage SDE → SIL with a heavy SQL Override and an OBIA-warehouse Lookup
**FabricShift classification:** **Medium–Complex** (Complex-leaning due to SQL override + cross-schema joins + OBIA-dim lookup)

### What it actually does

The `OS_OE_ORDER_HEADERS_ALL` source registered in PowerCenter is a **structural placeholder** — the field-to-port connectors are nonsensical (`EXPIRATION_DATE`→`POSTED_DATE`, `CREDIT_CARD_HOLDER_NAME`→`SHIP_TO_CUSTOMER_ACCT_ID`, etc.). The real data is pulled by the **SQ SQL Override** which is a 3-branch `UNION ALL` query joining **9 EBS objects across 4 schemas**, with hardcoded business filters. The downstream Lookup enriches each row with a customer name from the **OBIA conformed warehouse** (`W_CUSTOMER_ACCOUNT_D` — not EBS), and a single Expression strips an `'ACCT:'` prefix from that name. Then the SIL session copy-and-prunes 3 columns from staging to a conformed table.

### SDE side — `Custom_SDE_ECBillingDimension` (mapping internally named `Custom_SDE_ECBillingCamera`)

#### Sources joined by the SQL Override

| Schema | Table | Role |
|---|---|---|
| `AR` | `RA_CUST_TRX_LINE_GL_DIST_ALL` (GLD) | Receivables GL distribution lines |
| `AR` | `RA_CUSTOMER_TRX_LINES_ALL` (TRXA / TRX_LINE) | Invoice line items |
| `AR` | `RA_CUSTOMER_TRX_ALL` (TRX) | Invoice headers |
| `AR` | `RA_CUST_TRX_TYPES_ALL` (INVTYPE) | Invoice types |
| `AR` | `HZ_CUST_ACCOUNTS` (SHIP_TO) | Correlated subquery — ship-to account id |
| `GL` | `GL_CODE_COMBINATIONS` (ACC) | Chart-of-accounts filter (`SEGMENT5=40101110`, `SEGMENT6='3100'`) |
| `ONT` | `OE_ORDER_HEADERS_ALL` (ORD) | Order header — attribute flexfields used heavily |
| `ONT` | `OE_TRANSACTION_TYPES_TL` (TTYPE) | Order type names |
| `INV` | `MTL_SYSTEM_ITEMS_B` (I) | Correlated subquery — CAMERA_NAME from `SEGMENT1`, `ORGANIZATION_ID=83` |
| `ONT` | `OE_ORDER_LINES_ALL` (L) — branch 3 only | Reference-header lookup for return credits |

#### SQL Override logic (3 UNION ALL branches)

| Branch | Population | Distinguishing filter |
|---|---|---|
| 1 | EC modality, Accessory / Rebill / Swap / Conversion / Correction orders | `ORD.ATTRIBUTE9='EC'` AND `TTYPE.NAME IN ('TAMS Systems Accessory Order','...Rebill','...Swap Order','...Conversion Order','...Correction')` |
| 2 | Standard TAMS Systems Order | `TTYPE.NAME IN ('TAMS Systems Order')` |
| 3 | TAMS Systems Return Credit (with parent-line link) | `TTYPE.NAME='TAMS Systems Return Credit'`, uses `INTERFACE_LINE_ATTRIBUTE6` to find parent line |

**Global filters across all branches:** `ACC.SEGMENT5=40101110 AND ACC.SEGMENT6='3100' AND GLD.ACCOUNT_CLASS='REV' AND GLD.AMOUNT<>0`
**Outer filter (after UNION):** `CAMERA_NAME IN ('CR-2PLUSAF/US.004','CR-2-PR-SEL-OC','CR-2PLUSAF/US','CR-2AF/US','CR2-PLUS-AF-OC','CX-1/US','CX1-PLATFORM-PR','RK-F2/US','TX-20/US.004','TX-20/US')` — **10 hardcoded product codes**.

#### EBS attribute-flex usage (semantic dependencies, not schema-visible)

| Column | EBS field | Meaning |
|---|---|---|
| `SID` | `ORD.ATTRIBUTE3` | Sales/Order SID identifier |
| `MODALITY` | `ORD.ATTRIBUTE9` | Modality marker (filtered to `'EC'` in branch 1) |
| `BOOKED_DATE` | `TRUNC(TO_DATE(ORD.ATTRIBUTE14,'YYYY/MM/DD HH24:MI:SS'))` | Booked date (stored as string in attribute14) |

#### Lookup — `LKPTRANS`

| Property | Value |
|---|---|
| Lookup table | `W_CUSTOMER_ACCOUNT_D` (OBIA conformed dim — **not EBS**) |
| Connection | `$Target` = `Datawarehouse` |
| Cache | Enabled, static, non-persistent |
| Join | `SHIP_TO_CUST_ID (=INTEGRATION_ID) = IN_CUST_ACCT_ID` |
| Multi-match policy | `Use Any Value` ⚠️ nondeterministic |
| Returns | `SHIP_TO_CUSTOMER` (NAME column) |

#### Expression — `EXPTRANS`

Single derivation:
```
o_SHIP_TO_CUSTOMER = IIF( substr(SHIP_TO_CUSTOMER,1,5) = 'ACCT:',
                          substr(SHIP_TO_CUSTOMER,6),
                          SHIP_TO_CUSTOMER )
```
Default value on error: `ERROR('transformation error')` — fails the row.

#### SDE target — `WC_ECBILLING_DS` (16 cols)

Truncate + bulk insert. Reader connection at session level: `PROJ4`. Writer + Lookup connection: `Datawarehouse`.

### SIL side — `Custom_SIL_ECBillingDimension` (mapping internally `Custom_SIL_ECBillingCamera`)

- Reads `WC_ECBILLING_DS` (aliased `WC_ECBILLING_DS1`) via SQ — no SQL override, no filter, no transformation
- Writes `WC_ECBILLING_D` — **drops 3 columns**: `MODALITY`, `UNIT_SELLING_PRICE`, `REVENUE_AMOUNT`
- Load mode: truncate + bulk insert
- Both reader and writer use `Datawarehouse` connection (intra-DW copy)

### Workflow

- `Start → Custom_SDE_ECBillingDimension → [PrevTaskStatus=SUCCEEDED] → Custom_SIL_ECBillingDimension`
- `FAIL_PARENT_IF_INSTANCE_FAILS=YES` on both — strict chain
- `SCHEDULETYPE=ONSERVERINIT`, recurring daily (1 day, 0 hours, 0 min)
- SDE session marked `REUSABLE=YES` — invoked from other workflows in the estate; in Fabric this becomes a reusable pipeline/template

### Column flow (16 → 13)

| WC_ECBILLING_DS (staging) | Source | Kept in WC_ECBILLING_D? |
|---|---|---|
| POSTED_DATE | `GLD.GL_DATE` | ✅ |
| ORDER_NUMBER | `ORD.ORDER_NUMBER` | ✅ |
| BOOKED_DATE | `TRUNC(TO_DATE(ORD.ATTRIBUTE14,...))` | ✅ |
| ORDERED_DATE | `TRUNC(ORD.ORDERED_DATE)` | ✅ |
| INVOICE_NUMBER | `TRX.TRX_NUMBER` | ✅ |
| INV_DATE | `TRX.TRX_DATE` | ✅ |
| MODALITY | `ORD.ATTRIBUTE9` | ❌ dropped |
| SID | `ORD.ATTRIBUTE3` | ✅ |
| POSTED_AMOUNT | `GLD.AMOUNT` | ✅ |
| ORDER_TYPE | `TTYPE.NAME` | ✅ |
| QUANTITY_ORDERED | `TRXA.QUANTITY_ORDERED` | ✅ |
| UNIT_SELLING_PRICE | `TRXA.UNIT_SELLING_PRICE` | ❌ dropped |
| REVENUE_AMOUNT | `TRXA.REVENUE_AMOUNT` | ❌ dropped |
| DESCRIPTION | `TRXA.DESCRIPTION` | ✅ |
| CAMERA_NAME | `MTL_SYSTEM_ITEMS_B.SEGMENT1` (corr subq) | ✅ |
| SHIP_TO_CUSTOMER | OBIA lookup → ACCT-strip | ✅ |

### Recommended Fabric design

**Two pipelines orchestrated by ADF (SDE → SIL with success-only dependency), preserving the schema and load semantics.**

**Stage 1 — SDE → `WC_ECBILLING_DS`**
- **Pattern:** Fabric Data Factory Copy activity with **source = Oracle, query = the SQL Override verbatim** (port the SQL with minor Oracle→Oracle adjustments only — same source DB)
- **Lookup substitution:** The OBIA-warehouse customer lookup against `W_CUSTOMER_ACCOUNT_D` is a **major dependency**. Three options to discuss with Canon:
  - (A) **Inline the lookup into the SQL Override** — replace with a direct join to `AR.HZ_CUST_ACCOUNTS` + `HZ_PARTIES` for `NAME`, removing the OBIA dependency entirely. Risk: name normalisation may differ from current OBIA dim values.
  - (B) **Mirror `W_CUSTOMER_ACCOUNT_D` into Fabric Warehouse first** (one-time + incremental) and re-implement the lookup as a T-SQL left join. Preserves current behaviour exactly but creates a migration ordering constraint.
  - (C) **Read `W_CUSTOMER_ACCOUNT_D` directly from Oracle DW** at run-time via a second Oracle linked service. Simplest for POC; doesn't move toward decommissioning the OBIA warehouse.
- **`ACCT:`-prefix strip** moves into the Copy activity's mapping expression (`CASE WHEN LEFT(...)='ACCT:' THEN SUBSTRING(...,6,...) ELSE ... END`) or a `CTAS` step from a Lakehouse landing.
- **Sink:** Fabric Warehouse table `WC_ECBILLING_DS`. Pre-copy script: `TRUNCATE TABLE WC_ECBILLING_DS;`

**Stage 2 — SIL → `WC_ECBILLING_D`**
- T-SQL stored proc: `TRUNCATE TABLE WC_ECBILLING_D; INSERT INTO WC_ECBILLING_D (...13 cols...) SELECT (...13 cols...) FROM WC_ECBILLING_DS;`
- Or: a one-step Data Factory pipeline activity (Script activity).

**Schedule:** ADF tumbling-window daily trigger; downstream activity only runs on upstream success.

### DDL preview (target, Fabric Warehouse)

```sql
-- Staging
CREATE TABLE WC_ECBILLING_DS (
  POSTED_DATE         DATETIME2,
  ORDER_NUMBER        DECIMAL(38,0),
  BOOKED_DATE         DATETIME2,
  ORDERED_DATE        DATETIME2,
  INVOICE_NUMBER      DECIMAL(38,0),
  INV_DATE            DATETIME2,
  MODALITY            VARCHAR(26),
  SID                 DECIMAL(38,0),
  POSTED_AMOUNT       DECIMAL(38,0),
  ORDER_TYPE          VARCHAR(128),
  QUANTITY_ORDERED    DECIMAL(38,0),
  UNIT_SELLING_PRICE  DECIMAL(38,0),
  REVENUE_AMOUNT      DECIMAL(38,0),
  DESCRIPTION         VARCHAR(250),
  CAMERA_NAME         VARCHAR(26),
  SHIP_TO_CUSTOMER    VARCHAR(360)
);

-- Conformed
CREATE TABLE WC_ECBILLING_D (
  POSTED_DATE         DATETIME2,
  ORDER_NUMBER        DECIMAL(38,0),
  BOOKED_DATE         DATETIME2,
  ORDERED_DATE        DATETIME2,
  INVOICE_NUMBER      DECIMAL(38,0),
  INV_DATE            DATETIME2,
  SID                 DECIMAL(38,0),
  POSTED_AMOUNT       DECIMAL(38,0),
  ORDER_TYPE          VARCHAR(128),
  QUANTITY_ORDERED    DECIMAL(38,0),
  DESCRIPTION         VARCHAR(250),
  CAMERA_NAME         VARCHAR(26),
  SHIP_TO_CUSTOMER    VARCHAR(360)
);
```

⚠️ `SID` is `DECIMAL(38,0)` per target DDL but comes from `ORD.ATTRIBUTE3` which is a VARCHAR2 column in EBS. PowerCenter is implicitly casting at write time. Worth verifying values are always numeric — otherwise the Fabric load will error.

### Open questions / risks

| Ref | Question / Risk | For |
|---|---|---|
| Q-2.1 | Folder is `Custom_TEST` in the XML but inventory says `Custom` — confirm which is production. | Canon Dev |
| Q-2.2 | Mapping is internally named `Custom_SDE_ECBillingCamera` (SDE) and `Custom_SIL_ECBillingCamera` (SIL), but workflow + sessions use `*ECBillingDimension`. Naming intent? Two different naming layers (Camera = product, Dimension = generic) suggest the workflow was renamed but the mapping objects weren't. | Canon Dev |
| Q-2.3 | **Critical — OBIA-dim dependency.** The SDE lookup hits `W_CUSTOMER_ACCOUNT_D`, an OBIA conformed dimension populated by other ETL jobs in the 600+-estate. Which migration strategy (A/B/C above) does Canon prefer for the POC? | Canon Architect + Dev |
| Q-2.4 | The hardcoded `CAMERA_NAME IN (10 codes)` list and the `ACC.SEGMENT5=40101110`, `SEGMENT6='3100'`, `I.ORGANIZATION_ID=83` filters — are these expected to be **parameterised** in the Fabric redesign, or kept hardcoded? Hardcoded means future product/account additions require code change. | Canon Finance / Architect |
| Q-2.5 | `Use Any Value` on multi-match in the lookup is **nondeterministic** — same ship-to-customer-id could produce different names across runs if `W_CUSTOMER_ACCOUNT_D` has duplicates. Confirm acceptable or change to `Use First Value` / deduplicate at source. | Canon Dev |
| Q-2.6 | Branch 1 has subtle differences from Branches 2/3 (e.g., `ORD.ATTRIBUTE9='EC'` filter only in Branch 1; different SHIP_TO logic). Confirm intent is intact in the migration. Worth a side-by-side validation suite. | Canon Dev |
| Q-2.7 | `SID = TO_NUMBER(ORD.ATTRIBUTE3)` — confirm `ATTRIBUTE3` is always numeric. If any rows have non-numeric SIDs, current load may silently reject; Fabric load will fail. | Canon Dev / Finance |
| Q-2.8 | SDE session is `REUSABLE=YES` — invoked from other workflows? Need full caller list to size the impact of migrating this template. | Canon Dev |
| Q-2.9 | Source reader connection at session = `PROJ4`. Same as XML #1 — confirm `PROJ4` is the production EBS read connection. | Canon DBA |
| Q-2.10 | SIL drops `MODALITY`, `UNIT_SELLING_PRICE`, `REVENUE_AMOUNT` from staging to conformed-dim. Intentional (treating only "header attributes" as dim) or accidental data loss? | Canon Dev / Finance |

---

## XML #3 — `TAMS_SDE_ORA_CUSTATTRFact.XML`

**File:** `docs/Informatica Wf XML/Informatica Wf XML/TAMS_SDE_ORA_CUSTATTRFact.XML`
**Inventory row:** Folder `Custom_SDE_ORAR1211_TAMS` · Workflow / Session / Mapping all named `TAMS_SDE_ORA_CUSTATTRFact` · SRC `TAMS_QV_CUST_INFO` · TGT `WC_CUSTATTR_FS`
**Mapping description (from XML):** "Custom TCA Customer details."
**Pattern:** Standard OBIA-style SDE — Oracle view → enrichment via 2 EBS lookups + OBIA-key derivation → fact-staging table
**FabricShift classification:** **Medium** (no SQL override; well-formed OBIA pattern with multiple lookups)

### What it actually does

A **6-hourly refresh** of a customer-attribute fact-staging table. Pulls a wide custom Oracle view (`TAMS_QV_CUST_INFO`, 78 fields), passes it through two Expressions and two Lookups against EBS reference tables, and writes to `WC_CUSTATTR_FS` (68 columns) with truncate+insert.

### Mapping pipeline

```
TAMS_QV_CUST_INFO (Oracle view)
  ↓ SQ_TAMS_QV_CUST_INFO         (no SQL override, no filter)
  ↓ EXP_TAMS_QV_CUST_INFO        (derive OBIA keys + parse IB_WAREHOUSE_ORG)
  ↓ LKP_MTL_PARAMETERS           (EBS lookup: ORGANIZATION_ID → ORGANIZATION_CODE)
  ↓ EXP_IB_WAREHOUSE_ORG         (reconstruct IB_WAREHOUSE_ORG with code prefix)
  ↓ LKP_XE_TERR_NAME             (EBS lookup: CUST_ACCT_SITE_ID → ATTRIBUTE13 = territory)
  ↓ WC_CUSTATTR_FS (target, TRUNCATE + INSERT, Normal load)
```

### Source

| Item | Value |
|---|---|
| DB | Oracle `PROD` (EBS), connection `PROJ4` (session-level Reader override) |
| Owner / object | `XXTAMS_OBIEE.TAMS_QV_CUST_INFO` (custom view — real logic inside view DDL) |
| Columns | 78 (REGISTRY_ID, PARTY_*, ACCOUNT_*, addresses, hospital classifiers, BPCS credit fields, IB_WAREHOUSE_ORG, etc.) |
| SQ override | **None** (logic stays inside the view + EXP/LKP) |

### Target — `WC_CUSTATTR_FS` (68 columns)

| Property | Value |
|---|---|
| Connection | `Datawarehouse` (Oracle DW) |
| Load mode | Truncate + Insert, Normal load, commit-interval 10 000 |
| Post-SQL | `ANALYZE TABLE WC_CUSTATTR_FS COMPUTE STATISTICS FOR TABLE;` |
| **Primary key (declared in DTD, not enforced)** | `(INTEGRATION_ID, DATASOURCE_NUM_ID)` — OBIA-standard composite |
| Audit cols | `W_INSERT_DT`, `W_UPDATE_DT` |
| Derived cols | `INTEGRATION_ID`, `DATASOURCE_NUM_ID`, `IB_WAREHOUSE_ORG`, `XE_TERR_NAME` |

### Logic captured in the two Expressions + two Lookups

#### `EXP_TAMS_QV_CUST_INFO` (post-SQ) — adds the OBIA scaffolding

| Output | Expression | Purpose |
|---|---|---|
| `W_INSERT_DT` | `SESSSTARTTIME` | Load timestamp |
| `W_UPDATE_DT` | `SESSSTARTTIME` | Same — full-refresh pattern (no SCD) |
| `INTEGRATION_ID` | `TO_CHAR(CUSTOMER_ACCT_SITE_ID) \|\| '~' \|\| TO_CHAR(ACCOUNT_NUMBER)` | OBIA composite source-system natural key (`SITE_ID~ACCOUNT_NUMBER`) |
| `DATASOURCE_NUM_ID` | `$$DATASOURCE_NUM_ID` | Mapping variable — source-system identifier, passed in at runtime |
| `ORGANIZATION_ID` (local) | `TO_DECIMAL(SUBSTR(IB_WAREHOUSE_ORG,0,3))` | Parse the **first 3 chars** of `IB_WAREHOUSE_ORG` as numeric org-id (feeds LKP_MTL_PARAMETERS) |
| `IB_WAREHOUSE_ORG_OUT` (local) | `SUBSTR(IB_WAREHOUSE_ORG,4)` | The rest of the string after pos 3 |

Default value on derived-output errors: `ERROR('transformation error')` — rejects the row.

#### `LKP_MTL_PARAMETERS` — EBS inventory-org lookup

| Property | Value |
|---|---|
| Target table | `MTL_PARAMETERS` (EBS Inventory module — Inventory Organization parameters) |
| Connection | `$Source` → overridden to `PROJ4` at session level |
| Join | `ORGANIZATION_ID = INP_ORGANIZATION_ID` |
| Returns | `ORGANIZATION_CODE` (3-char code, e.g. `'TAM'`) |
| Multi-match | `Use Any Value` — safe (org-id is unique) |

#### `EXP_IB_WAREHOUSE_ORG` (post-LKP1) — rewrites the warehouse-org string

| Output | Expression |
|---|---|
| `IB_WAREHOUSE_ORG` (final) | `ORGANIZATION_CODE \|\| IB_WAREHOUSE_ORG_OUT` |

Net effect: source string `'083IBC'` (org-id 83 + suffix `'IBC'`) is rewritten as `'TAMIBC'` (org-code `'TAM'` + suffix `'IBC'`). Inventory-org *numeric* surrogate replaced by *human-readable code*.

#### `LKP_XE_TERR_NAME` — EBS territory lookup (with SQL override)

| Property | Value |
|---|---|
| Lookup SQL override | `SELECT CUST_ACCT_SITE_ID, ATTRIBUTE13 AS XE_TERR_NAME FROM AR.hz_cust_acct_sites_all WHERE ATTRIBUTE13 IS NOT NULL` |
| Connection | `$Target` in transform, **overridden to `PROJ4` (EBS)** at session level ⚠️ |
| Join | `CUST_ACCT_SITE_ID = IN_CUST_ACCT_SITE_ID` |
| Returns | `XE_TERR_NAME` from EBS attribute flexfield `ATTRIBUTE13` |
| Multi-match | `Use Any Value` — should be safe (CUST_ACCT_SITE_ID is PK) |

### Workflow

- `Start → TAMS_SDE_ORA_CUSTATTRFact` (single session)
- **Schedule:** ONSERVERINIT, recurring every **6 hours** (4 times/day) — start `11/16/2022 17:00`, run forever
- `FAIL_PARENT_IF_INSTANCE_FAILS=YES`
- Session `REUSABLE=NO`
- Mapping variable `$$DATASOURCE_NUM_ID` (smallint) — declared on mapping

### Recommended Fabric design

**Single ADF / Fabric Data Factory pipeline with 4 activities:**

1. **Land Bronze copies** of the three Oracle sources used (Copy activity per source, or a parallel ForEach):
   - `TAMS_QV_CUST_INFO` → Lakehouse `bronze.tams_qv_cust_info`
   - `MTL_PARAMETERS` (only `ORGANIZATION_ID`, `ORGANIZATION_CODE`) → `bronze.mtl_parameters`
   - `AR.hz_cust_acct_sites_all` (only `CUST_ACCT_SITE_ID`, `ATTRIBUTE13` WHERE NOT NULL) → `bronze.xe_terr_lookup`
2. **Truncate target** — Script activity on Warehouse: `TRUNCATE TABLE WC_CUSTATTR_FS;`
3. **Insert via stored procedure / Script activity** — single T-SQL `INSERT INTO ... SELECT ... FROM bronze.tams_qv_cust_info src LEFT JOIN bronze.mtl_parameters mtl ON mtl.ORGANIZATION_ID = TRY_CAST(LEFT(src.IB_WAREHOUSE_ORG,3) AS DECIMAL(15,0)) LEFT JOIN bronze.xe_terr_lookup xt ON xt.CUST_ACCT_SITE_ID = src.CUSTOMER_ACCT_SITE_ID;` with all derivations inline:
   - `INTEGRATION_ID = CAST(src.CUSTOMER_ACCT_SITE_ID AS VARCHAR(80)) + '~' + CAST(src.ACCOUNT_NUMBER AS VARCHAR(80))`
   - `DATASOURCE_NUM_ID = @pipeline_parameter_datasource_num_id`
   - `W_INSERT_DT, W_UPDATE_DT = @pipeline_run_start_time`
   - `IB_WAREHOUSE_ORG = mtl.ORGANIZATION_CODE + SUBSTRING(src.IB_WAREHOUSE_ORG, 4, 147)`
   - `XE_TERR_NAME = xt.XE_TERR_NAME`
4. **Stats refresh** — optional `UPDATE STATISTICS WC_CUSTATTR_FS;` (Fabric Warehouse auto-manages stats; usually unneeded, but kept for parity with Informatica's `ANALYZE TABLE`).

**Pipeline parameter:** `pDatasourceNumId` (replaces `$$DATASOURCE_NUM_ID`)
**Trigger:** Tumbling-window every 6 hours from 17:00 UTC (or Canon time-zone equivalent)

**Effort:** Medium — about 70% FabricShift-auto-generated, 30% manual (mostly: pinning the bronze landings for the two lookup tables and the parameter mapping).

### Key DDL for the target (Fabric Warehouse)

```sql
CREATE TABLE WC_CUSTATTR_FS (
  REGISTRY_ID                VARCHAR(30),
  PARTY_NAME                 VARCHAR(360),
  PARTY_TYPE                 VARCHAR(30),
  PARTY_STATUS               VARCHAR(8),
  ACCOUNT_NUMBER             VARCHAR(30),
  ACCOUNT_STATUS             VARCHAR(8),
  ACCOUNT_DESCRIPTION        VARCHAR(240),
  CLASSIFICATION             VARCHAR(30),
  ACCOUNT_TYPE               VARCHAR(30),
  CUSTOMER_SITE_NUMBER       VARCHAR(30),
  SITE_STATUS                VARCHAR(8),
  BILL_TO_FLAG               VARCHAR(7),
  SHIP_TO_FLAG               VARCHAR(7),
  CUSTOMER_ACCT_SITE_ID      DECIMAL(15,0),
  ADDRESS1                   VARCHAR(240),
  ADDRESS2                   VARCHAR(240),
  ADDRESS3                   VARCHAR(240),
  ADDRESS4                   VARCHAR(240),
  CITY                       VARCHAR(60),
  STATE                      VARCHAR(60),
  ZIP_CODE                   VARCHAR(60),
  TERRITORY                  VARCHAR(40),
  MAX_KEY                    VARCHAR(150),
  GLN_KEY                    VARCHAR(150),
  TORICO_SITE_ID             VARCHAR(150),
  TEACHING_HOSPITAL          VARCHAR(150),
  HOSPITAL_NON_HOSPITAL      VARCHAR(150),
  HOSPITAL_STAFFED_BED_SIZE  VARCHAR(150),
  SALESTRAK_STATUS           VARCHAR(150),
  TAMS_CREDIT_APPROVAL_DATE  VARCHAR(150),
  TAMS_CREDIT_APPROVED_BY    VARCHAR(150),
  TAMS_ACCT_OPENED_DATE      VARCHAR(150),
  CREDIT_COLLECTION_STATUS   VARCHAR(150),
  BPCS_LAST_TRX_DATE         VARCHAR(150),
  BPCS_AVG_PAY_DAYS          VARCHAR(150),
  BPCS_RCM_REFERENCE         VARCHAR(150),
  COLLECTOR_NAME             VARCHAR(30),
  CREDIT_CHECK_FLAG          VARCHAR(1),
  CREDIT_HOLD_FLAG           VARCHAR(1),
  MIN_RECEIPT_AMOUNT         DECIMAL(15,0),
  CREDIT_LIMIT               DECIMAL(15,0),
  ORDER_CREDIT_LIMIT         DECIMAL(15,0),
  ATTACHMENT_FLAG            VARCHAR(1),
  PARTY_RELATIONSHIP_FLAG    VARCHAR(1),
  ACCOUNT_RELATIONSHIP_FLAG  VARCHAR(1),
  PARTY_CONTACT_FLAG         VARCHAR(1),
  ACCOUNT_CONTACT_FLAG       VARCHAR(1),
  SITE_CONTACT_FLAG          VARCHAR(1),
  ACCOUNT_SUB_CLASS          VARCHAR(150),
  W_INSERT_DT                DATETIME2,
  W_UPDATE_DT                DATETIME2,
  CUST_ACCOUNT_ID            DECIMAL(15,0),
  TOR_REP_CODE               VARCHAR(150),
  IB_ROLL_UP                 VARCHAR(150),
  SITE_USE_CODE              VARCHAR(30),
  SITE_USE_STATUS            VARCHAR(10),
  SITE_USE_LOCATION          VARCHAR(50),
  INTEGRATION_ID             VARCHAR(80)  NOT NULL,
  DATASOURCE_NUM_ID          DECIMAL(15,0) NOT NULL,
  COUNTY                     VARCHAR(60),
  COUNTRY                    VARCHAR(60),
  TAMS_PURPOSE               VARCHAR(150),
  IB_WAREHOUSE_ORG           VARCHAR(150),
  PAYMENT_TERMS              VARCHAR(30),
  SERVICE_COST_CENTER        VARCHAR(150),
  UL_ZBM_NAME                VARCHAR(150),
  SUB_ACCOUNT_DESCRIPTION    VARCHAR(240),
  XE_TERR_NAME               VARCHAR(240)
  -- informational composite PK: (INTEGRATION_ID, DATASOURCE_NUM_ID)
);
```

### Open questions / risks

| Ref | Question / Risk | For |
|---|---|---|
| Q-3.1 | `TAMS_QV_CUST_INFO` is a custom Oracle view. As with XML #1, we need the **view DDL** to understand the real source surface (it's likely joining `HZ_PARTIES`, `HZ_CUST_ACCOUNTS`, `HZ_PARTY_SITES`, `HZ_CUST_ACCT_SITES_ALL`, etc., plus probably the BPCS legacy tables given the `BPCS_*` columns). | Canon DBA |
| Q-3.2 | `$$DATASOURCE_NUM_ID` value — what's the current production value and how is it set? Likely a parameter file or fixed per-environment. Need this for the Fabric pipeline parameter. | Canon Dev |
| Q-3.3 | The OBIA composite PK `(INTEGRATION_ID, DATASOURCE_NUM_ID)` is informational only on the Oracle target too (KEYTYPE=PRIMARY KEY in the DTD but DDL doesn't show a UK). Same will be true in Fabric Warehouse. Confirm acceptable. | Canon Dev / Architect |
| Q-3.4 | `IB_WAREHOUSE_ORG` encoding: confirm the source always carries a leading 3-char numeric organization id. If shorter / longer / non-numeric, `TO_DECIMAL(SUBSTR(...,0,3))` will fail. Current Informatica `ERROR('transformation error')` would reject the row — Fabric behaviour should match. | Canon Dev |
| Q-3.5 | **6-hour refresh cadence** vs the daily cadence of other jobs — confirm same in production and acceptable for the Fabric design. Sub-daily refresh means we need an efficient incremental option if the underlying view becomes expensive. | Canon Integration Lead |
| Q-3.6 | The "`$Target` connection" on `LKP_XE_TERR_NAME` is overridden to `PROJ4` (EBS source) at session level. The transform-level metadata is misleading. Confirm `PROJ4` is correct in production (consistent with other XMLs). | Canon DBA |
| Q-3.7 | Several output columns (`TEACHING_HOSPITAL`, `HOSPITAL_NON_HOSPITAL`, `HOSPITAL_STAFFED_BED_SIZE`, `SALESTRAK_STATUS`, `TAMS_CREDIT_APPROVAL_DATE`, `BPCS_*`) are declared `VARCHAR2(150)` on both source and target — i.e. text fields. Some look semantically date-typed (`TAMS_CREDIT_APPROVAL_DATE`, `BPCS_LAST_TRX_DATE`, `TAMS_ACCT_OPENED_DATE`). Confirm these are kept as strings (passthrough) and not cast to dates downstream. | Canon Finance / Dev |
| Q-3.8 | `BPCS_*` column names suggest a legacy BPCS ERP source feeding into the underlying view — confirm whether BPCS is in scope for the broader 600+-estate migration and whether its source connectors will be available in Fabric. | Canon Architect |
| Q-3.9 | Target writer has `Delete=YES, Insert=YES, Update as Update=YES` on the writer attributes — yet the session uses `Truncate + Treat rows as Insert`. The DELETE / UPDATE flags are inert. Confirm that's the case; otherwise we have to model DML logic too. | Canon Dev |
| Q-3.10 | `$Source` connection at session level = `PROJ4`. Same pattern as XML #1 and #2 — consistent confirmation that **PROJ4 is the production EBS read connection** is now mandatory. | Canon DBA |

---

## XML #4 — `wf_Sales_Backlog_lines.XML`

**File:** `docs/Informatica Wf XML/Informatica Wf XML/wf_Sales_Backlog_lines.XML` (3 421 lines — by far the largest)
**Inventory rows:** Folder `TAMS_Custom_Loads` · Workflow `wf_Sales_Backlog_lines` (2 dependent sessions)
- Seq 1: Session `Custom_SDE_ORAR1211_TAMS_FS_SALES_BACKLOG_LINES` / Mapping `Custom_SDE_FS_SALES_BACKLOG_LINES` · SRC = "Source Query has multiple Oracle tables" → TGT `FS_SALES_BACKLOG_LINES`
- Seq 2: Session `Custom_SIL_F_SALES_BACKLOG_LINES` / Mapping `Custom_SIL_F_SALES_BACKLOG_LINES` · SRC `FACT_SALES_CREDITS, FS_SALES_BACKLOG_LINES2, WC_PFA_MAIN_D, WC_CONTG_HOLD` → TGT `F_SALES_BACKLOG_LINES`

**Pattern:** Two-stage SDE → SIL, both heavy SQL Override + Update Strategy + many OBIA-dim lookups; full-refresh truncate+insert semantics
**FabricShift classification:** **Complex** (the highest tier in the 4 PowerCenter jobs)

### Big-picture summary

A daily order-line backlog fact build. The SDE pulls **EBS order lines + headers + transaction types + items + opportunity track + territory** via a 200-line SQL Override that includes PL/SQL package function calls (`apps.xxtams_booking_download_pkg.*`) and a **3-level `NVL` fallback** to derive the `SYSTEM_ITEM` code. It then runs through **12 lookups + 2 Expressions + an Update Strategy** before staging to `FS_SALES_BACKLOG_LINES`. The SIL joins that staging table to three Oracle-DW tables (`FACT_SALES_CREDITS`, `WC_PFA_MAIN_D`, `WC_CONTG_HOLD`) via the SQ override's 4-table outer join, then runs **14 OBIA conformed-dim lookups** (mostly `W_*_D` tables) to attach surrogate keys (`*_WID`), plus 2 Expressions + an Update Strategy, and writes the conformed fact `F_SALES_BACKLOG_LINES` (127 columns) with truncate+insert.

### Workflow

- `Start → Custom_SDE_ORAR1211_TAMS_FS_SALES_BACKLOG_LINES → [PrevTaskStatus=SUCCEEDED] → Custom_SIL_F_SALES_BACKLOG_LINES`
- **Schedule: `ONDEMAND`** — not scheduled internally. Triggered by an external scheduler / parent workflow (likely the OBIA EXECUTION_PLAN chain).
- Both task instances `REUSABLE=YES` (so they're invocable from other workflows in the estate).
- `FAIL_PARENT_IF_INSTANCE_FAILS=NO` on both — workflow completes regardless.

### SDE side — `Custom_SDE_FS_SALES_BACKLOG_LINES`

#### Source qualifier — a 200-line SQL Override

EBS tables joined directly in the override:

| Schema | Table | Role |
|---|---|---|
| (BIS) | `BIS_OE_ORDER_BACKLOG_LINES` (OLB) | Backlog-line driver view |
| `ONT` | `OE_ORDER_LINES_ALL` (OL) | Order line detail |
| `ONT` | `OE_TRANSACTION_TYPES_TL` (LTYPE, HTYPE) | Line type + Order type names |
| `ONT` | `OE_ORDER_HEADERS_ALL` (OH) | Order header (attribute flexfields heavily used) |
| `INV` | `MTL_SYSTEM_ITEMS_B` (ITEM) | Item, with `ORGANIZATION_ID=83` filter |
| `PO` | `PO_HEADERS_ALL` | Multi-PO aggregation via `LISTAGG(SEGMENT1, ', ')` |
| `OS_*` synonyms | `OS_MTL_SYSTEM_ITEMS_MASTER_ORG`, `OS_OE_ORDER_LINES_ALL`, `OS_CSI_ITEM_INSTANCES` | 3-level fallback `SYSTEM_ITEM` lookup |
| `INV` | `MTL_ITEM_CATEGORIES`, `MTL_CATEGORY_SETS`, `MTL_CATEGORIES` | Item category filter (`TAMS Inventory` / segment2=`SYSTEM`) |
| custom | `xx_aso_opptrak_opportunities` (OPTY) | Opportunity track (filters out 2 named opps) |
| `AR` | `hz_cust_acct_sites_all` (HCASA) | Ship-to site |
| custom | `ra_territories` (TTY) | Territory codes (`segment3`) |

**Embedded business rules in the override:**
- `ORACLE_LINE_NUMBER` = `line_number.shipment_number.option_number.component_number.service_number` — DECODE-built hierarchical line key (4 optional dot-separated levels)
- `TAMS_BOOKED_DATE = TO_DATE(OH.ATTRIBUTE14,'YYYY/MM/DD HH24:MI:SS')` — same flexfield pattern as XML #2
- `SID = OH.ATTRIBUTE3`, `MODALITY = OH.ATTRIBUTE9`, `SERVICE_COST_CENTER = OH.ATTRIBUTE4`, `MODEL = OL.ATTRIBUTE12`
- `CURRENT_AMOUNT = DECODE(line_category_code,'RETURN', -ordered_quantity, ordered_quantity) * unit_selling_price` (negate qty for RETURN lines)
- `CURRENT_QUANTITY` and `CURRENT_DISCOUNT` likewise computed inline
- `PO_NUMBER` = `LISTAGG(SEGMENT1) WITHIN GROUP (ORDER BY CREATION_DATE, PO_HEADER_ID)` — comma-separated PO list
- **`SYSTEM_ITEM`** = 3-level `NVL` fallback: (1) current item's `SEGMENT1` from MSI under `TAMS Inventory` category set, segment2=`SYSTEM`, with exclusion list of 10 `segment1` suffixes; (2) sibling order line's item; (3) install-base instance's item (`OS_CSI_ITEM_INSTANCES.external_reference = OH.attribute3`)
- `PBOM_ITEM_ID` = correlated subquery scoping to `ITEM_TYPE='TAMS PTO MODEL'`
- **`ORDER_FIRST_SHIPMENT_DATE` = `apps.xxtams_booking_download_pkg.first_part_shipped_date(OLB.header_id)`** — PL/SQL package call ⚠️
- **`INCL_IN_BOOKING_FLAG` = `apps.xxtams_booking_download_pkg.get_incl_in_booking_flag(ordered_item, inventory_item_id, sales_channel_code, item_type)`** — PL/SQL package call ⚠️
- `TERRITORY_CC = ra_territories.SEGMENT3`

#### SDE lookups (12)

`LKP_PROJECT_DATES`, `LKP_PROJECTS`, `LKP_ORIG_BILL_DATE`, `LKP_CUSTOMER`, `LKP_SHIP_TO_CUSTOMER`, `LKP_BILL_TO_CUSTOMER`, `LKP_SALES_COST_CENTER`, `LKP_BOOK_AMOUNTS`, `LKPTRANS`, `LKPTRANS_SEG4`, `LKP_SALES_ZONE`, `LKP_ITEM_COST` — most against the Oracle DW or EBS to attach pricing/project/customer attributes.

#### SDE Expressions

- `EXPTRANS`: derives `INTEGRATION_ID = TO_CHAR(HEADER_ID)||'~'||TO_CHAR(LINE_ID)` (composite OBIA key), `OUT_ORDER_NUMBER = TO_CHAR(ORDER_NUMBER)`
- `EXPTRANS1`: `OUT_ITEM_COST = IIF(ISNULL(ITEM_COST), 0, ITEM_COST)` (null-to-zero coalesce after `LKP_ITEM_COST`); `OUT_OPEN_MOD = DECODE(TRUE, OPEN_MOD='1','YES', OPEN_MOD='0','NO', OPEN_MOD)` (flag normalisation)

#### SDE Update Strategy

`UPDTRANS` with **`Update Strategy Expression = 0`** = `DD_INSERT` constant → every row tagged INSERT. Combined with `Truncate target=YES` and `Treat rows as=Data driven`, the **net is full-refresh truncate+insert** (the Update Strategy transform is effectively a no-op here, kept for design symmetry).

#### SDE target — `FS_SALES_BACKLOG_LINES`

- Connection: target Oracle DW
- Truncate + Bulk Insert
- Forward Rejected Rows = YES (rejects flow to `.bad` file)

### SIL side — `Custom_SIL_F_SALES_BACKLOG_LINES`

#### SIL Source Qualifier — 4-table outer join (Oracle `(+)` syntax)

```sql
FROM   FS_SALES_BACKLOG_LINES, FACT_SALES_CREDITS, WC_PFA_MAIN_D, WC_CONTG_HOLD
WHERE  FS_SALES_BACKLOG_LINES.HEADER_ID = FACT_SALES_CREDITS.ORDER_HEADER_ID(+)
   AND WC_PFA_MAIN_D.ORDER_HEADER_ID(+) = FS_SALES_BACKLOG_LINES.HEADER_ID
   AND FS_SALES_BACKLOG_LINES.HEADER_ID = WC_CONTG_HOLD.HEADER_ID(+)
```

— equivalent to `LEFT JOIN` of staging to three sibling DW tables on `HEADER_ID`. Brings in:
- `FACT_SALES_CREDITS` — AE1/AE2/AE3/SM1/SM2/ZBM1/ZBM2/RLCSM1 booking & billing percentages and rep names (28 cols)
- `WC_PFA_MAIN_D` — `DETAIL`, `NOTE_TYPE`, `NOTES`, `PO_ISSUE_DATE`, `EX_FACT_DATE`, `RCT_DATE`
- `WC_CONTG_HOLD` — `HOLD_NAME`, `HOLD_COMMENT` (contingent hold info)

#### SIL lookups (14) — **the OBIA conformed-dim lookups**

| Lookup | Target table | Returns (WID) |
|---|---|---|
| `LKP_ITEM_WID` | (W_INV_PRODUCT_D / W_ITEM_D-style) | `ITEM_WID` |
| `LKP_IB_WID` | Install Base dim | `IB_WID` |
| `LKP_MODALITY_WID` | Modality dim | `MODALITY_WID` |
| `LKP_PRICE_LIST_WID` | Price list dim | `PRICE_LIST_WID`, `PRICE_LIST_NAME` |
| `LKP_CUSTOMER` | `W_PARTY_D` / `W_CUSTOMER_D` | `CUSTOMER_WID`, `CUSTOMER` |
| `LKP_CUSTOMER_ACCT` | `W_CUSTOMER_ACCOUNT_D` | `CUSTOMER_ACCT_WID`, `CUST_ACCT_NUMBER` |
| `LKP_PRODUCT_WID` | Product hierarchy dim | `PRODUCT_WID` |
| `LKP_COST_CENTER_WID` | Cost-centre dim | `COST_CENTER_WID` |
| `LKP_ORDER_WID` | Order dim | `SALES_ORDER_WID`, `ORIGINAL_SALES_ORDER_WID` |
| `LKP_SHIP_TO_CUSTOMER_ACCT` | `W_CUSTOMER_ACCOUNT_D` | `SHIP_TO_CUST_ACCT_WID`, `SHIP_TO_CUST_ACCT_NUMBER` |
| `LKP_BILL_TO_CUSTOMER_ACCT` | `W_CUSTOMER_ACCOUNT_D` | `BILL_TO_CUST_ACCT_WID`, `BILL_TO_CUST_ACCT_NUMBER` |
| `LKP_SHIP_TO_CUSTOMER` | `W_PARTY_D` | `SHIP_TO_CUSTOMER_WID`, `SHIP_TO_CUSTOMER` |
| `LKP_BILL_TO_CUSTOMER` | `W_PARTY_D` | `BILL_TO_CUSTOMER_WID`, `BILL_TO_CUSTOMER` |
| `LKP_CURRENT_BOOK_AMT` | Booking-amount lookup | `CURRENT_BOOK_AMT` |

→ **Every one of these reads an OBIA-style conformed dimension in the Oracle DW.** Same dependency problem as XML #2's `W_CUSTOMER_ACCOUNT_D` — but here it spans ~10 distinct conformed dim tables, each populated by other ETL jobs in the 600+-estate.

#### SIL Expressions + Update Strategy

- 2 expressions (mostly passthroughs with a few derivations like `OpenMODType`, `CONVERSION_FLG`, `TAMS_BOOKED_DATE_WID` from a date conversion)
- `UPDTRANS` with Update Strategy Expression = `0` (`DD_INSERT`) — same pattern; net behaviour is truncate+insert despite the transform's presence

#### SIL target — `F_SALES_BACKLOG_LINES` (127 columns)

- **PK declared: `INTEGRATION_ID` (VARCHAR(50)) NOT NULL** — single-column PK from SDE-derived `HEADER_ID~LINE_ID`
- 16 `*_WID` surrogate-key columns + 13 descriptive companion text columns (CUSTOMER, ITEM, etc.)
- 12 AE/ZBM/SM/RLCSM booking + billing % and name columns (sales-credit splits across reps)
- Truncate + Bulk Insert

### Closes the `FS_SALES_BACKLOG_LINES2` mystery (Q-Open from inventory analysis)

`FS_SALES_BACKLOG_LINES2` is **not** a separate physical table — it is a PowerCenter **source-definition alias** for the same physical Oracle DW table `FS_SALES_BACKLOG_LINES`. PowerCenter requires unique source-instance names within a folder; because the table appears both as the SDE's **target** and as the SIL's **source** in the same folder, the SIL needs a separately-named source definition (`FS_SALES_BACKLOG_LINES2`). The SQ override uses the un-suffixed physical name. **Action: no second table to build in Fabric.**

### Recommended Fabric design

This is the job that will most challenge the "70–90% FabricShift automation" promise (SOW §4.3 / Appendix A). Concrete design:

**Stage 1 — SDE → `FS_SALES_BACKLOG_LINES` (staging)**

1. **Replace the EBS PL/SQL function calls** — `apps.xxtams_booking_download_pkg.first_part_shipped_date` and `.get_incl_in_booking_flag` must be **re-implemented in T-SQL** as scalar functions / inline expressions on the Fabric side. Need source code from Canon. **Critical decision point** — these functions are opaque to FabricShift.
2. Land EBS bronze tables (the 11+ tables joined in the override) into Lakehouse, plus the `OS_*` synonym targets.
3. Port the SQL Override to T-SQL Warehouse (LISTAGG → STRING_AGG; correlated subqueries OK; the 3-level NVL fallback for `SYSTEM_ITEM` becomes `COALESCE`).
4. Wire the 12 lookups as `LEFT JOIN`s in the same INSERT-SELECT (eliminates the lookup-cache overhead and is cheaper in MPP).
5. The two Expressions become inline T-SQL `CASE WHEN`s.
6. `INSERT INTO FS_SALES_BACKLOG_LINES SELECT ...` after `TRUNCATE TABLE FS_SALES_BACKLOG_LINES;`.

**Stage 2 — SIL → `F_SALES_BACKLOG_LINES` (conformed fact)**

1. Run the 4-way LEFT JOIN as a T-SQL CTE (modern join syntax replaces Oracle `(+)`).
2. Wire the 14 OBIA-dim lookups as `LEFT JOIN`s to the conformed `W_*_D` tables.
3. ⚠️ **Critical dependency** (same problem as XML #2, much bigger surface): all 14 conformed-dim tables must exist in Fabric Warehouse with current values. **Options (same A/B/C as XML #2 Q-2.3) but at scale:**
   - (A) **Inline-replace lookups with direct EBS joins** — practical for some (customer, item) but not for synthetic dims like `MODALITY_WID`. Increases SQL Override surface.
   - (B) **Pre-migrate the OBIA conformed-dim layer first** — most production-faithful but creates a large ordering constraint on the 600+-job migration.
   - (C) **Cross-database query from Fabric to existing Oracle DW** — easiest for POC; defers OBIA decommissioning.
4. `INSERT INTO F_SALES_BACKLOG_LINES SELECT ...` after `TRUNCATE`.

**Orchestration:** ADF parent pipeline:
- Stage 1 pipeline → success condition → Stage 2 pipeline
- Both reusable templates (since both PowerCenter sessions are `REUSABLE=YES`)
- Trigger: **on-demand / external** (matching `SCHEDULETYPE=ONDEMAND`). Most likely the wider OBIA Execution Plan or DAC equivalent triggers it — confirm with Canon.

### Effort estimate

| Component | Auto-portable by FabricShift? | Manual effort |
|---|---|---|
| EBS bronze landings (~12 tables) | ✅ template-driven | Low |
| SDE SQL Override (~200 lines) | ⚠️ mostly | Hand-tune `LISTAGG`→`STRING_AGG`, `DECODE` chains, 3-level `NVL` fallback, Oracle `(+)` → ANSI |
| **PL/SQL package functions** | ❌ | **High — Canon must provide source; we re-implement in T-SQL** |
| 12 SDE lookups | ✅ as LEFT JOINs | Low |
| 2 SDE Expressions | ✅ | Low |
| Update Strategy = DD_INSERT | ✅ no-op | None |
| SIL 4-way SQ outer join | ✅ | Convert `(+)` syntax |
| **14 SIL OBIA-dim lookups** | ⚠️ partial | **Medium-high — depends on Option A/B/C choice on conformed dims** |
| 2 SIL Expressions + Update Strategy | ✅ | Low |
| Target DDL (127 cols, 1 PK) | ✅ | None |

This is the mapping that demonstrates **why FabricShift's "70–90% automated" claim is honest** rather than overstated — the PL/SQL functions and the OBIA-dim dependency map are exactly the 10–30% manual residual.

### Open questions / risks

| Ref | Question / Risk | For |
|---|---|---|
| Q-4.1 | **PL/SQL package source code** for `apps.xxtams_booking_download_pkg.first_part_shipped_date` and `.get_incl_in_booking_flag` — needed to re-implement in T-SQL. Without these the SDE cannot be migrated. | Canon DBA / Dev |
| Q-4.2 | OBIA conformed-dim dependency (14 lookups, ~10 distinct `W_*_D` tables) — pick strategy A/B/C (see XML #2 Q-2.3 — applies more critically here). | Canon Architect + Dev |
| Q-4.3 | SIL source instance `FS_SALES_BACKLOG_LINES2` is just a PC metadata alias for the same physical `FS_SALES_BACKLOG_LINES` table — **answered, no second table to build.** Updating earlier note in Excel cross-reference. | — (resolved) |
| Q-4.4 | Schedule is `ONDEMAND` — who/what triggers the workflow? Likely OBIA Execution Plan / DAC. We need the parent trigger spec to wire the ADF master orchestration. | Canon Dev / Integration Lead |
| Q-4.5 | The 4-table SIL outer join uses Oracle `(+)` syntax. We'll convert to ANSI `LEFT JOIN`. Confirm this is semantically equivalent in Canon's case (no edge case where `(+)` filtering differs). | Canon Dev |
| Q-4.6 | `BIS_OE_ORDER_BACKLOG_LINES` is a BIS-prebuilt view in EBS — confirm available in CMSU EBS; some EBS instances have it disabled. If absent we'd need to inline its definition. | Canon DBA |
| Q-4.7 | Hardcoded filters: `ORGANIZATION_ID=83`, `category_set_name='TAMS Inventory'`, segment2=`'SYSTEM'`, exclusion list of 10 item-segment1 suffixes, opportunity name exclusion list. Confirm to keep hardcoded or parameterise. | Canon Finance / Architect |
| Q-4.8 | Custom EBS table `xx_aso_opptrak_opportunities` — confirm this is an in-scope source for the broader migration (it appears only in this job among the 6 samples but will surely appear in others). | Canon Dev |
| Q-4.9 | Both SDE & SIL Update Strategies are hardcoded to `DD_INSERT` (Expression=`0`) → behaviour is truncate+insert. Confirm Canon doesn't expect incremental MERGE for this job (current behaviour rebuilds the whole backlog from scratch on every run, which is correct for a "current state" backlog). | Canon Dev |
| Q-4.10 | `INTEGRATION_ID` is the PK on the conformed fact `F_SALES_BACKLOG_LINES`, derived from `HEADER_ID~LINE_ID`. Confirm uniqueness assumption holds (one row per EBS order-line at the conformed level — no duplicates from the joined `FACT_SALES_CREDITS` etc.). The 4-table outer joins are all on `HEADER_ID`, not `(HEADER_ID, LINE_ID)`, so if there are multiple `FACT_SALES_CREDITS` rows per order header (one per credit rep) we'd risk duplicate keys. Validate. | Canon Dev / Finance |
| Q-4.11 | The 16 `*_WID` columns and OBIA composite key are not marked `NOT NULL` in the target DDL despite the OBIA convention. If conformed dim lookups fail, rows get null WIDs — confirm this is acceptable in Fabric (or add `ISNULL → 0` defaulting as some OBIA jobs do). | Canon Dev |
| Q-4.12 | Mapping description fields are empty on this mapping (vs the "Custom TCA Customer details." comment on XML #3). Document the business purpose with Canon before signing off the migration. | Canon Dev |

---

## IDMC Package #5 — `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC`

**Package:** `docs/M_CMSU_ACCOUNTS_ORACLE_TO_SFDC/` (IICS export package, `DTEMPLATE` ZIP)
**Inventory row:** Project `INFA_INTEGRATIONS` · Mapping Task `MT_CMSU_ACCOUNTS_ORACLE_TO_SFDC` · Mapping `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC` · SRC = "EBS Source Query" · TGT = `SFDC/Account`
**Source IICS Org:** `CMSU-QA` (Canon Medical Systems USA — QA tenant)
**Project:** `DW_SMP` ("Dataware Simplification")
**Secure Agent Group:** `INFAGTWD01`
**Pattern:** **Queue-driven near-real-time batch sync** — EBS app inserts pending changes into a queue table, IDMC task runs on a short schedule, syncs to SFDC, then drains the queue
**FabricShift classification:** **Medium** (single-hop mapping, but heavy embedded SQL + cross-system queue semantics)

### Headline correction to earlier assumption

In our planning session I described the IDMC jobs as "real-time OCI ↔ SFDC integration". After inspecting the mapping I have to correct that — **this is *not* true streaming / CDC. It is queue-driven polling.** The pattern is:

1. Oracle EBS application code (triggers / PL/SQL) inserts rows into a custom **work-queue table `apps.XX_TAMS_TERRITORY_UPDATES`** whenever a relevant account/territory changes.
2. The IDMC mapping task runs on a short interval (this is the **"5-minute integration latency"** the SOW v2.1 §3 mentions for the current IDMC estate).
3. Each run:
   - **`SELECT`s** all EBS accounts whose `cust_acct_site_id` or `territory_id` matches a row in the queue (9-table join across `HZ_*` and `RA_*` plus a custom DHC reference table).
   - **Upserts** each row to SFDC `Account` via REST API on the custom external-ID field `External_ID__c`.
   - **`DELETE`s** the processed entries from the queue (two DELETE statements as Post-SQL — one by `CUST_ACCT_SITE_ID`, one by `TERRITORY_ID`, each followed by `commit;`).

The "real-time" qualifier is **soft real-time** (≤ 5-minute lag), not streaming.

### Mapping anatomy

| Element | Value |
|---|---|
| Mapping type | IICS `DTEMPLATE` (mapping definition, not a parameterised template instance) |
| Eco-system / Engine | Standard IDMC mapping (no Spark / no Elastic) |
| Pipeline | `src_HZ_CUST_ACCOUNTS` → (single edge) → `tgt_ACCOUNT` |
| Transformations | **2 only** (Source + Target) — no Joiner / Expression / Lookup / Update Strategy |
| Source connection | `ORA_EBS_1211_PRODQASFDC` — Oracle (described as "Oracle EBS DEV connection" in package metadata) |
| Source object type | **QUERY** (custom SQL, not table) — 55-column projection |
| Source customQuery | **5 718 chars** — see SQL section below |
| Source Post SQL | **5 308 chars** — two DELETE statements on `XX_TAMS_TERRITORY_UPDATES` |
| Source Pre SQL | (empty) |
| Target connection | `SFDC_QA` — Salesforce |
| Target object | `Account` (standard sObject) |
| Operation | **`Upsert`** (NOT Insert/Update separately) |
| Upsert key | `External_ID__c` (custom external-ID field — likely populated with `CUST_ACCT_SITE_ID` from source) |
| Bulk API | **Disabled** (`useBulkApi=false`, `useBulkApiV2=false`) — uses standard REST API |
| Batch size | 200 records / request |
| `setFieldsToNull` | **`true`** ⚠️ source NULLs overwrite target — full attribute snapshot semantics, not partial update |
| Forward Rejected Rows | `true` — bad rows go to error file, run continues |
| Field mapping mode | **MANUAL** — explicit 39 field-to-field bindings |

### What the source SQL does

The custom query joins **9 EBS objects + 1 subquery + 1 custom data-load table**:

| Schema | Table | Role |
|---|---|---|
| `apps` | `hz_cust_accounts` (hca) | Customer account |
| `apps` | `ar_lookups` (al) | Account-type description (`CUSTOMER_TYPE` lookup) |
| `apps` | `hz_cust_acct_sites_all` (hcas) | Customer account sites (with heavy `attribute2,4,6,7,8,11,12,13` flexfield usage) |
| `apps` | `hz_cust_site_uses_all` (hcsu) | Site use code — filtered to `SHIP_TO` |
| `apps` | `hz_party_sites` (hps) | Party-site bridge |
| `apps` | `hz_locations` (hl) | Address |
| `apps` | `hz_parties` (hp) | Party (account name source) |
| `apps` | `ra_territories` (ter) | Receivables territory (returns segment2 = zone, segment3 = cost_center, segment4 = territories) |
| `apps` | `xxtams_dhc_data_load` (max) | **Custom** — manually-loaded Definitive Healthcare data (network, Medicare provider #, hospital ownership, website, phone) |
| inline subquery | `bill_to` over `hz_*` filtered to `site_use_code='BILL_TO' AND primary_flag='Y'` | Bill-to address (separate from the row's ship-to address) |

**Filters / business rules embedded in the query:**
- `hcas.attribute2 IN ('INT','IBC','SBG')` — only sites of 3 specific types
- `hcsu.site_use_code = 'SHIP_TO'` (with bill-to address joined separately via subquery)
- **Queue gate:** `(ter.segment4||'-'||segment3 IN (SELECT territory_id FROM apps.XX_TAMS_TERRITORY_UPDATES)) OR (hcas.cust_acct_site_id IN (SELECT cust_acct_site_id FROM xxtams.XX_TAMS_TERRITORY_UPDATES))`

**Embedded derivations:**
- `account_status = DECODE(hca.status,'A','Active','I','Inactive')`
- `account_owner = ter.name`
- `ae_name = SUBSTR(ter.name, 1, INSTR(ter.name,'US.')-2)` — string-parse trick to extract AE from territory name
- `SHIPPING_STREET = NVL(addr1,'')||' '||NVL(addr2,'')||' '||NVL(addr3,'')` — concatenated address line
- `idn_affiliations = SUBSTR(network_name || CHR(10) || network_parent_name, 1, 255)` — newline-separated affiliations, truncated to 255 chars
- **`gpo_affiliations = apps.XXTAMS_SFDC_UTIL_PKG.XXTAMS_SFDC_ACCOUNT_GPO(hcas.cust_acct_site_id)`** — **PL/SQL package call** ⚠️ (returns aggregated GPO list — opaque to FabricShift)
- `sub_classification_description` = correlated subquery against `fnd_flex_values_vl` + `fnd_flex_value_sets` on flex value set `'TAMS_TCA_ACCT_SUB_CLASS'`
- 12 site-attribute flexfield mappings (`attribute2`→`icode`, `attribute4`→`max_id`, `attribute6`→`hospital_yn`, `attribute7`→`bed_size`, `attribute8`→`gln`, `attribute9`→`torico_id`, `attribute10`→`sub_classification`, `attribute11`→`ul_territories`, `attribute12`→`service_cc`, `attribute13`→`xe_territories`)

### Post-SQL — drains the queue

After the row pipeline completes, **two DELETE statements** run against the queue:

```sql
DELETE FROM apps.XX_TAMS_TERRITORY_UPDATES WHERE CUST_ACCT_SITE_ID IN (... same 9-table SELECT ...);
commit;

DELETE FROM apps.XX_TAMS_TERRITORY_UPDATES WHERE TERRITORY_ID IN (... same 9-table SELECT ...);
commit;
```

**This is a classic queue-drain pattern**: the same SELECT that drove the SFDC upsert is rerun to identify which queue entries can now be cleared. **Reliability concern:** if SFDC upsert succeeds for some rows and fails for others, IDMC still drains all qualifying queue entries — the failed rows go to the reject file and **the queue entry is gone**. That's an *at-most-once* delivery model with a reject-file fallback. Worth confirming Canon's current operational handling of those rejects.

### Field mapping (39 columns Oracle → SFDC `Account`)

Source columns from the query mapped into SFDC Account fields (target field names resolved by `##ID` — IICS uses internal id references rather than name binding, so column-name in target is symbolic). Key mappings:

| Source (Oracle) | Target (SFDC Account – inferred) |
|---|---|
| `ACCOUNT_NAME` | `Name` (standard) |
| `ACCOUNT_NUMBER` | `AccountNumber` (standard) |
| `CUST_ACCT_SITE_ID` | **External-ID custom field** (`External_ID__c` — upsert key) |
| `ACCOUNT_DESCRIPTION` | `Description` (standard) |
| `SHIPPING_STREET` | `ShippingStreet` |
| `CITY`, `STATE`, `COUNTRY`, `POSTAL_CODE`, `COUNTY` | `Shipping*` standard fields |
| `BILL_ADDRESS1`/2/3, `BILL_CITY`, `BILL_STATE`, `BILL_COUNTRY`, `BILL_POSTAL_CODE` | `Billing*` standard fields |
| `ACCOUNT_STATUS` (`'Active'`/`'Inactive'`) | Active flag / Status custom field |
| `CLASSIFICATION`, `SUB_CLASSIFICATION`, `SUB_CLASSIFICATION_DESCRIPTION`, `ZONE`, `HOSPITAL_YN`, `BED_SIZE`, `GLN`, `TORICO_ID`, `MAX_ID`, `HOSPITAL_PHONE_NO`, `WEB_ADDRESS`, `MEDICARE_PROVIDER_NUMBER`, `UL_TERRITORIES`, `XE_TERRITORIES`, `SERVICE_CC`, `IDN_AFFILIATIONS`, `GPO_AFFILIATIONS` | Custom Account fields (`__c`) — Canon-specific healthcare-account model |
| `TERRITORY_NAME`, `CUST_ACCOUNT_ID`, `PARTY_SITE_ID` | Custom Account fields for traceability |
| `SITE_NUMBER` | Site number custom field |

Total: **39 explicit field mappings out of 55 columns selected.** The other 16 source columns appear to be referenced inside the query for filtering / aggregation only and are not propagated to SFDC.

⚠️ `setFieldsToNull=true` means **any column that returns NULL from Oracle blanks the SFDC field on every upsert.** Important when fields are sometimes populated by another path (e.g. SFDC user edits) — those edits will be wiped.

### Schedule

**Not visible in the DTEMPLATE.** The schedule lives in the **Mapping Task (`MT_CMSU_ACCOUNTS_ORACLE_TO_SFDC`)** at the IICS level, not in the mapping itself. The export package did *not* include the Mapping Task — only the Mapping. We need Canon to share the MT export (or screen-capture the schedule) to confirm cadence; the SOW assumes "5-minute" based on Canon's stated current latency.

### Recommended Fabric design

**Architecture for jobs 5 + 6 (both follow this same template):**

```
┌─────────────────────────────────────────────────────────────┐
│ Oracle EBS (on-prem)                                        │
│                                                             │
│   App / DB triggers ─▶ XX_TAMS_TERRITORY_UPDATES (queue)    │
└────────────────────────────────┬────────────────────────────┘
                                 │  (1) SHIR / Mirroring
                                 ▼
┌─────────────────────────────────────────────────────────────┐
│ Microsoft Fabric                                            │
│                                                             │
│   ADF / Data Factory pipeline (5-min tumbling-window)       │
│      │                                                      │
│      ├─(2)─▶ Script activity (Oracle): run the SELECT,      │
│      │      land delta-set into Lakehouse staging table     │
│      │                                                      │
│      ├─(3)─▶ Notebook / Azure Function:                     │
│      │       Salesforce REST upsert on External_ID__c       │
│      │       batch size 200, capture success/error          │
│      │                                                      │
│      ├─(4)─▶ Script activity (Oracle): DELETE drained       │
│      │       queue entries (commit per chunk)               │
│      │                                                      │
│      └─(5)─▶ Append audit row → OneLake Delta audit table   │
│                                                             │
└─────────────────────────────────────────────────────────────┘
```

**Critical design decisions to nail with Canon:**

| Decision | Options | Recommendation |
|---|---|---|
| Triggering pattern | (A) ADF tumbling-window every 5 min (poll). (B) Fabric Eventstream over Mirrored queue table (true streaming when a row appears). (C) Oracle GoldenGate → Eventstream. | **(A) for the POC** — matches existing behaviour, simplest. **(B)** documented as production option in D-17 (Mirroring evaluation memo, SOW §4.1). |
| At-most-once vs at-least-once delivery | Today is at-most-once with reject file. Fabric default would be at-least-once (replay failed batches). | **Switch to at-least-once with idempotent upsert** (SFDC upsert on `External_ID__c` *is* naturally idempotent — same payload twice produces the same record). This matches the SOW §4.2 idempotency design (SC-19) and is strictly an improvement over today. |
| Queue drain atomicity | Today: drain happens after the mapping completes, regardless of per-row success. | **Drain only the cust_acct_site_ids that succeeded the SFDC upsert.** Capture the success set from the Function and pass into the DELETE — proper transactional behaviour. |
| PL/SQL function `XXTAMS_SFDC_UTIL_PKG.XXTAMS_SFDC_ACCOUNT_GPO` | (A) Call from Oracle (keep on EBS, run as part of the SELECT). (B) Re-implement in T-SQL / PySpark in Fabric. | **(A)** — keep on EBS for the POC. It's a custom GPO-aggregation function; rewriting is post-POC. |
| Where to land the staged delta-set | (A) Lakehouse Delta. (B) Warehouse staging table. (C) In-memory only (no land — pipeline reads Oracle, pushes to SFDC, never persists). | **(A) Lakehouse Delta** for audit/replay; **OR (C)** if no audit requirement. POC default: (A). |
| Bulk API vs REST | Currently REST 200/batch. SFDC Bulk API 2.0 supports 10 000+ records per batch. | Keep REST for the POC to match existing behaviour; document Bulk API 2.0 as a post-POC optimisation. |

### SOW alignment

- This maps to **INT-03 SFDC ← (wait, EBS → SFDC) Account** in the SOW's Track 2 integration table (§4.2), but the direction is reversed: SOW says INT-03 is **SFDC → EBS Account**. The actual Canon IDMC mapping here is **EBS → SFDC**. This is a discrepancy worth raising with the SOW author — Canon's existing integrations include both directions; the SOW only scoped one direction.
- SOW §4.3 (FabricShift) names "**2 real Canon IDMC mappings — 1 Simple + 1 Medium**". This mapping (#5) is the **Medium candidate**: 1 source + 1 target, but with heavy embedded SQL, PL/SQL function calls, and queue semantics. Package #6 (next — `*_INACTIVE`) will likely be the Simple candidate if it's a stripped-down variant.

### Open questions / risks

| Ref | Question / Risk | For |
|---|---|---|
| Q-5.1 | **Direction discrepancy with SOW.** SOW §4.2 INT-03 = SFDC → EBS; this mapping is EBS → SFDC. Confirm the scoped real-time-integration flows with Canon. | SOW author / Canon Architect |
| Q-5.2 | **PL/SQL function `apps.XXTAMS_SFDC_UTIL_PKG.XXTAMS_SFDC_ACCOUNT_GPO(cust_acct_site_id)`** — needed source to evaluate keep-on-Oracle vs port-to-Fabric. Likely keep on Oracle for POC. | Canon DBA / Dev |
| Q-5.3 | Mapping Task `MT_CMSU_ACCOUNTS_ORACLE_TO_SFDC` is **not in the export package** — only the Mapping is. Need the MT export (or just confirmation of the schedule cadence — assumed 5 min). | Canon Integration Lead |
| Q-5.4 | Queue table `apps.XX_TAMS_TERRITORY_UPDATES` (note: also exists as `xxtams.XX_TAMS_TERRITORY_UPDATES` — two schemas referenced in the same query). Confirm both schemas, the triggers that populate them, and the row format. | Canon DBA |
| Q-5.5 | `setFieldsToNull=true` means source NULL overwrites SFDC field — confirm intended behaviour (it conflicts with typical "sync-some-fields, preserve-others" SFDC integration practice). | Canon Salesforce Admin |
| Q-5.6 | Upsert key is `External_ID__c` (custom SFDC field). Confirm population convention (presumably set to `CUST_ACCT_SITE_ID` from Oracle) and whether `External_ID__c` is unique-indexed and external-id-flagged in SFDC. | Canon Salesforce Admin |
| Q-5.7 | Bill-to address inline subquery requires `primary_flag='Y'`. Sites without a primary BILL_TO produce NULL bill-address fields in SFDC. Confirm acceptable. | Canon Finance / Dev |
| Q-5.8 | Site filter `attribute2 IN ('INT','IBC','SBG')` — hardcoded site types. Parameterise in Fabric, or keep hardcoded? | Canon Architect |
| Q-5.9 | The connection name `ORA_EBS_1211_PRODQASFDC` describes itself as the "Oracle EBS DEV connection" but is named "PRODQA" — confirm the actual prod connection name + endpoint. | Canon DBA |
| Q-5.10 | Custom reference table `apps.xxtams_dhc_data_load` — confirm refresh process (likely a separate IDMC/manual load from Definitive Healthcare). Migration of that loader is out of scope for the POC but on the 600+-job roadmap. | Canon Dev |
| Q-5.11 | Current at-most-once delivery semantics (queue drained regardless of per-row success) — confirm whether Canon wants to keep this or move to **at-least-once with idempotent upsert** in Fabric (recommended; matches SOW idempotency SCs). | Canon Architect |
| Q-5.12 | The 9-table source SELECT and the 9-table Post-SQL SELECT are essentially identical — running it twice per cycle costs DB time. In Fabric we can capture the success set once and avoid the second SELECT. Confirm acceptable. | Canon DBA |

---

## IDMC Package #6 — `M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC`

**Package:** `docs/M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC/` (IICS export package, `DTEMPLATE` ZIP)
**Inventory row:** Project `INFA_INTEGRATIONS` (per Excel) — but the **export package places it under project `SRC_TO_SFDC`** ⚠️ (different from #5's `DW_SMP`)
**Mapping Task:** `MT_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC` (not in package — see Q-6.1)
**Mapping:** `M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC`
**Pattern:** **Deactivation propagation** — for "OTH"-type sites in EBS, locate the matching SFDC Account via external-ID lookup and update its status field to `'Inactive'`; never create new SFDC records
**FabricShift classification:** **Simple** (structurally more transformations than #5, but each does very little — 2-field update + 1-field delete)

### How it differs from #5 (the "Active" twin) — at a glance

| Aspect | #5 (Active) | #6 (Inactive) |
|---|---|---|
| **Project (IICS)** | `DW_SMP` ("Dataware Simplification") | `SRC_TO_SFDC` ⚠️ |
| **Transformations** | 2 (Source, Target) | **5** (Source, Lookup, Filter, Target-Update, Target-Delete) |
| **Site filter** | `hcas.attribute2 IN ('INT','IBC','SBG')` | `hcas.attribute2 = 'OTH'` |
| **Account_Status** | Derived: `DECODE(hca.status,'A','Active','I','Inactive')` | **Hardcoded literal `'Inactive'`** |
| **Healthcare data table** | `apps.xxtams_dhc_data_load` (Definitive Healthcare) | `apps.xxtams_max_account_info` (MAX market data) |
| **Hospital/IDN fields** | `network_name`/`parent_name`, `hq_phone`, `website`, `medicare_provider_number`, `hospital_ownership` | `relationship_idn1_name…idn5_name` (5-level IDN), `phone`, `account_url`, `account_fiscal_year_end` |
| **Territory join** | INNER | LEFT (`(+)` on `ra_territories`) |
| **SFDC operation** | `Upsert` on `External_ID__c` | **`Update`** (no create) |
| **`setFieldsToNull`** | `true` (NULL overwrites SFDC) | **`false`** (preserves existing SFDC values) |
| **SFDC fields updated** | 39 | **2** — `Id` (from lookup) + `ACCOUNT_STATUS` |
| **Existence check** | None (Upsert handles both) | **`lkp_Account` on `External_ID__c = CUST_ACCT_SITE_ID`, then `flt_SFDC_ID: NOT ISNULL(Id)`** — skip rows not already in SFDC |
| **Queue drain** | Post-SQL — two DELETEs after pipeline | **Target-side `Delete` writer** per-row on `APPS/XX_TAMS_TERRITORY_UPDATES` |

### Pipeline

```
src_Account_Inactive (Oracle QUERY)
  ├─▶ lkp_Account (SFDC Account lookup: External_ID__c = CUST_ACCT_SITE_ID → Id)
  │       ├─▶ flt_SFDC_ID (Filter: NOT ISNULL(Id))
  │       │       └─▶ tgt_Account (SFDC Update: Id, ACCOUNT_STATUS='Inactive')
  └────────────────────▶ tgt_DEL_XX_TAMS_TERRITORY_UPDATES (Oracle Delete: CUST_ACCT_SITE_ID)
```

The DELETE target sits **outside the filter** (parallel branch off the source), so the queue is drained for **every** matching source row — including rows where the SFDC account doesn't exist. Effectively: "if EBS marks it OTH, clear the queue entry regardless of whether SFDC actually has the account."

### What it actually changes in SFDC

**Only one Account field gets touched: `Account_Status` is set to `'Inactive'`.** Everything else (name, addresses, classifications, dates, etc.) is selected from Oracle but unused — the source query is over-broad for the work it does (likely a copy-paste from the Active sibling mapping and never trimmed). For Fabric we can dramatically simplify the SELECT.

The actual `__c` target field on SFDC Account for the inactive status — `Account_Status_c` or similar — is referenced by `##ID=235` in the field mapping (not by name in the export). To be confirmed in the SFDC connector metadata.

### Source SQL — same shape as #5, narrower-purpose

Same 9-table join (`hz_*`, `ra_territories`, `ar_lookups`) + bill-to subquery, with two key differences:
- `attribute2='OTH'` (single value) instead of `IN ('INT','IBC','SBG')`
- `ra_territories` outer-joined (`territory_id(+)`) — allows OTH sites with no territory assignment to flow through
- Custom DHC table replaced with `apps.xxtams_max_account_info MAX` (different healthcare reference data: 5-level IDN relationship chain)
- Hardcoded `'Inactive' AS Account_Status` literal — no need for DECODE

Same queue gate at the end:
```sql
AND ((ter.segment4||'-'||segment3 IN (SELECT DISTINCT territory_id FROM apps.xx_tams_territory_updates))
  OR (hcas.cust_acct_site_id IN (SELECT cust_acct_site_id FROM xxtams.XX_TAMS_TERRITORY_UPDATES)))
```

Same **PL/SQL call** `apps.XXTAMS_SFDC_UTIL_PKG.XXTAMS_SFDC_ACCOUNT_GPO(...)` — currently selected but **its output goes nowhere** (`GPO_AFFILIATIONS` is not in the 2-field target map). Wasted compute.

### Recommended Fabric design

Same architectural template as #5 (queue-driven polling pipeline) but **much simpler**:

```
ADF / Fabric Data Factory pipeline (5-min tumbling-window)
  │
  ├─(1)─▶ Script activity (Oracle):
  │      Run the SELECT to get list of CUST_ACCT_SITE_IDs to process
  │      → land in Lakehouse staging delta table
  │
  ├─(2)─▶ Notebook / Function:
  │      For each row, SFDC REST query "Account WHERE External_ID__c = :siteId"
  │      → if found: PATCH Account SET Account_Status='Inactive'
  │      → capture success set
  │
  └─(3)─▶ Script activity (Oracle):
         DELETE FROM apps.XX_TAMS_TERRITORY_UPDATES
         WHERE CUST_ACCT_SITE_ID IN (list of source-processed IDs)
```

**Simplifications we should make in the Fabric redesign (validate with Canon):**

1. **Trim the SELECT to just `CUST_ACCT_SITE_ID`** — that's the only column the work needs. Cuts query cost dramatically. (Current SELECT pulls ~46 columns of which 1 is used.)
2. **Drop the GPO PL/SQL call** — its output is never used. Saves Oracle CPU.
3. **Combine the two queue-DELETE targets** — `#6` already does it cleaner than `#5`, but we can drop the territory-id-based gate from the source SELECT and rely on the simpler `cust_acct_site_id` queue join.
4. **Same idempotency / at-least-once delivery** posture as #5 (SOW §4.2 / SC-19).
5. **Operationally combine #5 + #6 into one ADF master pipeline** — both poll the same queue table on the same cadence; they should be one orchestration with two branches (active sites → upsert flow, OTH sites → mark-inactive flow). Reduces 2× polling cost.

### SOW pairing — natural Simple+Medium candidate set

SOW §4.3 / SC-21 contracts FabricShift live conversion of **2 real Canon IDMC mappings — 1 Simple + 1 Medium.** Given what we now know:

- **Simple: this mapping (#6).** Only 2 fields updated, 1 lookup, 1 filter, 1 row-pattern. The structural transformations count is higher than #5 but each is trivially small — and the Oracle Delete writer maps cleanly to a Fabric `Script` activity. Should auto-convert at the high end of the 70–90 % FabricShift range.
- **Medium: #5.** 39-field upsert, complex 5 718-char SELECT, PL/SQL function call, two distinct Post-SQL DELETEs. Demonstrates the engineer-review tier of the accelerator's range.

Either way, the live demo (SOW §9 Week 4 / D-11) needs both to come up reconciled against original IDMC output (SC-22), which is feasible because both endpoints (Oracle queue + SFDC Account) are observable.

### Open questions / risks

| Ref | Question / Risk | For |
|---|---|---|
| Q-6.1 | **Project / folder mismatch.** Excel inventory says project `INFA_INTEGRATIONS`. Export package places the mapping in **`SRC_TO_SFDC`** (different from #5's `DW_SMP`). Confirm the production project location for both mappings — affects the Fabric workspace layout. | Canon Integration Lead |
| Q-6.2 | **Mapping Task `MT_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC` not in the export package** — same gap as #5 (Q-5.3). Need MT export to see schedule + parameter file. | Canon Integration Lead |
| Q-6.3 | Lookup `lkp_Account` is `Optional: true` and `Lookup caching enabled: true` — caches the SFDC Account result set keyed by `External_ID__c` once per run. For frequent runs, cache rebuild cost is low. Confirm acceptable in Fabric (we'll likely do live REST query per row instead, since caching the whole Account object is wasteful for a 2-field update). | Canon Salesforce Admin / Architect |
| Q-6.4 | Source SELECT pulls ~46 columns but only `CUST_ACCT_SITE_ID` ends up driving the work (after `Account_Status='Inactive'` literal). **Confirm intent**: keep the wide SELECT for parity / observability, or trim aggressively in the Fabric redesign? | Canon Dev |
| Q-6.5 | GPO PL/SQL call `apps.XXTAMS_SFDC_UTIL_PKG.XXTAMS_SFDC_ACCOUNT_GPO(...)` is selected but its output is **never propagated** to the target. Dead code — confirm we can drop it from the Fabric SELECT. | Canon Dev |
| Q-6.6 | `tgt_Account` field-mapping target `##ID=235` resolves to the SFDC field that holds the status. Likely a custom field (`Account_Status_c` or similar — NOT the standard `IsActive` since that's Boolean). **Confirm exact target field name** and that it's an updateable custom field. | Canon Salesforce Admin |
| Q-6.7 | **Queue-drain semantics differ from #5.** #6's Delete writer runs on EVERY source row (parallel branch, outside the filter) — so the queue is drained even for rows where SFDC update was skipped (because the SFDC account didn't exist). Today, that's the explicit design. Confirm: should the Fabric version preserve this, or only drain when SFDC update succeeds (more defensive)? | Canon Architect |
| Q-6.8 | The `'Inactive'` literal lives in the source SELECT. If Canon wants to handle reactivation too, they'd presumably need a third mapping or to parameterise the status value. Confirm the full state-transition matrix isn't broader than active/inactive — e.g. "Pending Review", "Suspended". | Canon Dev / Salesforce Admin |
| Q-6.9 | Territory join uses `(+)` (LEFT) — OTH sites without a territory still flow through. Confirm acceptable; some downstream SFDC reports may filter on territory and miss these. | Canon Finance / Dev |
| Q-6.10 | `Forward Rejected Rows = true` on both targets. If the Oracle Delete fails (e.g. queue entry already cleared), the row goes to a reject file — but the SFDC update already succeeded. Today this creates an inconsistency tolerated by manual ops. Worth tightening in Fabric. | Canon Architect |
| Q-6.11 | Two reference tables in the joint corpus — `apps.xxtams_dhc_data_load` (used by #5) and `apps.xxtams_max_account_info` (used by #6). Confirm both are still in production, their refresh process, and whether they need to be migrated as part of the 600+-job programme. | Canon Dev |
| Q-6.12 | Recommend combining #5 + #6 into one ADF master pipeline with two branches (active upsert + inactive update) — they poll the same queue table at the same cadence. Confirm Canon is open to this consolidation, or prefers strict 1:1 mapping migration. | Canon Architect |

---

## Coverage summary — all 6 source artifacts analysed

| # | Type | Folder / Project | Mapping | Pattern | Classification |
|---|---|---|---|---|---|
| 1 | PowerCenter XML | `TAMS_Custom_Loads_old` | `Custom_Extract_XX_OIC_RVP_DB_QLIK_V` | Single-hop view → DW table, full refresh | **Simple** |
| 2 | PowerCenter XML | `Custom_TEST` | `Custom_SDE_ECBillingCamera` + `Custom_SIL_ECBillingCamera` | SDE→SIL with SQL Override (9 EBS objects) + OBIA-DW lookup | **Medium–Complex** |
| 3 | PowerCenter XML | `Custom_SDE_ORAR1211_TAMS` | `TAMS_SDE_ORA_CUSTATTRFact` | OBIA SDE pattern, 2 EBS lookups, `INTEGRATION_ID` derivation, 6-hour refresh | **Medium** |
| 4 | PowerCenter XML | `TAMS_Custom_Loads` | `Custom_SDE_FS_SALES_BACKLOG_LINES` + `Custom_SIL_F_SALES_BACKLOG_LINES` | SDE+SIL with PL/SQL package fns, 14 OBIA-dim lookups, ONDEMAND | **Complex** |
| 5 | IDMC `DTEMPLATE` | `DW_SMP` / `INFA_INTEGRATIONS` | `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC` | Queue-driven 5-min EBS→SFDC upsert; 39 fields | **Medium** |
| 6 | IDMC `DTEMPLATE` | `SRC_TO_SFDC` / `INFA_INTEGRATIONS` | `M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC` | Queue-driven deactivation; lookup-filter-update; 2 fields | **Simple** |

### Top patterns to industrialise for the 600+-job estate (FabricShift)

1. **EBS-attribute-flexfield decoding** — `ATTRIBUTE2/3/4/9/14`, etc. — recurs across nearly every mapping. Canon will need a flex-field metadata catalog so FabricShift can name them.
2. **OBIA `INTEGRATION_ID = SITE_ID~ACCOUNT_NUMBER` (or `HEADER_ID~LINE_ID`) composite keys** — standard pattern. FabricShift can templatise.
3. **`SESSSTARTTIME` → load timestamps `W_INSERT_DT`/`W_UPDATE_DT`** — uniform OBIA pattern; replaceable with pipeline-trigger-time.
4. **OBIA conformed-dim lookups (`W_*_D` tables)** — the biggest architectural decision for the migration. Must choose between (A) inline-replace with direct EBS joins, (B) pre-migrate the OBIA dim layer, or (C) cross-database read from Oracle DW. The choice affects every job's migration order.
5. **PL/SQL package functions** — at least 3 in this sample (`xxtams_booking_download_pkg.first_part_shipped_date`, `.get_incl_in_booking_flag`, `XXTAMS_SFDC_UTIL_PKG.XXTAMS_SFDC_ACCOUNT_GPO`). Canon must provide source; we re-implement in T-SQL or keep on Oracle.
6. **OBIA SDE→SIL truncate-insert with `DD_INSERT` Update Strategy stubs** — net behaviour is full-refresh; no MERGE needed in Fabric.
7. **Queue-driven near-real-time sync** (IDMC pattern) — generalise to a Fabric ADF template with 3 stages (poll → process → drain).

---

*End of file analysis. 72 open questions captured across all 6 mappings (Q-1.* through Q-6.*) — these form the discovery checklist for Week 1 of the SOW.*

