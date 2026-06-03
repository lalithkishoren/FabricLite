# Statement of Work
## Microsoft Fabric — Informatica Modernisation POC
### Canon Medical Systems USA × Sutherland Global Services

| Attribute | Detail |
|---|---|
| **Client** | Canon Medical Systems USA (CMSU) |
| **Prepared By** | Sutherland Global Services — Data Engineering & Analytics Practice |
| **Version** | **3.2** |
| **Date** | May 2026 |
| **Classification** | Confidential |

---

## Contents

1. [Executive Summary](#1-executive-summary)
2. [Key Open Questions for Canon](#2-key-open-questions-for-canon)
3. [Current Environment](#3-current-environment)
4. [POC Scope](#4-poc-scope)
5. [Out of Scope](#5-out-of-scope)
6. [Assumptions](#6-assumptions)
7. [Success Criteria](#7-success-criteria)
8. [Solution Architecture](#8-solution-architecture)
9. [5-Week Activity Plan](#9-5-week-activity-plan)
10. [Deliverables](#10-deliverables)
11. [Team & Responsibilities](#11-team--responsibilities)
12. [CMSU Dependencies](#12-cmsu-dependencies)
13. [Risks](#13-risks)
14. [Commercials & Change Control](#14-commercials--change-control)
15. [Post-POC Programme Vision](#15-post-poc-programme-vision)
16. [Appendix A — Sutherland Accelerator Suite](#appendix-a--sutherland-accelerator-suite)
17. [Appendix B — Mapping Inventory Reference](#appendix-b--mapping-inventory-reference)

---

## 1. Executive Summary

Canon Medical Systems USA (CMSU) operates a 600+-job Informatica estate — PowerCenter on-prem (OBIA-style SDE/SIL loads from Oracle EBS) plus IDMC cloud (queue-driven near-real-time Oracle ↔ Salesforce integrations). The strategic objective is to **modernise the estate onto Microsoft Fabric** and retire Informatica, eliminating its licence, maintenance, and runtime cost — without disrupting the Oracle DW schema that downstream consumers depend on.

This **5-week Proof of Concept** migrates **6 representative Informatica jobs** end-to-end to Fabric (4 PowerCenter + 2 IDMC) with row + checksum reconciliation against current outputs. The work is driven by **Sutherland's Accelerator Suite (Appendix A)** — Sutherland IP that automates inventory, conversion, documentation, reconciliation, and wave planning across the migration lifecycle. **The measured automation rate against Canon's real assets is published as a POC deliverable** (D-13).

The POC also produces the two artefacts Canon needs to commit the post-POC programme:

- **D-08 — Migration Wave Plan** for the remaining 594+ jobs (sequenced waves, effort, cost, Informatica retirement target date).
- **D-09 — Licence Savings Model** (current Informatica + Oracle DW run-rate vs target Fabric run-rate, break-even, 3-year NPV).

---

## 2. Key Open Questions for Canon

Eight items materially shape this SOW. Resolution by end of Week 0 is requested; defaults are documented in Section 6.

| # | Question | Default if unanswered |
|---|---|---|
| **Q-01** | **OBIA conformed-dim strategy for `W_*_D` lookups** (used by mappings #2 and #4) — (A) inline-replace with direct EBS joins, (B) pre-migrate the OBIA dim layer to Fabric, or (C) cross-DB read from Oracle DW for the POC? | **(C) cross-DB read** for POC; production recommendation in D-07 |
| **Q-02** | **Are the 6 mappings final?** Sutherland can substitute one to widen pattern coverage (e.g. a Sequence-Generator-heavy mapping or a real-time SFDC CDC flow) if Canon agrees by end of Week 1. | 6 mappings as listed in §4.1 |
| **Q-03** | **PL/SQL package source code** for `apps.xxtams_booking_download_pkg` and `apps.XXTAMS_SFDC_UTIL_PKG` — provided? If not, Sutherland calls the functions on Oracle (no rewrite for POC). | Functions stay on Oracle; called in-place |
| **Q-04** | **IDMC Mapping Task (`MT_*`) exports** for mappings #5 and #6 — needed for schedule/parameter file confirmation. | Assume current 5-minute polling cadence |
| **Q-05** | **Surrogate-key continuity** — preserve existing Oracle DW sequence values, or fresh `IDENTITY` allocation acceptable for POC outputs? | Fresh `IDENTITY` for POC; continuity strategy locked for programme |
| **Q-06** | **Full IDMC export under NDA** — required by Week 0 for the estate-wide assessment (D-04). | D-04 reduced to a sample-based estimate with confidence interval |
| **Q-07** | **Current Informatica + Oracle DW annual run-rate** (licence + maintenance + infra) — Canon Procurement to share by Week 4 for D-09. | D-09 delivered with industry-benchmark ranges; Canon actuals finalised post-POC |
| **Q-08** | **Production EBS connection alias** — confirm `PROJ4` per the XML metadata, with credentials available by Week 0. | Provisioning is blocked until confirmed |

Section 6 contains additional working assumptions on architecture, methodology, and commercials. All are open to red-line and move through change control (§14).

---

## 3. Current Environment

| System | Role |
|---|---|
| **Oracle EBS R12.1.1** (on-prem) | Core ERP — source for all 6 POC mappings; 9+ schemas referenced (`apps`, `AR`, `ONT`, `INV`, `GL`, `PO`, custom `XX*`) |
| **Oracle Data Warehouse** (on-prem) | OBIA-pattern conformed DW (`WC_*`, `W_*_D`, `F_*`) — target for the 4 PowerCenter jobs and source for OBIA dim lookups |
| **Informatica PowerCenter** (on-prem, repo `PCRS_DEV`) | Batch ETL — estimated ~400–450 jobs of 600+ total; OBIA SDE/SIL patterns; heavy EBS attribute-flexfield + PL/SQL usage |
| **Informatica IDMC** (cloud, agent group `INFAGTWD01`) | Near-real-time Oracle ↔ Salesforce — estimated ~150–200 jobs; queue-driven 5-min polling (not true streaming) |
| **Salesforce CRM** | Account / Opportunity master — target for IDMC mappings, uses `External_ID__c` as upsert key |
| **Custom PL/SQL packages** | At least 3 identified in the sample (booking dates, SFDC GPO derivation) |

**Total estate: 600+ Informatica jobs.** Full tier-classified inventory delivered as D-04 in Week 2.

---

## 4. POC Scope

### 4.1 The 6 POC Mappings

Per the customer-supplied `Informatica Identified Workflow.xlsx`. Full per-mapping analysis (every transformation, SQL Override, PL/SQL call, field map) is in [Fabric_POC_Findings.md](Fabric_POC_Findings.md).

| # | Type | Mapping | Source → Target | Complexity |
|---|---|---|---|---|
| 1 | PowerCenter | `Custom_Extract_XX_OIC_RVP_DB_QLIK_V` | Oracle view → `WC_XX_OIC_RVP_DB_QLIK_V` | Simple |
| 2 | PowerCenter (SDE+SIL) | `Custom_SDE_ECBillingCamera` + `Custom_SIL_ECBillingCamera` | EBS 9-table join → `WC_ECBILLING_DS` → `WC_ECBILLING_D` | Medium–Complex |
| 3 | PowerCenter | `TAMS_SDE_ORA_CUSTATTRFact` | `TAMS_QV_CUST_INFO` + 2 EBS lookups → `WC_CUSTATTR_FS` | Medium |
| 4 | PowerCenter (SDE+SIL) | `Custom_SDE_FS_SALES_BACKLOG_LINES` + `Custom_SIL_F_SALES_BACKLOG_LINES` | EBS 11-table + PL/SQL fns → `FS_*` → `F_SALES_BACKLOG_LINES` (127 cols) | **Complex** |
| 5 | IDMC | `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC` | EBS queue-driven sync → SFDC Account upsert (39 fields) | Medium |
| 6 | IDMC | `M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC` | EBS deactivation queue → SFDC Account update (2 fields) | Simple |

### 4.2 Track 1 — PowerCenter Migration (4 jobs)

- **Bronze:** Lakehouse Delta landings for all required Oracle EBS source tables/views — generated by FabricShift Convert.
- **Gold:** Fabric Warehouse tables preserving Oracle DW DDL column-for-column (`NUMBER(p,s)` → `DECIMAL(p,s)`, `VARCHAR2` → `VARCHAR`, `DATE` → `DATETIME2`).
- **Transforms:** T-SQL stored procedures invoked by Azure Data Factory pipelines. SQL Overrides ported faithfully (Oracle `(+)` → ANSI, `DECODE`/`NVL`/`LISTAGG` translated).
- **PL/SQL packages:** stay on Oracle for POC; invoked via the source SELECT.
- **OBIA dim lookups:** cross-DB read from Oracle DW for the POC (per Q-01 default).
- **Reconciliation:** 100% row count + column-level checksum match against current Oracle DW output on a 24-month sample, plus 10-row business sample per mapping signed off by Canon SME.

### 4.3 Track 2 — IDMC Migration (2 jobs)

- **Pattern:** ADF tumbling-window trigger (5-min) polls the EBS queue table `apps.XX_TAMS_TERRITORY_UPDATES`.
- **Stages:** (1) Oracle Script activity executes source SELECT and stages delta-set in Lakehouse; (2) Azure Function performs Salesforce REST upsert (#5) or update (#6) on `External_ID__c`; (3) Oracle Script activity deletes drained queue entries, **scoped to rows that succeeded** the SFDC operation (improvement over current at-most-once semantics).
- **Idempotency** guaranteed by natural SFDC upsert on `External_ID__c`. Full payload + outcome captured to OneLake audit table.
- **Reconciliation:** 7-day parallel-run with current IDMC at 100% record match; P95 latency < 5 min; zero-duplicate replay test.

### 4.4 Track 3 — Accelerator Suite Demonstration

Sutherland's Accelerator Suite (Appendix A) drives the POC build, validation, documentation, and planning. **All six modules are demonstrated against Canon's real assets** during the POC; the measured automation rate per module and aggregated across the lifecycle is published as **D-13** in Week 5.

Key live moment: Week 5 demo includes a side-by-side **live conversion** of two mappings (Simple #6 + Medium #5) using FabricShift Convert, with reconciliation evidence visible and engineer residual annotated.

### 4.5 Track 4 — Estate-Wide Assessment

FabricShift Inventory parses Canon's full IDMC export (provided under NDA in Week 0) and produces **D-04** in Week 2: job inventory, per-job complexity classification, automation-rate forecast, dependency graph, total programme effort estimate.

### 4.6 Track 5 — Programme Artefacts

- **D-08 — Migration Wave Plan** for the remaining 594+ jobs: sequenced waves, effort, cost, headcount, Informatica retirement target date.
- **D-09 — Licence Savings Model:** current vs target run-rate, break-even, 3-year NPV.

---

## 5. Out of Scope

| # | Excluded | Rationale |
|---|---|---|
| OS-01 | Migration of any jobs beyond the 6 in the sample | Remaining 594+ are post-POC programme scope |
| OS-02 | Re-implementation of PL/SQL packages in T-SQL | Stays on Oracle for POC; ported per-package in programme |
| OS-03 | Pre-migration of OBIA conformed-dim layer (`W_*_D`) | POC uses cross-DB read; production strategy in D-07 |
| OS-04 | Power BI, Copilot, Salesforce-embedded BI, write-back, self-service | Out by Canon decision; separable workstream post-POC |
| OS-05 | EBS / Oracle DW schema changes | Read-only |
| OS-06 | True real-time streaming (Eventstream / SFDC CDC / Platform Events) | Current IDMC pattern is queue-driven polling; streaming is post-POC option in D-07 |
| OS-07 | Decommissioning of any production Informatica jobs | POC runs in parallel; nothing shut down |
| OS-08 | DR, backup, security hardening, SSO integration beyond POC users | Post-POC programme |
| OS-09 | End-user training | Engineer KT included (SC-23 optional) |
| OS-10 | Non-Oracle source migration beyond what is exposed in the 6 samples | Discovered and scoped in D-04 |

---

## 6. Assumptions

Each is open to Canon red-line; changes move through §14 change control. Section 2 captures the open questions; this section captures Sutherland's working assumptions for everything else.

### Architecture

| # | Assumption |
|---|---|
| A-01 | **Gold layer = Fabric Warehouse** (Synapse-style T-SQL tables). **Bronze = Lakehouse Delta**. |
| A-02 | **Orchestrator = Azure Data Factory** (broader Oracle connector maturity, hybrid runtime, parameterised triggers). T-SQL stored procs run inside Warehouse. Fabric Data Factory used for in-Fabric-only flows. |
| A-03 | **Oracle connectivity = SHIR** (self-hosted IR) for POC. Fabric Mirroring for Oracle desk-evaluated as production recommendation in D-07. |
| A-04 | **Salesforce connectivity** = Fabric SFDC connector / REST (matching current IDMC behaviour). Bulk API 2.0 documented as post-POC optimisation. |
| A-05 | **Fabric capacity** = F16 minimum (no Copilot/Direct Lake requirement). F8 acceptable if confirmed in Week 0. |
| A-06 | **One Fabric workspace** for POC (Dev). Multi-environment + Git/CI/CD recommended in D-07. |

### Methodology

| # | Assumption |
|---|---|
| A-07 | **Schemas preserved exactly** — Oracle DDL → T-SQL types 1:1. |
| A-08 | **Business logic preserved exactly** for POC outputs. Opportunistic modernisations flagged but not applied without Canon sign-off. |
| A-09 | **Reconciliation bar** = 100% row count + column checksum match over a 24-month PowerCenter sample / 7-day IDMC parallel-run. Tolerance: load-audit timestamps and accelerator-introduced surrogate keys (per Q-05). |
| A-10 | **Custom Oracle views, reference tables, and PL/SQL packages** stay on Oracle for POC; Sutherland reads from them unchanged. |

### Operational

| # | Assumption |
|---|---|
| A-11 | **POC runs in parallel with current Informatica.** No production cutover, no Informatica jobs disabled. |
| A-12 | **Environment provisioning by end of Week 0** (Fabric capacity, Azure resources, SHIR, credentials, AAD group, full IDMC export). |
| A-13 | **EBS access:** read-only JDBC over VPN/ExpressRoute. Sutherland writes only to the EBS queue table (DELETE) — matching current IDMC behaviour. |
| A-14 | **Custom reference tables** (`apps.XX_TAMS_TERRITORY_UPDATES`, `apps.xxtams_dhc_data_load`, `apps.xxtams_max_account_info`, `xx_aso_opptrak_opportunities`) remain on Oracle. Their own loaders are out of scope. |

### Commercial

| # | Assumption |
|---|---|
| A-15 | **Fixed-price** for in-scope deliverables. |
| A-16 | **5-week duration**; 2 on-site visits (Week 1 kick-off, Week 5 demo). |
| A-17 | **Generated Fabric artefacts are Canon IP** with a perpetual licence. The Accelerator Suite remains Sutherland IP; Canon's licence to its outputs is perpetual. |

---

## 7. Success Criteria

Every Must-Have criterion has a defined measurement method. No criterion is opinion-based.

### Track 1 — PowerCenter Migration

| ID | Criterion | Measurement |
|---|---|---|
| SC-01 | All 6 target tables built in Fabric Warehouse with DDL matching Oracle DW column-for-column | DDL diff = empty |
| SC-02 | Row counts match current Oracle DW per mapping, 24-month sample | Variance = 0% |
| SC-03 | Column-level checksums match per numeric / string column | Variance ≤ 0.0% for measures, exact for keys / dims |
| SC-04 | Canon Finance SME validates 10 random business rows per mapping | Sign-off form per mapping |
| SC-05 | Each PowerCenter pipeline schedulable in ADF on matching cadence | Live run in Week 5 demo |

### Track 2 — IDMC Migration

| ID | Criterion | Measurement |
|---|---|---|
| SC-06 | 7-day parallel-run reconciliation against current IDMC | 100% match, audit table evidence |
| SC-07 | Idempotency: duplicate event replay produces zero duplicate SFDC records | Replay test of 10 events |
| SC-08 | End-to-end latency P95 < 5 min | Latency report on 20 transactions |
| SC-09 | Queue-drain integrity: 100% of successes drained, 0% of failures drained | Audit table cross-check |

### Track 3 — Accelerator Suite

| ID | Criterion | Measurement |
|---|---|---|
| SC-10 | Accelerator Suite live-converts mappings #5 + #6 end-to-end on stage; generated artefacts deploy to workspace | Live demo + conversion log |
| SC-11 | Generated pipelines reconcile against original IDMC output | FabricShift Recon report shown live |
| SC-12 | **Measured automation rate published** — per module and aggregated across the lifecycle, against Canon's real assets | D-13 delivered Week 5 |
| SC-13 | Engineer residual visible — Canon SMEs see exactly which transformations needed manual work | Annotated walkthrough |
| SC-14 | Per-mapping technical specifications + column lineage generated for all 6 mappings | D-05 reviewed and accepted |

### Track 4 — Estate Assessment

| ID | Criterion | Measurement |
|---|---|---|
| SC-15 | Full IDMC estate classified by complexity tier | D-04 accepted by Canon IT lead |
| SC-16 | Per-tier programme effort forecast (with and without accelerator) | Numbers calibrated against the 6 POC mappings |

### Track 5 — Programme Artefacts

| ID | Criterion | Measurement |
|---|---|---|
| SC-17 | Migration Wave Plan delivered (waves, effort, cost, headcount, retirement date) | D-08 approved by Canon Steering Committee |
| SC-18 | Licence Savings Model delivered (current vs target run-rate, NPV) | D-09 reviewed by Canon Procurement + CFO delegate |

### Cross-Cutting

| ID | Criterion | Measurement |
|---|---|---|
| SC-19 | All 6 pipelines pass live end-to-end runs in Week 5 demo | Attendance + sign-off |
| SC-20 | Solution Architecture Document (D-07) approved | Sign-off |
| SC-21 | Full code repo handed over (Warehouse DDL, ADF JSON, T-SQL procs, Function code) | Repo handover record |

### Should-Have

| ID | Criterion |
|---|---|
| SC-22 | Canon engineer pair-builds a 7th mapping live in Week 5 (skills transfer) |
| SC-23 | Canon IT lead confirms architecture is implementable by Canon engineers post-POC |
| SC-24 | Canon-owned Git repo with CI/CD scaffold |

---

## 8. Solution Architecture

![Solution Architecture](Solution_Architecture_Diagram.svg)

*Source: [Solution_Architecture_Diagram.svg](Solution_Architecture_Diagram.svg). PNG version available on request — SVG renders in browsers, VS Code (with SVG Preview extension), PowerPoint, and Word.*

**Key design decisions:**

- **ADF for orchestration** (Oracle connector maturity, hybrid runtime, parameterised triggers).
- **Fabric Warehouse for Gold** — T-SQL `MERGE`, exact Oracle-DDL parity, per-table security; matches the OBIA pattern Canon's estate relies on.
- **Lakehouse for Bronze** — raw EBS source landings + 7-day OneLake audit table for queue events.
- **SHIR for Oracle source** during POC; Mirroring evaluated for production.
- **Cross-DB read of OBIA dims** for POC; production strategy in D-07 (per Q-01).
- **Schedule mirrors current Informatica cadence** — daily / 6-hourly / on-demand / 5-min polling.
- **Accelerator Suite runs in Sutherland tenancy**; outputs deployed into Canon's workspace. Canon retains full visibility and IP rights to outputs.

---

## 9. 5-Week Activity Plan

### Week 0 — Pre-POC Setup
Fabric capacity, Azure resources, SHIR VM, Oracle/SFDC credentials, AAD POC group, full IDMC export under NDA, custom view DDL, PL/SQL package source.

### Week 1 — Discovery, Foundation, Inventory
On-site kick-off (3 days). Workspace provisioned. **Mapping #1 built end-to-end** via FabricShift Convert + engineer review. **FabricShift Inventory** ingests full IDMC export. **FabricShift Recon** harness live from day 1. Q-01 to Q-08 closure session.

### Week 2 — Core Migration + Assessment Delivery
**Mappings #2 + #3** built. **Mapping #6 (IDMC)** built as reference for Week 4 demo. ADF master pipeline with 5-min trigger live. **D-04 delivered.** **FabricShift AutoDoc** generates specs for #1–3. Procurement interview for D-09.

### Week 3 — Complex Migration + Mid-POC Checkpoint
**Mapping #4** (Complex tier) built. **Mapping #5** built. AutoDoc completes for #4–6. Wave plan refined. **Mid-POC Checkpoint** (remote, half-day) with Canon IT + Steering.

### Week 4 — Accelerator Live Conversion + Savings Model
**FabricShift Convert live-converts mappings #6 and #5** with engineer residual annotated. All 6 mappings rerun against full 24-month / 7-day windows. **D-09 + D-07 drafted.**

### Week 5 — Final Demo, Documentation, Handover
Reconciliations frozen. **Final Demo (full day, on-site)** — all 6 mappings run live, Accelerator Suite conversions side-by-side, wave plan + savings model walked through with Canon CFO delegate. **Code repo handover + KT session.** Optional Canon-engineer pair-build of a 7th mapping (SC-22).

---

## 10. Deliverables

| # | Deliverable | Week |
|---|---|---|
| D-01 | Fabric workspace — Bronze (Lakehouse) + Gold (Warehouse) populated for all 6 mappings | W4 |
| D-02 | 6 ADF pipelines (4 batch + 2 queue-driven) with reconciliation evidence | W4 |
| D-03 | OneLake audit tables (IDMC queue events + PowerCenter run history) | W3 |
| D-04 | **IDMC Estate Assessment Report** (inventory, classification, automation forecast) | W2 |
| D-05 | Per-mapping technical specifications + column-level lineage (one per mapping) | W2–W4 |
| D-06 | Reconciliation evidence pack (continuous from FabricShift Recon) | W5 |
| D-07 | **Solution Architecture + Production Recommendations** (Mirroring, OBIA-dim strategy, CI/CD, multi-environment, security) | W5 |
| D-08 | **Migration Wave Plan** for 594+ remaining jobs | W5 |
| D-09 | **Licence Savings Model** (current vs target run-rate, NPV) | W5 |
| D-10 | Accelerator Suite live-conversion packages for mappings #5 + #6 | W4 |
| D-11 | Full code repo (Git) — DDL, ADF JSON, T-SQL procs, Function code, parameter files | W5 |
| D-12 | Open-questions closure log (against Q-01–Q-08 and the 72 per-mapping items) | W5 |
| D-13 | **Accelerator Suite Automation Report** — measured per-module and aggregated lifecycle automation against the 6 POC mappings, calibrated for extrapolation to the 600+-estate | W5 |

---

## 11. Team & Responsibilities

### Sutherland Team (offshore + 2 on-site visits)

| Role | Allocation |
|---|---|
| Solution Architect (Lead) | 70% × 5 wks |
| Data Engineer (Senior — PowerCenter / T-SQL) | 100% × 5 wks |
| Data Engineer (Senior — IDMC / Salesforce) | 100% × 5 wks |
| Accelerator Lead | 70% × W1–W4 |
| Migration Strategist / Programme Architect | 30% × 5 wks |
| Delivery Manager | 30% × 5 wks |

**Total: ~110 person-days.**

### Canon Team (requested)

| Role | Commitment |
|---|---|
| Technical POC Lead (IT) | 50% × 5 wks |
| EBS DBA | 25% × W1–W2 |
| OBIA Admin | 20% × W1, W3 |
| Salesforce Admin | 20% × W1, W2, W5 |
| Integration Lead (IDMC) | 30% × W1–W2, W4 |
| Finance / Business SME | 20% × W2–W5 |
| Procurement | 10% × W3–W4 |
| Steering Committee | Mid-POC + final demo |

### Critical Handoffs

| Activity | Sutherland | Canon IT | Canon Business |
|---|---|---|---|
| Fabric / Azure / SHIR / AAD provisioning | Guide | **Own** | — |
| Source system access | Consume | **Own** | — |
| All build | **Own** | Review | UAT |
| Q-01 decision (OBIA dim strategy) | Recommend | **Own** | Validate |
| Per-mapping reconciliation sign-off | Produce | — | **Validate** |
| Wave Plan + Savings Model | **Own** | Co-author | Approve |

---

## 12. CMSU Dependencies

### By end of Week 0

| # | Item | From |
|---|---|---|
| NW-01 | Fabric capacity (F16 or agreed) with Sutherland contributors | Canon IT |
| NW-02 | Azure resource group + Functions + Key Vault permissions | Canon Azure Admin |
| NW-03 | SHIR-ready Windows Server VM with outbound HTTPS | Canon IT |
| NW-04 | EBS production read-only credentials (Q-08) | Canon DBA |
| NW-05 | Oracle DW read-only credentials | Canon DBA |
| NW-06 | Salesforce sandbox + production credentials with Account perms | Canon SF Admin |
| NW-07 | Full IDMC project export under NDA (Q-06) | Canon Integration Lead |
| NW-08 | Custom Oracle view DDL | Canon DBA |
| NW-09 | PL/SQL package source (Q-03) | Canon DBA |
| NW-10 | Custom reference-table DDL | Canon DBA |
| NW-11 | Azure AD POC user group | Canon IT |
| NW-12 | Named Technical POC Lead | Canon IT Mgmt |

### During POC

| # | Item | When |
|---|---|---|
| NW-13 | IDMC Mapping Task exports (Q-04) | W1 |
| NW-14 | OBIA conformed-dim strategy decision (Q-01) | W1 |
| NW-15 | Surrogate-key continuity decision (Q-05) | W1 |
| NW-16 | Business sign-off contact per mapping | W1 |
| NW-17 | Current Informatica + Oracle DW run-rate (Q-07) | W3 |
| NW-18 | Steering Committee attendance — mid-POC and final demo | W3, W5 |
| NW-19 | Optional Canon engineer for pair-build (SC-22) | W5 |

---

## 13. Risks

| # | Risk | Prob | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | Access credentials delayed past Week 0 | Med | High | #1 blocker. Escalate; synthetic data fallback after W1 Day 3 (invalidates reconciliation SCs until real access) |
| R-02 | PL/SQL package source not provided | Med | High | Functions stay on Oracle; called in-place. Confirmed in Week 1 |
| R-03 | OBIA dim strategy decision delayed past Week 1 | Med | High | Default to cross-DB read; production recommendation in D-07 |
| R-04 | Reconciliation variance > 0% on Complex mapping (#2 or #4) | Med | Med | FabricShift Recon flags drift early; 1-week buffer in W3–W4 |
| R-05 | Procurement does not provide licence numbers by W4 | Med | Med | D-09 delivered with benchmark ranges; Canon actuals finalised post-POC |
| R-06 | Scope creep — Canon requests additional mapping | Med | High | Change control per §14; +1 week + ~25 PD per added mapping |
| R-07 | IDMC export incomplete (only POC mappings, not full estate) | Med | High | D-04 reduced to sample-based estimate with confidence interval |
| R-08 | Mid-tier accelerator conversion (#5) has higher residual than expected | Low | Med | Engineer pre-tunes in W3; demo positions accelerator with honest measured rate (D-13) |

---

## 14. Commercials & Change Control

### Effort

| Role | Person-Days |
|---|---|
| Solution Architect (Lead) | 17.5 |
| Data Engineer (PowerCenter / T-SQL) | 25 |
| Data Engineer (IDMC / Salesforce) | 25 |
| Accelerator Lead | 14 |
| Migration Strategist | 7.5 |
| Delivery Manager | 7.5 |
| Contingency (15%) | 13.5 |
| **Total** | **~110 PDs** |

### Commercial Model

**Fixed-price** for in-scope deliverables. Detailed pricing in the accompanying commercial proposal.

### Expenses

| Item | Basis |
|---|---|
| Travel (2 on-site visits) | At cost, pre-agreed |
| Azure resource costs (F16, SHIR VM, storage) | Canon account |
| Fabric F-SKU | Canon Microsoft agreement |

### Change Control

Any change to §4 scope, §7 success criteria, §6 assumptions, or §9 timeline requires a written change request. Sutherland assesses within 2 business days; Canon decides within 2 business days. Decision authority:

- < 5 PD → Delivery Manager + Canon Technical POC Lead.
- 5–15 PD or < 3-day shift → Account Executive + Canon IT Director.
- > 15 PD or ≥ 3-day shift or > 10% commercial → VP DEA + Canon IT Director / CIO.

---

## 15. Post-POC Programme Vision

Within 2 weeks of POC close: **post-POC programme SOW** for the full 594+-job migration; **production F-SKU sizing recommendation**; **formal licence-savings business case**; **Accelerator Suite industrialisation plan**.

### Indicative Programme Shape

| Wave | Scope | Indicative |
|---|---|---|
| Wave 0 — Foundations | OBIA dim layer migration, CI/CD, multi-environment, Canon-engineer accelerator enablement | 2–3 months |
| Wave 1 — Simple tier | ~150–200 Simple mappings via accelerator at high automation rate | 3–4 months |
| Wave 2 — Medium tier | ~250–300 Medium mappings (SDE+SIL, lookups, expressions) | 4–6 months |
| Wave 3 — Complex tier | ~100–150 Complex mappings (PL/SQL, mapplets, custom transforms) | 4–5 months |
| Wave 4 — Real-time + retirement | IDMC consolidated to ADF master flows; Informatica shutdown; Oracle DW retirement (where applicable) | 2–3 months |

Total programme: indicatively **15–21 months**, with Canon engineers embedded for skills-transfer. **Final numbers in D-08.**

### Canon's Go-Forward Decision

At end of Week 5, Canon will have: reconciled evidence that Fabric replaces both PowerCenter and IDMC at parity (SC-01–SC-09); measured accelerator automation rates against their real assets (D-13); estate assessment (D-04); wave plan (D-08); savings model (D-09); two live accelerator conversions (D-10). Sufficient to commit the programme.

---

## Appendix A — Sutherland Accelerator Suite

Sutherland's productised accelerator suite for migrating Informatica estates (PowerCenter + IDMC) to Microsoft Fabric. Each module addresses one phase of the migration lifecycle; the suite operates as Sutherland IP with outputs deployed into Canon's Fabric workspace.

| Module | Lifecycle Phase | Function |
|---|---|---|
| **FabricShift Inventory** | Assessment | Parses Informatica metadata (PowerCenter XML, IDMC DTEMPLATE), classifies mappings by complexity tier, builds dependency graph |
| **FabricShift Convert** | Build | Generates Fabric artefacts — Warehouse DDL, T-SQL stored procedures, ADF pipeline JSON, Azure Function scaffolds — from Informatica metadata. Translates SQL Override syntax, Update Strategy logic, expression transforms |
| **FabricShift Recon** | Validate | Continuous reconciliation — row count + column-level checksum + business-sample reports comparing Fabric output to current Informatica output. Dashboard surfaces drift and anomalies |
| **FabricShift AutoDoc** | Document | Generates per-mapping technical specifications, column-level lineage diagrams, and operational runbooks from Informatica metadata + generated Fabric artefacts |
| **FabricShift WavePlan** | Plan | Combines Inventory output with build telemetry to forecast effort, cost, headcount, and timeline for the remaining estate; generates dependency-aware wave sequencing |
| **FabricShift Assist** | Engineer residual | AI-assisted engineer workflow for the portion of work that doesn't auto-convert — SQL-translation suggestions, anti-pattern detection, performance-smell flags, business-rule clarification |

**Measured automation rate against Canon's real assets is published as D-13 at the end of the POC** — per module and aggregated across the lifecycle. Sutherland does not pre-publish percentages; the POC produces calibrated, defensible numbers for the 600+-job programme forecast.

### What the suite automates vs leaves to engineers

| Automated by suite | Engineer effort |
|---|---|
| Parse Informatica metadata, classify, generate DDL, translate common SQL Override constructs, wire ADF orchestration, generate field maps, deploy, reconcile, generate docs, forecast wave effort | Business-rule review / edge-case handling, PL/SQL package re-implementation (post-POC), performance tuning, production sign-off, Canon SME validation |

### Honest positioning

The suite handles the repetitive lifecycle work and surfaces the residual cleanly to senior engineers, augmented by AI-assisted review. The Week 5 demo shows the suite operating on Canon's real assets with reconciliation evidence and engineer-residual annotation visible.

---

## Appendix B — Mapping Inventory Reference

📄 **[Fabric_POC_Findings.md](Fabric_POC_Findings.md)** — per-mapping breakdown of all 6 mappings: every transformation, SQL Override, PL/SQL call, lookup table, field map, complexity classification, recommended Fabric design, and 72 catalogued discovery items (Q-1.* through Q-6.*) for Canon.

📄 **[Pre_SOW_Open_Questions.md](Pre_SOW_Open_Questions.md)** — internal scoping reference (questions resolved in this SOW's Section 2 and Section 6).

---

*End of Statement of Work — v3.2*
*Sutherland Global Services — Data Engineering & Analytics Practice*
*Prepared for Canon Medical Systems USA*

---

> **Version history:**
> - v1.0 — Initial draft
> - v2.0 — Tri-track Analytics + Integration + FabricShift
> - v2.1 — Scope-tightened for 6-week delivery
> - v3.0 — Refocused on Informatica modernisation
> - v3.1 — Accelerator Suite elevated; internal-only framing removed
> - **v3.2 (this version)** — Tightened to ~50% of prior length. Architecture diagram extracted as separate PNG (placeholder in §8). Automation percentages removed from the document body — measured rates published in D-13 at end of POC. Eight key questions surfaced to Section 2; remaining decisions stated as assumptions in Section 6.
