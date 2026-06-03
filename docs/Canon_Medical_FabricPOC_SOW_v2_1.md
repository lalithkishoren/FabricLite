# Statement of Work
## Microsoft Fabric — Proof of Concept (POC)
### Canon Medical Systems USA × Sutherland Global Services

| Attribute | Detail |
|---|---|
| **Client** | Canon Medical Systems USA (CMSU) |
| **Prepared By** | Sutherland Global Services — Data Engineering & Analytics Practice |
| **Version** | 2.1 — Scope-tightened for 6-week delivery |
| **Date** | April 2026 |
| **Classification** | Confidential |

---

## Contents

1. [Executive Summary](#1-executive-summary)
2. [Objectives & Success Criteria Mapping](#2-objectives--success-criteria-mapping)
3. [Current Environment](#3-current-environment)
4. [POC Scope](#4-poc-scope)
5. [Out of Scope](#5-out-of-scope)
6. [Assumptions](#6-assumptions)
7. [Success Criteria](#7-success-criteria)
8. [Solution Architecture](#8-solution-architecture)
9. [6-Week Activity Plan](#9-6-week-activity-plan)
10. [Deliverables](#10-deliverables)
11. [Team & Responsibilities](#11-team--responsibilities)
12. [CMSU Dependencies](#12-cmsu-dependencies)
13. [Risks](#13-risks)
14. [Commercials & Change Control](#14-commercials--change-control)
15. [Next Steps](#15-next-steps)
16. [Appendix A — FabricShift Accelerator](#appendix-a--fabricshift-accelerator)

---

## 1. Executive Summary

CMSU operates Oracle EBS as the system of record, Salesforce as the sales engagement platform, Informatica (OBIA + IDMC) as the integration and analytics layer, and Qlik for reporting. The current estate creates three pain points: stale analytics (12–24 hr lag), 5-minute integration latency between Salesforce and EBS, and multi-vendor licensing overhead.

Sutherland proposes a **6-week Proof of Concept** to demonstrate that Microsoft Fabric can replace OBIA ETL, IDMC integration, and Qlik reporting as a single governed cloud platform — while delivering embedded analytics in Salesforce, write-back, self-service, and AI-assisted authoring.

**Three-track structure:**

| Track | Outcome | Duration |
|---|---|---|
| **1. AnalyticsShift** | EBS → Medallion on OneLake → 3 Power BI dashboards with Copilot, Salesforce-embedded delivery, write-back, self-service | Weeks 1–5 |
| **2. IntegrationShift** | 3 near-real-time Salesforce ↔ EBS flows via Fabric Eventstream with idempotent write-back | Weeks 2–5 |
| **3. FabricShift** | IDMC estate assessment + **live automated conversion of 2 Canon mappings** using Sutherland's FabricShift accelerator | Weeks 1–4 |

### Indicative Licensing Economics (to be validated in D-18)

```
ANNUALISED PLATFORM RUN-RATE — INDICATIVE

Current (OBIA + Informatica + IDMC + Qlik)
████████████████████████████████████████  ~$X.Xm/yr

Future (Fabric F64 + Power BI Premium)
██████████████████                        ~40–60% lower
```

*Ranges are Sutherland DEA practice benchmarks for comparable platform consolidations. CMSU's actual savings will be modelled against current contract values in D-18.*

### Why This POC Wins

1. **Live IDMC conversion, not slideware** — FabricShift converts 2 real Canon mappings end-to-end with validated output reconciliation
2. **Embedded Canon UX** — Power BI inside Salesforce for sales reps; forecast-commit write-back
3. **Self-service from Day 1** — Certified semantic model + Copilot + a Canon user builds a report live in Week 6
4. **Production-minded** — Idempotency, observability, Oracle Mirroring evaluation built in, not deferred

### What's Realistic in 6 Weeks

This SOW is scoped for what a 7-person offshore team (+ 3 on-site visits) can deliver in 6 calendar weeks. Ambitions beyond this scope — full OBIA migration, the remaining IDMC estate, DR/SSO hardening, training rollout — are explicitly deferred to the post-POC programme (Section 15).

---

## 2. Objectives & Success Criteria Mapping

The table below maps Canon's POC requirements directly to this SOW's scope. Every Canon requirement has an assigned success criterion; nothing is dropped, nothing is silently reinterpreted.

| Canon Requirement (verbatim) | This SOW |
|---|---|
| Validate Microsoft Fabric as a unified analytics and data engineering platform | All 3 tracks |
| Ingestion, transformation, harmonization using Warehouse | Section 4.1 — Medallion on OneLake |
| Integrate Salesforce ↔ EBS both ways | Section 4.2 — INT-01/02/03 |
| Semantic model and interactive Power BI dashboard | Section 4.1 — 3 dashboards on Direct Lake certified model |
| Test Live connection to Power BI | Section 4.1 — Direct Lake primary + DirectQuery decision memo |
| Evaluate Copilot and AI capabilities | Section 4.1 — NL Q&A, report auto-authoring (assist mode), AI Skill |
| Evaluate automated migration of ETL mappings from Informatica to Fabric | Section 4.3 — Live FabricShift conversion on 2 real mappings |
| Drill-through, data alerts, scheduled distribution | Section 4.1 |
| Embed BI dashboard within Salesforce | Section 4.1 — LWC on Opportunity / Account |
| Collaboration and write-back capabilities | Section 4.1 — Power Apps write-back visual |
| Self-service for end users | Section 4.1 — Certified model + enablement session |
| Mobile app validation | Section 4.1 |
| Migration roadmap, cost, licensing strategy | Section 15 + D-19, D-20 |

---

## 3. Current Environment

| System | Role | Notes |
|---|---|---|
| **Oracle EBS (on-prem)** | Core ERP — OM, INV, AR, Customer Master | Version TBC; Sutherland reads base tables as-is |
| **Salesforce CRM** | Sales engagement — Opportunity, Account | Enterprise Cloud |
| **OBIA (Informatica)** | Analytics ETL → OBAW | Nightly batch; Oracle IP — cannot be migrated; business logic will be **redesigned** in Fabric, not copied |
| **IDMC** | Salesforce ↔ EBS bi-directional integration | 5-minute batch schedule |
| **Qlik Sense** | Current BI | Long refresh, no self-service, no mobile optimisation |

**Current IDMC flows in POC scope:**

| Flow | Direction | Objects | Current Latency |
|---|---|---|---|
| INT-01 | Salesforce → EBS | Opportunity Won → EBS Sales Order trigger | 5 min |
| INT-02 | EBS → Salesforce | Order Status / Booking confirmation | 5 min |
| INT-03 | Salesforce → EBS | Account updates → HZ_PARTIES | 5 min |

**Key assumption:** Canon likely has local OBIA customisations (custom columns, custom fact/dim tables). Week 1 includes a dedicated discovery activity to surface these; impact addressed via change request if material.

---

## 4. POC Scope

### 4.1 Track 1 — AnalyticsShift (EBS → Fabric → Power BI)

**EBS tables in scope:**

| Domain | Tables |
|---|---|
| Sales Bookings | `OE_ORDER_HEADERS_ALL`, `OE_ORDER_LINES_ALL`, `OE_TRANSACTION_TYPES_TL` |
| Product / Modality | `MTL_SYSTEM_ITEMS_B`, `MTL_ITEM_CATEGORIES`, `MTL_CATEGORIES_B` |
| Customer | `HZ_PARTIES`, `HZ_CUST_ACCOUNTS`, `HZ_PARTY_SITES` |
| Territory | `JTF_TERR_ALL`, `JTF_RS_SALESREPS`, `JTF_TERR_RSC_ALL` |
| Organisation | `HR_ALL_ORGANIZATION_UNITS`, `ORG_ORGANIZATION_DEFINITIONS` |
| Calendar | `GL_PERIODS`, `GL_SETS_OF_BOOKS` |

**Ingestion approach — two options evaluated:**

| Option | Mechanism | POC Use |
|---|---|---|
| Fabric Data Factory + SHIR | Watermark-based incremental load via `LAST_UPDATE_DATE` | **Used for POC** |
| Fabric Mirroring for Oracle | Native continuous replication | **Desk-evaluated** in Week 1; recommended production option documented in D-17 |

**Medallion architecture on OneLake:**

| Layer | Purpose | Technology |
|---|---|---|
| Bronze | Raw EBS as-is, partitioned by extract date | OneLake Parquet/Delta |
| Silver | Cleansed, conformed, business rules applied | OneLake Delta |
| Gold | Star schema (facts + dimensions) for Power BI | OneLake Lakehouse + Direct Lake semantic model |

**Gold dimensional model:** `fact_sales_booking`, `fact_opportunity`, `dim_customer`, `dim_product`, `dim_territory`, `dim_sales_org`, `dim_date`, `dim_currency`.

**Connection mode:** Direct Lake is the primary mode on all dashboards. A **decision memo** (D-13) compares Direct Lake / DirectQuery (Live) / Import with a recommended production mode — addresses CMSU's "Live Connection" requirement without building a duplicate report page.

#### 4.1.1 Power BI Dashboards (3)

| Dashboard | Replaces / New | Primary Audience | Key Features |
|---|---|---|---|
| **1. Sales Bookings Analysis** | Replaces Qlik Sales dashboard | VP Sales, Finance | Waterfall, territory matrix, trend, map, drill-through, bookmarks |
| **2. Opportunity Pipeline & Conversion** | New — SFDC + EBS unified | Sales Leadership, Sales Ops | Funnel, win-rate, forecast vs actual, **Copilot Q&A**, **write-back visual**, **embedded in Salesforce Opportunity page** |
| **3. Modality Performance** | New — product-level analysis | Product Marketing, Regional GMs | Modality mix, heat map, ASP trends, **mobile-optimised**, scheduled email distribution |

All three dashboards share the single certified Direct Lake semantic model. Dashboard 1 also embeds in Salesforce Account pages.

#### 4.1.2 AI & Copilot — Scoped Demonstration

To ensure demo quality and delivery within 6 weeks, AI capabilities are scoped as **pre-agreed demonstrations** — not open-ended correctness commitments. Output quality for Copilot generative features is inherently variable; scoping to agreed inputs protects both parties.

| Capability | POC Demonstration | Success Criterion |
|---|---|---|
| **Copilot NL Q&A** on Power BI | 3 pre-agreed business questions asked live against the semantic model | SC-06 |
| **Copilot-assisted report authoring** | 3 pre-agreed NL prompts produce draft report pages as starting points for further refinement | SC-07 |
| **AI Skill on semantic model** | Published AI Skill consumable via Teams / external client; 2 test queries | SC-08 |
| **Copilot in Data Engineering** (qualitative only) | Brief notebook demo showing Copilot generating PySpark for a common pattern (e.g., SCD Type 1 merge) | Qualitative — SC-20 |

**Explicitly deferred to post-POC:** Data Agent (capability maturity varies); broader Copilot rollout to production; custom AI Skill authoring for multiple semantic domains.

#### 4.1.3 Salesforce-Embedded Power BI

Addresses Canon's "Embed BI dashboard within Salesforce interface" requirement.

- **Approach:** Power BI Secure Embed in a Salesforce Lightning Web Component on Opportunity and Account record pages
- **Auth:** Azure AD SSO (if Canon tenant ready) or shared POC service principal (fallback)
- **Filtering:** Report renders in-context — Opportunity page filters to that Opportunity/Account
- **Scope:** Dashboards 1 (Account) and 2 (Opportunity)

#### 4.1.4 Power BI Write-back

Addresses Canon's "Collaboration and write-back capabilities" requirement.

- **Use case:** Sales manager adjusts Q-commit values in Dashboard 2; writes persist to OneLake Delta table with full audit trail
- **Approach:** Power Apps custom visual embedded in Power BI report
- **Scope:** Forecast-commit adjustment on Dashboard 2 only. Broader write-back use cases catalogued for post-POC

#### 4.1.5 Self-Service Enablement

Addresses Canon's "Self Service for end users" requirement.

- **Certified semantic model** published in Fabric workspace, visible to Canon Power BI pro users
- **1-hour enablement session** in Week 5 with 3–5 Canon business users — live walkthrough of Copilot, model, and report building
- **Enablement kit** (D-14) — quick reference with 10 Copilot prompts and 3 "build your first report" recipes
- **Week 6 demo moment:** A Canon user (not a Sutherland presenter) builds a simple report live — the strongest proof of self-service

### 4.2 Track 2 — IntegrationShift (3 Near-Real-Time Flows)

**Target architecture:**

```
Salesforce CDC / Platform Events  →  Fabric Eventstream  →  Azure Function  →  EBS (TCA API / Staging)
                                                                                  |
                                                                                  v
                                                            EBS watermark poll (1-min) or Mirroring → Eventstream → Salesforce REST API
```

Fabric Eventstream's native Salesforce CDC source is the primary path. Azure Event Hub is reintroduced **only** if Week 5 stress testing demonstrates back-pressure issues.

**Flow scope and idempotency design:**

| Flow | Pattern | Target Latency | Idempotency Key |
|---|---|---|---|
| INT-01 SFDC → EBS (Opp Won) | Platform Event → Eventstream → Function → EBS staging | < 60 sec P95 | `sf_event_id` — uniqueness constraint on staging |
| INT-02 EBS → SFDC (Order Status) | EBS watermark/CDC → Eventstream → SFDC REST API | < 60 sec P95 | Natural idempotency via `Opportunity.Id` |
| INT-03 SFDC → EBS (Account) | SFDC CDC → Eventstream → Function → TCA API | < 60 sec P95 | Upsert on `ORIG_SYSTEM_REFERENCE` |

**Reliability design (Week 1 workshop + Week 2 implementation):**
- Idempotency keys per flow (above)
- Dead-letter pattern — routed to KQL dead-letter table
- Operator-initiated replay of dead-lettered events
- End-to-end trace ID on every event, visible in KQL monitoring dashboard

### 4.3 Track 3 — FabricShift: Assessment + Live Conversion

**Assessment component (Week 2 delivery):**
- Full Canon IDMC inventory parsed by FabricShift
- Each job classified: Simple / Medium / Complex
- Recommended Fabric pattern per job type
- Total migration effort estimate with and without the accelerator

**Live conversion component (Weeks 2–4):**
- **2 real Canon IDMC mappings** — 1 Simple + 1 Medium — selected jointly in Week 1
- FabricShift parses source, generates target Fabric artifact (Data Factory pipeline and/or Spark notebook), deploys to POC workspace, runs validation against original IDMC output
- Side-by-side demonstration in Week 6 demo

**Honest positioning:** FabricShift typically automates 70–90% of mapping conversion by line count. The remaining 10–30% is engineer review and edge-case handling. This is what Canon will validate in the live demo — see Appendix A.

---

## 5. Out of Scope

| # | Excluded | Rationale |
|---|---|---|
| OS-01 | Full migration of all OBIA subject areas | POC validates approach; full migration = post-POC programme |
| OS-02 | Migration of all IDMC jobs beyond the 3 live flows + 2 conversion-demo mappings | Post-POC programme |
| OS-03 | GoldenGate install/config | Watermark polling or Mirroring used if GG not already deployed |
| OS-04 | EBS customisation or schema changes | EBS read as-is |
| OS-05 | Historical data load beyond 24 months | POC uses 24 months; 36 months optional if source data available |
| OS-06 | Azure AD / Entra tenant hardening | POC user access in scope; production hardening post-POC |
| OS-07 | DR, backup, broader security hardening | Post-POC |
| OS-08 | End-user training beyond the one enablement session | Post-POC |
| OS-09 | Data Agent, expanded Copilot deployment, additional AI Skills | Post-POC |
| OS-10 | Power BI write-back use cases beyond forecast-commit | Catalogued for post-POC roadmap |

---

## 6. Assumptions

| # | Assumption |
|---|---|
| A-01 | Fabric workspace (F64 SKU minimum — required for Copilot and Direct Lake) provisioned before Week 1 |
| A-02 | EBS non-prod read-only access via JDBC over VPN/ExpressRoute |
| A-03 | Salesforce sandbox with API access, Platform Events, and CDC enabled |
| A-04 | Salesforce developer sandbox with LWC deployment rights (for embedded Power BI) |
| A-05 | SHIR-installable Windows Server VM on Canon network with outbound HTTPS |
| A-06 | EBS non-prod contains ≥24 months of representative order history |
| A-07 | Salesforce sandbox daily API limit confirmed (typical 15–25K) and sufficient for POC traffic |
| A-08 | IDMC project export (ZIP of metadata) shared under NDA — including the 2 conversion-demo mappings |
| A-09 | Oracle GoldenGate availability confirmed by Week 0; if absent, watermark polling / Mirroring used |
| A-10 | EBS TCA API or staging table confirmed for customer master write-back |
| A-11 | Canon OBIA customisation inventory provided in Week 1 discovery session |
| A-12 | Azure AD POC group configured with Canon stakeholders by Week 0 |
| A-13 | All Canon dependencies (access, environments, stakeholders) in place by end of Week 0 |
| A-14 | 3 on-site visits (Week 1 kick-off, Week 3 checkpoint, Week 6 demo); all other delivery remote |
| A-15 | Post-POC migration programme governed by separate SOW |

---

## 7. Success Criteria

The POC is complete when all Must-Have criteria below are evidenced. Every criterion has a defined measurement method — no criterion accepted on opinion alone.

### Must-Have — Track 1 (Analytics)

| ID | Success Criterion | Measurement |
|---|---|---|
| SC-01 | EBS booking data in OneLake Bronze via Data Factory + SHIR (Mirroring evaluated alternative) | Row count reconciliation EBS vs Bronze = 100% |
| SC-02 | Medallion operational — Bronze/Silver/Gold pipelines running | All layers populated; Silver DQ checks pass (zero null PKs, zero dup lines) |
| SC-03 | 3 Power BI dashboards published, loading in <5 seconds | Web + mobile validated by Canon |
| SC-04 | Dashboard 1 booking totals for 24 months match Canon Finance source | Variance ≤ 0.1% |
| SC-05 | Drill-through to order line detail working on all 3 dashboards | Demonstrated live in Week 6 |
| SC-06 | **Copilot NL Q&A** — correct answers to **3 pre-agreed** business questions | Canon SME validates correctness |
| SC-07 | **Copilot-assisted report authoring** — 3 pre-agreed NL prompts produce usable draft report pages | Canon SME confirms drafts are useful starting points |
| SC-08 | **AI Skill** published on semantic model; responds to 2 test queries from Teams | Demonstrated live |
| SC-09 | Data alert configured, triggered, email received within 5 min of threshold breach | Evidence of received alert |
| SC-10 | Scheduled PDF distribution delivered to subscribed user | Scheduled delivery observed |
| SC-11 | **Power BI embedded in Salesforce** Opportunity + Account pages with context-aware filtering | Canon SF user loads Opportunity, sees filtered embedded report |
| SC-12 | **Power BI write-back** — sales manager adjusts forecast commit in Dashboard 2, change persists with audit trail | Live demo + audit table shows change with user/timestamp/before/after |
| SC-13 | **Direct Lake vs DirectQuery/Live decision memo** delivered with Canon-endorsed production recommendation | Memo reviewed and approved by Canon IT Lead |
| SC-14 | **Certified semantic model + self-service enablement session delivered; Canon user builds a report live in Week 6** | Model marked Certified; enablement attendance sheet; live report build demonstrated |

### Must-Have — Track 2 (Integration)

| ID | Success Criterion | Measurement |
|---|---|---|
| SC-15 | INT-01 SFDC "Closed Won" → EBS staging within 60 sec | End-to-end latency measured across 10 transactions — P95 < 60 sec |
| SC-16 | INT-02 EBS order status → SFDC within 60 sec | P95 < 60 sec across 10 transactions |
| SC-17 | INT-03 SFDC Account → EBS HZ_PARTIES within 60 sec | P95 < 60 sec across 5 transactions |
| SC-18 | All integration events audit-logged in OneLake with payload, timestamp, trace ID | 100% audit coverage — zero missing |
| SC-19 | Idempotency validated — duplicate event replay produces zero duplicate EBS records | Replay test of 10 events demonstrates zero duplicates |

### Must-Have — Track 3 (FabricShift)

| ID | Success Criterion | Measurement |
|---|---|---|
| SC-20 | IDMC assessment report — full inventory classified with Fabric pattern and effort estimate | Report delivered Week 2, accepted by Canon IT Lead |
| SC-21 | **Live FabricShift conversion of 2 Canon IDMC mappings** (1 Simple + 1 Medium) deployed in POC workspace | Generated Fabric artifacts run end-to-end |
| SC-22 | Output data from FabricShift-converted pipelines matches original IDMC output | Row count + checksum reconciliation = 100% match |

### Should-Have (Qualitative)

| ID | Criterion |
|---|---|
| SC-23 | Canon IT lead confirms architecture is understood and implementable post-POC |
| SC-24 | Canon business users confirm Power BI experience is superior to current Qlik |
| SC-25 | Integration monitoring dashboard (KQL) showing live throughput + error rate |
| SC-26 | Failed-event retry and dead-letter replay demonstrated |
| SC-27 | Power BI mobile app validated on iOS and Android for Dashboard 3 |
| SC-28 | Copilot in Data Engineering — brief qualitative demonstration |

---

## 8. Solution Architecture

```
┌──────────────────────────────────────────────────────────────┐
│                    CANON — ON PREMISES                        │
│   ┌──────────────┐          ┌──────────────────────────┐     │
│   │  Oracle EBS  │◄────────►│  SHIR (DF primary)       │     │
│   │  (OM/INV/AR) │          │  Mirroring (eval)        │     │
│   └──────────────┘          └─────────────┬────────────┘     │
└───────────────────────────────────────────┼──────────────────┘
                                            │ HTTPS/VPN
  Salesforce CDC / ─────────────────────┐   │
  Platform Events                       ▼   ▼
                    ┌──────────────────────────────────────┐
                    │  FABRIC EVENTSTREAM (native SFDC src)│
                    └──────────┬───────────────────────────┘
                               │
                    ┌──────────▼───────────────────────────┐
                    │           MICROSOFT FABRIC            │
                    │                                       │
                    │  ┌──────────────────────────────────┐ │
                    │  │           ONE LAKE               │ │
                    │  │  Bronze → Silver → Gold (Delta)  │ │
                    │  │  + Integration audit log         │ │
                    │  │  + Forecast write-back table     │ │
                    │  └─────────────┬────────────────────┘ │
                    │                │ Direct Lake          │
                    │  ┌─────────────▼────────────────────┐ │
                    │  │  POWER BI (Certified Model)      │ │
                    │  │  ├─ DB 1: Sales Bookings         │ │
                    │  │  ├─ DB 2: Opp Pipeline (+writeback)│
                    │  │  └─ DB 3: Modality (mobile)      │ │
                    │  │  Copilot NL Q&A │ AI Skill       │ │
                    │  └──┬─────────────────────────┬─────┘ │
                    │     │ Secure Embed            │       │
                    │     ▼                         │       │
                    │  Salesforce LWC               │       │
                    │  (Opportunity / Account)      │       │
                    │                               ▼       │
                    │                      Business Users   │
                    │                      (Web / Mobile)   │
                    │                                       │
                    │  ┌──────────────────────────────────┐ │
                    │  │  Azure Function (idempotent      │ │
                    │  │   EBS write-back via TCA/Staging)│ │
                    │  └──────────────────────────────────┘ │
                    │                                       │
                    │  ┌──────────────────────────────────┐ │
                    │  │  FabricShift Accelerator         │ │
                    │  │  (IDMC XML → DF / Notebook)      │ │
                    │  └──────────────────────────────────┘ │
                    └───────────────────────────────────────┘
```

**Key design decisions:**
- **Eventstream as primary ingestion** — Event Hub only if stress testing reveals back-pressure
- **Lakehouse + Direct Lake for Gold** — simpler and cheaper than Warehouse for this POC scope
- **Fabric Mirroring desk-evaluated** — documented as production recommendation in D-17
- **Idempotency designed in, not retrofitted** — Week 1 workshop, Week 2 validation

---

## 9. 6-Week Activity Plan

### Week 0 — Pre-POC Setup (Canon + Sutherland joint)

Goal: All environments, access, and team mobilised so Week 1 Day 1 is not blocked.

- Fabric workspace (F64) provisioned with Sutherland contributors added
- Azure resources (Functions, Key Vault) deployed
- SHIR installed on Canon VM; EBS and Salesforce sandbox credentials tested
- Salesforce dev sandbox with LWC deployment rights confirmed
- Azure AD POC user group configured
- IDMC project export (including 2 conversion-demo mappings) shared under NDA
- Kick-off logistics confirmed

### Week 1 — Discovery, Architecture, Foundation

Goal: Architecture finalised, foundation set, IDMC assessment started.

| Track | Activity | Output |
|---|---|---|
| Kick-off | Half-day workshop (on-site) — scope confirmation, all SCs walked through | Signed scope document |
| T1 | EBS table profiling | Profiling report |
| T1 | **OBIA custom-logic discovery session** with Canon OBIA admin | Customisation inventory |
| T1 | **Fabric Mirroring for Oracle desk evaluation** | Evaluation memo |
| T1 | Fabric workspace structure (Bronze/Silver/Gold/Semantic) | Workspace provisioned |
| T1 | EBS → Bronze pipeline test (first table) | Extract validated |
| T1 | Connection-mode test plan (Direct Lake / DQ / Import) | Test plan document |
| T1 | Salesforce-embedded design (LWC + PBI Secure Embed) | Embed design note |
| T1 | Write-back design (Power Apps visual + Delta table) | Write-back design note |
| T2 | IDMC flow deep-dive (INT-01/02/03 field mapping) | Field mapping docs |
| T2 | **Idempotency workshop** (keys, dead-letter, replay) | Idempotency design note |
| T3 | FabricShift IDMC parsing; selection of 2 conversion-demo mappings | Mapping selection confirmed |

### Week 2 — Bronze, Integration Build, Assessment Delivery

Goal: EBS Bronze running, integration deployed with idempotency, IDMC assessment complete.

| Track | Activity | Output |
|---|---|---|
| T1 | Fabric Data Factory pipelines — full EBS extract (24 months) | Bronze populated |
| T1 | Incremental watermark logic | 1-hour schedule operational |
| T1 | Bronze validation (row counts, null/dup checks) | Bronze sign-off |
| T1 | Salesforce API connector for Opp/Account to Bronze | SFDC data in Bronze |
| T2 | Fabric Eventstream with SFDC CDC source | Eventstream live |
| T2 | INT-01 Azure Function with **idempotency unit tests** | Function deployed + replay tests pass |
| T2 | INT-01 end-to-end test + audit log | First live transaction |
| T3 | **FabricShift Assessment Report delivered and reviewed** | Report accepted by Canon |
| T3 | **FabricShift Mapping 1 (Simple) — initial conversion** | Draft Fabric artifact generated |

### Week 3 — Silver Layer, All Flows Live, Mid-POC Checkpoint

Goal: Silver complete, all 3 integration flows live, Canon mid-POC alignment.

| Track | Activity | Output |
|---|---|---|
| T1 | Silver notebooks (all domains) — Bronze to Silver | Silver tables populated |
| T1 | Business rules (incl. OBIA customisations from W1) | Validated by Canon Finance |
| T1 | Silver DQ framework and review | Silver sign-off |
| T2 | INT-02 (EBS → SFDC) build and test | < 60 sec confirmed |
| T2 | INT-03 (SFDC Account → EBS TCA) build and test | < 60 sec confirmed |
| T2 | Dead-letter pattern across all 3 flows; KQL monitoring dashboard | Dead-letter replay validated |
| T3 | **FabricShift Mapping 1 validated** — output reconciled | Reconciliation report |
| T3 | **FabricShift Mapping 2 (Medium) — initial conversion** | Draft artifact |
| **CP** | **Mid-POC Steering Review (on-site, half day)** — Canon IT Director + Finance + Sales Ops | Signed checkpoint minutes |

### Week 4 — Gold Layer, Semantic Model, Dashboard 1

Goal: Production-ready Gold, certified model, Dashboard 1 operational, Mapping 2 validated.

| Track | Activity | Output |
|---|---|---|
| T1 | Gold Lakehouse — fact/dim tables populated | All 8 tables built |
| T1 | Gold reconciliation vs EBS source | Reconciliation sign-off |
| T1 | **Direct Lake semantic model published as Certified** | Model Certified in workspace |
| T1 | Core DAX measures library | Measures validated |
| T1 | **Connection-mode decision memo** (Direct Lake vs DQ vs Import) | Memo approved by Canon |
| T1 | **Dashboard 1 (Sales Bookings)** build with drill-through, bookmarks | Dashboard 1 published, Canon walkthrough |
| T3 | **FabricShift Mapping 2 validated** — output reconciled | Reconciliation + conversion demo package ready |

### Week 5 — Dashboards 2/3, Embed, Write-back, Self-Service, AI, Stress Test

Goal: All dashboards live, all Canon-facing capabilities operational, integration stable under load.

| Track | Activity | Output |
|---|---|---|
| T1 | **Dashboard 2 (Opp Pipeline + Write-back visual)** | Dashboard 2 published with Power Apps write-back |
| T1 | **Dashboard 3 (Modality, mobile layout)** | Dashboard 3 published |
| T1 | **Salesforce-embedded PBI via LWC** on Opportunity + Account pages | Embedded dashboards live |
| T1 | **Copilot NL Q&A configured** for 3 pre-agreed questions | Copilot responding correctly |
| T1 | **Copilot-assisted report authoring** on 3 pre-agreed prompts | Draft pages generated |
| T1 | **AI Skill published** on semantic model; 2 test queries | AI Skill responding |
| T1 | Data alert + scheduled PDF distribution configured | Alert + PDF received |
| T1 | Mobile app validation (iOS + Android) for Dashboard 3 | Mobile sign-off |
| T1 | Dashboard 1 feedback implemented from Week 4 review | Revised D1 |
| T1 | **Self-service enablement session** (1 hour, 3–5 Canon users) | Attendance sheet + kit distributed |
| T1 | All dashboards UAT | UAT sign-off |
| T2 | Integration stress test (50 concurrent events across 3 flows) | Stress test report — P95 confirmed |
| T2 | Event Hub decision (add or skip) based on stress test | Decision record |
| T2 | Integration runbook drafted | Runbook v1.0 |
| T2 | Integration UAT (20 Canon business scenarios) | UAT sign-off |

### Week 6 — Final Demo, Documentation, Handover

Goal: Formal POC closure; post-POC programme discussion initiated.

- **Final POC Demo (full day, on-site)** — all 3 tracks demonstrated; **Canon user builds a report live**
- Success criteria validation — every SC reviewed against evidence; sign-off document
- Solution architecture doc finalised (includes Mirroring recommendation, connection-mode decision)
- **Post-POC Migration Roadmap** (wave plan, timeline, team, cost)
- **Licensing Cost Elimination Model** (Canon's actual contract values vs Fabric F-SKU + PBI Premium)
- **FabricShift Conversion Demo Package** (side-by-side IDMC → Fabric)
- Knowledge transfer to Canon IT; workspace handover
- Post-POC SOW discussion initiated

---

## 10. Deliverables

### Technical Deliverables

| # | Deliverable | Week |
|---|---|---|
| D-01 | Fabric workspace — Bronze/Silver/Gold/Semantic layers populated | Ongoing, W4 complete |
| D-02 | EBS Bronze ingestion pipelines (all 6 domains, full + incremental) | W2 |
| D-03 | Bronze → Silver Spark notebooks | W3 |
| D-04 | Silver → Gold pipelines + Certified Direct Lake semantic model | W4 |
| D-05 | 3 Power BI dashboards (Sales Bookings / Opp Pipeline + write-back / Modality mobile) | W4–W5 |
| D-06 | 3 integration flows (INT-01/02/03) with idempotency + audit log | W2–W3 |
| D-07 | KQL integration monitoring dashboard | W3 |
| D-08 | Salesforce LWC with embedded Power BI (Opp + Account) | W5 |
| D-09 | Power BI write-back visual + Delta audit table | W5 |
| D-10 | AI Skill on semantic model | W5 |
| D-11 | FabricShift converted Fabric artifacts (Mapping 1 + Mapping 2), validated | W3–W4 |

### Documentation Deliverables

| # | Deliverable | Week |
|---|---|---|
| D-12 | FabricShift IDMC Assessment Report | W2 |
| D-13 | Connection-mode decision memo (Direct Lake vs DQ vs Import) | W4 |
| D-14 | Self-service enablement kit (prompts, recipes, quick reference) | W5 |
| D-15 | Integration runbook (idempotency, dead-letter, replay procedures) | W5 |
| D-16 | OBIA customisation inventory + impact | W1 |
| D-17 | Fabric Mirroring for Oracle evaluation memo | W1 |
| D-18 | Solution architecture document (incl. data lineage) | W6 |
| D-19 | Post-POC migration roadmap | W6 |
| D-20 | Licensing cost elimination model | W6 |

---

## 11. Team & Responsibilities

### Sutherland Team (offshore; 3 on-site visits)

| Role | Allocation | Key Activities |
|---|---|---|
| Solution Architect | 65% × 7 wks | Architecture, Mirroring/connection-mode decisions, mid-POC + Week 6 demo lead |
| Data Engineer (Senior) | 100% × 7 wks | Ingestion, Silver/Gold, semantic model |
| Data Engineer (Mid) | 100% × 6 wks | Silver transformations, DQ framework |
| Integration Engineer (Lead) | 100% × 6 wks | Eventstream, Azure Functions, idempotency, runbook |
| Integration Engineer (Support) | 50% × W3–W5 | INT-02/03 build, stress testing |
| Power BI Developer | 100% × 5 wks | Semantic model, all 3 dashboards, Copilot, AI Skill, enablement |
| PBI / Salesforce Integration Dev | 75% × W3–W5 | LWC embed, Power Apps write-back |
| FabricShift Lead | 60% × W1–W4 | IDMC assessment, live conversion of 2 mappings |
| Delivery Manager | 30% × 7 wks | Plan, risk, stakeholder communication, checkpoint |

**Total effort: 184 person-days**

### Canon Team (requested)

| Role | Commitment | Purpose |
|---|---|---|
| Technical POC Lead (IT) | 50% across 6 wks | Primary counterpart; access, decisions, sign-offs |
| EBS DBA | 25% × W1–W2 | Schema, Mirroring feasibility, write-back confirmation |
| OBIA Admin | 15% × W1 | Customisation inventory |
| Salesforce Admin | 25% × W1–W3, 15% × W5 | CDC, API, LWC deployment, UAT |
| Salesforce Developer | 20% × W1, W5 | LWC deployment + testing |
| Integration Lead (IDMC) | 30% × W1–W2 | IDMC walkthrough, mapping selection |
| Finance SME | 20% × W1, W3, W4 | Business rules, reconciliation, write-back governance |
| Sales Business Users (3–5) | 10% × W4–W6 | UAT, Copilot questions, enablement, live report build |
| IT Finance / Procurement | 5% × W4 | Licensing cost inputs |

### Responsibilities (Critical Handoffs)

| Activity | Sutherland | Canon IT | Canon Business |
|---|---|---|---|
| Fabric workspace + Azure resources + SHIR + AAD | Guide | **Own** | — |
| EBS / SFDC access, IDMC export | — | **Own** | — |
| All build (ingestion, transformation, dashboards, integration) | **Own** | Review | UAT |
| OBIA custom-logic knowledge | Facilitate | **Own** | — |
| Business rule validation + reconciliation | Implement | — | **Validate & sign-off** |
| Live FabricShift conversion | **Own** | Provide source + validate | — |
| Salesforce-embedded PBI | **Own** build | **Own** deploy auth | Test |
| Power BI write-back | **Own** | Review | **Validate** |
| Self-service enablement | **Own** lead | Support | **Attend + build report in W6** |
| Licensing cost model | **Own** | Provide contract values | — |
| Mid-POC checkpoint + final demo | **Lead** | Co-present / attend | Attend + live report build |

---

## 12. CMSU Dependencies

POC timeline is at risk if any pre-Week-0 item is delayed.

### By End of Week 0

| # | Item | From |
|---|---|---|
| NW-01 | Fabric workspace (F64) with Sutherland contributors added | Canon IT |
| NW-02 | Azure resource group with Functions/Key Vault permissions | Canon Azure Admin |
| NW-03 | SHIR-ready Windows Server VM on Canon network | Canon IT |
| NW-04 | EBS non-prod read-only credentials (APPS schema) | Canon DBA |
| NW-05 | Salesforce sandbox API access (OAuth) + daily API limit confirmed | Canon SF Admin |
| NW-06 | Salesforce Platform Events + CDC enabled for Opp + Account | Canon SF Admin |
| NW-07 | Salesforce developer sandbox with LWC deployment rights | Canon SF Admin |
| NW-08 | Azure AD POC user group configured; test login confirmed | Canon IT |
| NW-09 | IDMC project export incl. 2 conversion-demo mappings (NDA) | Canon Integration Lead |
| NW-10 | Named Technical POC Lead designated | Canon IT Mgmt |

### During POC

| # | Item | When | From |
|---|---|---|---|
| NW-11 | EBS fiscal calendar + org structure | W1 | Canon Finance + EBS Admin |
| NW-12 | OBIA customisation inventory | W1 | Canon OBIA Admin |
| NW-13 | Current Qlik report specifications | W1 | Canon BI / Business |
| NW-14 | EBS write-back mechanism confirmed (TCA vs staging) | W1 | Canon EBS Team |
| NW-15 | GoldenGate availability | W1 | Canon DBA |
| NW-16 | Current licensing costs (OBIA/Informatica/IDMC/Qlik) | W4 | Canon Procurement |
| NW-17 | 20 integration UAT scenarios | W4 | Canon Integration Lead |
| NW-18 | 3–5 business users for enablement session | W5 | Canon Sales/Finance |
| NW-19 | Canon business user for Week 6 live report-build | W5 | Canon Sales/Finance |
| NW-20 | Leadership attendance: mid-POC (W3) + final demo (W6) | W3, W6 | Canon IT/Sales/Finance leadership |

---

## 13. Risks

| # | Risk | Prob | Impact | Mitigation |
|---|---|---|---|---|
| R-01 | EBS access delayed past Week 0 | Med | High | #1 blocker. Escalate to Canon IT Director. Synthetic EBS data fallback if delay > Day 3 of W1 |
| R-02 | Salesforce CDC / Platform Events not enabled by Week 0 | Med | High | Sutherland config guide pre-shared; SFDC admin confirms by Week 0 end |
| R-03 | EBS write-back mechanism not confirmed by end of W1 | Med | High | Decision required by W1 end. Fallback = staging table approach only for INT-01/03 |
| R-04 | **OBIA customisations more complex than standard** | **High** | Med | Dedicated W1 discovery session. Customisation inventory delivered end of W1. Additional effort flagged as change request within 2 business days |
| R-05 | F64 SKU not provisioned — Copilot unusable | Low | Med | Confirm SKU in Week 0. F64 is non-negotiable for SC-06/07/08 |
| R-06 | Salesforce sandbox API limit insufficient for stress + dashboard-embed traffic | Med | Med | Confirm in W0. Request temporary increase if needed. Throttle stress test accordingly |
| R-07 | Azure AD configuration delays embedded PBI authentication | Med | Med | Fallback = shared POC service principal for W6 demo. AAD full integration = post-POC |
| R-08 | **FabricShift Mapping 2 (Medium) reconciliation has residuals** | Low | Med | Engineer manually completes residual logic; demo positions FabricShift honestly as "70–90% automated" |
| R-09 | Integration latency > 60 sec under load | Low | High | Architecture designed for <30 sec; Event Hub resilience layer activated if W5 stress reveals issues |
| R-10 | **Copilot output quality variable on non-pre-agreed prompts** | Low | Med | Demo restricted to pre-agreed prompts only; spontaneous prompts framed as "exploratory" with no correctness guarantee |
| R-11 | Canon sign-off cadence slows critical decisions | Med | High | Delivery Manager tracks daily; any decision open > 48 hr escalated. Mid-POC checkpoint resets cadence |
| R-12 | Scope creep — Canon requests mid-POC additions | Med | Med | All additions logged as change requests per Section 14. Scope fixed at W1 kick-off sign-off |

---

## 14. Commercials & Change Control

### 14.1 Effort

| Role | Person-Days |
|---|---|
| Solution Architect | 22.75 |
| Data Engineer (Senior) | 35 |
| Data Engineer (Mid) | 30 |
| Integration Engineer (Lead) | 30 |
| Integration Engineer (Support) | 7.5 |
| Power BI Developer | 25 |
| PBI / Salesforce Integration Dev | 11.25 |
| FabricShift Lead | 12 |
| Delivery Manager | 10.5 |
| **Total** | **184 PDs** |

### 14.2 Commercial Model

Fixed-price for in-scope deliverables. Detailed pricing in accompanying commercial proposal.

### 14.3 Expenses

| Item | Basis |
|---|---|
| Travel (3 on-site visits) | At cost, agreed in advance |
| Azure resource costs | Canon account; Sutherland to estimate in W0 |
| Fabric F64 capacity | Canon MS agreement |

### 14.4 Change Control

Any change to the scope in Section 4, timeline, or success criteria requires a written change request. Process:

1. Raised in writing to the counterpart lead
2. Sutherland assesses effort + commercial + timeline impact within **2 business days**
3. Canon approves, rejects, or defers within **2 business days**
4. On written approval, work begins; change log updated

**Decision authority:**
- < 5 PD impact: Delivery Manager + Canon Technical POC Lead
- 5–15 PD or < 3-day timeline shift: Account Executive + Canon IT Director
- > 15 PD or ≥ 3-day shift or > 10% commercial: VP DEA + Canon IT Director / CIO

Not change-worthy: clarifications of existing scope, re-ordering activities within agreed scope, acceleration of in-scope activities.

---

## 15. Next Steps

### Within 2 Weeks of POC Close

- Post-POC programme SOW (full migration scope, team, timeline, commercials)
- Production F-SKU sizing recommendation based on POC performance data
- Licensing cost elimination business case (formal CFO document building on D-20)
- FabricShift programme plan — full IDMC estate conversion wave plan

### Indicative Post-POC Programme

| Phase | Scope | Indicative Duration |
|---|---|---|
| 1. Analytics Foundation | Full OBIA subject-area redesign in Fabric; all Qlik dashboards migrated; Salesforce-embedded expanded | 4–6 months |
| 2. Integration Migration (FabricShift at scale) | All IDMC jobs migrated via FabricShift; IDMC decommissioned | 3–4 months |
| 3. Advanced Analytics & AI | Fabric ML models, expanded Copilot, real-time analytics, additional write-back, Data Agent | 3–4 months |

### Canon's Decision Point

At Week 6, Canon will have the FabricShift Assessment (D-12), live conversion evidence, licensing cost model (D-20), and Post-POC Roadmap (D-19) — sufficient to make a Go/No-Go on the full programme.

---

## Appendix A — FabricShift Accelerator

**FabricShift** is Sutherland's internal accelerator for migrating Informatica estates (PowerCenter and IDMC) to Microsoft Fabric. It parses Informatica mapping metadata, classifies transformation logic, and generates equivalent Fabric artifacts.

### Pipeline

```
Informatica Metadata  →  Classification  →  Target Pattern  →  Fabric Artifact  →  Deploy  →  Validate
   (XML / JSON)          (Simple/Med/     Library           Generator          to         (row count
                           Complex)                                            Fabric      + checksum)
```

### Classification & Target Patterns

| Source Pattern | Classification | Generated Output |
|---|---|---|
| Source → Target + Expression | Simple | Data Factory Copy + derived column |
| Joiner / Lookup / Filter / Router | Medium | Data Factory Mapping Dataflow |
| Aggregator / Sequence / Transaction Control / Java transform | Medium–Complex | Spark Notebook (PySpark) |
| SQL Override / Stored Procedure | Complex | Spark Notebook + manual residual review |
| Parameterised mappings / mapplets | Medium–Complex | Template + instantiation; parameter review |

### What FabricShift Automates vs Leaves to Engineers

| Activity | Automated | Manual |
|---|---|---|
| Parse IDMC metadata | ✅ | — |
| Identify sources / targets / transform types | ✅ | — |
| Generate Fabric artifact scaffold | ✅ | — |
| Generate field mapping + common expression translation | ✅ | Uncommon functions flagged |
| Deploy to Fabric | ✅ | — |
| Validate output against source | ✅ (row count + checksum) | — |
| Business rule review / edge-case handling | — | ✅ |
| Performance tuning | — | ✅ |

### Honest Positioning

FabricShift typically automates **70–90%** of a mapping conversion by line count. The residual 10–30% is engineer review and edge-case handling. The Week 6 demo shows before/after side-by-side with reconciliation evidence — no overclaim.

### Application in This POC

1. **Full Canon IDMC estate** (metadata only) — classification and effort estimate (D-12)
2. **2 real Canon mappings** (1 Simple + 1 Medium) — live conversion, deployed in POC workspace, output-reconciled against original IDMC (D-11)

---

*End of Statement of Work — v2.1*
*Sutherland Global Services — Data Engineering & Analytics Practice*
*Prepared for Canon Medical Systems USA*

---

> **Version history:**
> - v1.0 — Initial draft
> - v2.0 — Expanded to cover all Canon stated success criteria (embedded PBI, write-back, self-service, FabricShift live conversion, Copilot suite). 1,335 lines, 30 SCs, 32 deliverables, 184 PDs.
> - **v2.1 (this version) — Scope-tightened for 6-week delivery.** Compact document (~700 lines). AI/Copilot scope moderated to pre-agreed demonstrations (removes overpromise risk on generative output quality). Data Agent removed. DirectQuery comparison reduced to decision memo. 22 Must-Have SCs + 6 Should-Have. 20 deliverables. 184 PDs unchanged.

