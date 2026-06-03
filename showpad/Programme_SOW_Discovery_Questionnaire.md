# Programme SOW — Discovery Questionnaire for Canon Medical

**Purpose:** What we need from Canon to draft a fixed-price, fixed-timeline SOW for the full Informatica → Microsoft Fabric migration (800+ jobs).

**Audience:** Gagan (IT Lead), Integration Lead, DBA, Salesforce Admin, Procurement.

**Turn-around target:** 2 weeks · 2-hour working session offered to accelerate.

> 🛑 Items marked **[BLOCKER]** are required before we issue a fixed-price SOW. Everything else, we can scope around with documented assumptions.

---

## ❓ What Canon asked us at the demo — short answers first

Before the questions, here are direct answers to what came up in the room.

### 1. "Where exactly does a human engineer need to review?"

The tool flags four kinds of decisions for engineer review. Everything else is auto-converted.

| When the tool stops and asks | Why a human is needed | Frequency in a typical estate |
|---|---|---|
| **Multi-match lookup** — source row matches more than one lookup row | Tool can't pick "first match" vs "all matches" without knowing the business intent | ~5–10% of mappings |
| **PL/SQL package call** inside a mapping | Behaviour stays on Oracle during migration · engineer confirms call signature and re-implementation timing | ~5% (drops to 0 once PL/SQL is re-implemented in T-SQL) |
| **OBIA conformed-dim strategy** — cross-DB read vs pre-migrate the `W_*_D` layer | Architectural decision Canon owns, not us | One decision, applies to ~30–40% of mappings (every SIL) |
| **Custom Java / Mapplet / Normalizer** (patterns we don't auto-translate yet) | Engineer writes the PySpark equivalent with the tool's scaffolding | ~10–15% depending on estate |

Per engagement, we expect ~15–25% of mappings to surface at least one residual. Each one comes with a recommended default, a rationale, and a place for the engineer to capture an approver name + decision. **The decision is embedded into the generated notebook header** — so six months later, anyone reading the code can see exactly what was decided and why.

### 2. "What inputs do you need beyond the Informatica XMLs?"

| Input | Purpose | Format |
|---|---|---|
| Informatica repository metadata | Source of conversion | PowerCenter XML export + IDMC project export ZIP |
| **Source schema metadata** (Oracle EBS, plus any other sources) | We don't read live data during conversion · we read schema to validate field mappings | DDL or `.csv` from DBA's standard catalog dump |
| **Target schema DDL** (Oracle DW + Salesforce object schema) | Validate column-level parity · the writes go back into Oracle DW (target unchanged) | `.sql` files |
| PL/SQL package source code (for jobs that call them) | We don't re-implement these in the POC, but we catalog them to scope the post-POC backlog | `.sql` |
| Existing schedules + cross-job dependencies | Drives ADF trigger config and dependency DAG (see Section 5) | Export from PowerCenter scheduler / OBIA Execution Plan / DAC |
| Custom reference table DDL | Often referenced by Source Qualifier SQL overrides — invisible from the XML | `.sql` |
| Salesforce Connected App credentials | Function App authenticates with these (Key Vault references) | Client ID + secret, sandbox first |
| Sample data for 1 row per source table | Optional but speeds Week 1 troubleshooting (NLS, CLOB, character set) | `.csv` |

### 3. "How do we guarantee we're not missing any business logic?"

Four layers of guarantee, in order of strength:

1. **Same target database, identical compare.** Fabric writes back into Canon's existing Oracle DW — same tables Informatica writes to today. Reconciliation is therefore a direct row-level diff between *new code's output* and *old code's output* in the same database, not a cross-platform compare.
2. **Conversion report per mapping.** The tool lists every transformation, every expression, every lookup, every join condition extracted from the Informatica XML. If anything is unparseable, the report says so explicitly — no silent drops.
3. **8-tier reconciliation framework, run per mapping.** Schema · row count · key integrity · aggregate parity (SUM/AVG/COUNT) · distinct value sets · date ranges · business sample (10 rows) · performance. Run against a 24-month window and produce a diff report.
4. **Business SME sign-off per mapping** (SC-04 in our SOW). The named domain SME reviews 10 random rows we pick blindly from production output, and signs off in writing that the Fabric-produced output matches business intent. Without this sign-off, the mapping is not "done" in our delivery model.

The first three are automated. The fourth is the human guarantee — and it's why we ask for named SMEs upfront (Section 7).

> If the answer Canon is really looking for is *"can we run old and new in parallel for X days and verify zero drift?"* — yes, that's the wave-plan default. Each migrated mapping runs in parallel with its Informatica predecessor until the SME signs off and the cutover window passes.

### 4. "Do you need our existing job schedules and dependencies?"

**Yes — both. Otherwise the ADF orchestration is a guess.** Schedules drive trigger frequency (daily / hourly / 5-min). Dependencies drive the ADF pipeline DAG (Job B waits for Job A). Without these, we'd build something technically correct but operationally wrong. Specifics in Section 5.

---

## 📊 Section 1 — Estate inventory

| # | Question | Format |
|---|---|---|
| 1.1 | **[BLOCKER]** How many Informatica jobs are in scope? Split by PowerCenter and IDMC. | Two numbers |
| 1.2 | **[BLOCKER]** Send the full repository metadata export — PowerCenter XML + IDMC project export, under NDA. | ZIP files |
| 1.3 | Which jobs are already deprecated or scheduled for retirement? Exclude them from scope. | List of names |
| 1.4 | Which jobs use connectors outside Oracle and Salesforce (SAP, Workday, ServiceNow, etc.)? | List with connector name |
| 1.5 | Any other ETL platforms in scope alongside Informatica (DataStage, SSIS, Talend, hand-coded PL/SQL)? | Yes/No + count per platform |

---

## 🎯 Section 2 — Complexity tiers

Two ways to do this:
- **(a) Send us the repository export. We classify in 5 days. Most accurate.**
- **(b) Canon's team self-classifies using the criteria below. Faster but less calibrated.**

### Tier criteria

| Tier | What lands here | FabricShift effort per mapping | Typical % |
|---|---|---|---|
| 🟢 **Simple** | 1 source · 1 target · 1–3 transformations (Source Qualifier, Expression, Filter) · no lookups · Truncate+Insert load | ~0.25 PD | 30–40% |
| 🟡 **Medium** | Multi-source or multi-target · 4–8 transformations including Lookup / Aggregator / Sequence / Update Strategy / Joiner / Sorter · OBIA SDE/SIL pairs · surrogate keys | ~0.75 PD | 40–50% |
| 🔴 **Complex** | Mapplets · custom Java · PL/SQL calls · Normalizer · Router · SCD Type-2 with version chains · cross-pipeline dependencies · IDMC queue-drain | ~2.5 PD | 15–25% |

### Estate-shape questions

| # | Question |
|---|---|
| 2.1 | **[BLOCKER]** Canon's estimated split: how many Simple / Medium / Complex across the 800+ jobs? (Even rough percentages work.) |
| 2.2 | How many mappings use Mapplets? |
| 2.3 | How many mappings use custom Java transformations? |
| 2.4 | How many mappings call PL/SQL stored procedures or packages? |
| 2.5 | How many IDMC jobs are near-real-time queue-drain (not batch)? |
| 2.6 | Any mappings flagged "do not touch" by the business — frozen for regulatory/audit/SLA reasons? List them and the business owner. |

> Use [`Canon_Estate_Inventory_Template.csv`](Canon_Estate_Inventory_Template.csv) if Canon prefers a row-per-mapping format.

---

## 🗄️ Section 3 — Target environment

**Updated scope (confirmed with Canon):** target database stays the same — Fabric writes back into the existing Oracle DW, not into a new Fabric Warehouse. Downstream BI / Tableau / OBIEE / Power BI consumers do not repoint anything. Fabric becomes a pure middleware replacement.

| # | Question |
|---|---|
| 3.1 | **[BLOCKER]** Full Oracle DW DDL for all in-scope target tables — used for parity validation that our writes match expected columns. |
| 3.2 | List of OBIA `W_*_D` tables in use — which are populated by in-scope jobs? |
| 3.3 | List of custom reference / lookup tables that target mappings depend on. |
| 3.4 | Partitioning strategy in Oracle DW today (range / list / hash) — Fabric writes must respect existing partitions. |
| 3.5 | Current load semantics per target table — Truncate+Insert · Insert-only · MERGE/upsert · SCD Type-2? We replicate these exactly. |
| 3.6 | For IDMC SFDC mappings: Salesforce target object schema + Connected App scopes (no change to SFDC side). |
| 3.7 | Downstream consumers of Oracle DW (BI tools, Tableau, OBIEE, Power BI, custom apps) — listed for awareness; **none need to repoint** under this scope. |
| 3.8 | Acceptable write throughput from Fabric → Oracle DW — match what Informatica achieves today, or are there headroom expectations? Lets us size the Oracle DW connection pool and Fabric capacity correctly. |
| 3.9 | Any plan to retire Oracle DW in a future phase (12–24 months out)? Affects whether we leave a "swap target" hook in the generated code. |

---

## 🔌 Section 4 — Source systems

Promise: source stays the same. We still need to know what's there.

| # | Question |
|---|---|
| 4.1 | **[BLOCKER]** Full list of source databases and schemas in scope (Oracle EBS PROJ4 + anything else). |
| 4.2 | Do jobs read directly from EBS, or via a staging DB / ODS / replication? |
| 4.3 | Network reachability — do we need a Self-Hosted Integration Runtime (SHIR) in Canon's VNet, or is public-endpoint with managed identity OK? |
| 4.4 | EBS NLS settings, default character set, common CLOB columns? |
| 4.5 | Any source tables over 100M rows that in-scope jobs read full-table from? |
| 4.6 | PL/SQL packages called by in-scope mappings — source code. |
| 4.7 | Custom Oracle views or materialised views referenced from Source Qualifier SQL overrides? |

---

## ⚙️ Section 5 — Schedules and dependencies

Confirmed needed. Without these, ADF orchestration is a guess.

| # | Question |
|---|---|
| 5.1 | **[BLOCKER]** Schedule for every in-scope job — daily / hourly / 5-min / on-demand. Export from PowerCenter scheduler, OBIA Execution Plan, DAC, or cron. |
| 5.2 | **[BLOCKER]** Cross-job dependencies — which jobs wait for which? Where is this orchestration today? |
| 5.3 | SLA per critical job — latest acceptable completion time, max latency. |
| 5.4 | Operational monitoring today — who watches the jobs, which tools (Informatica Operations Console, dashboards, paging)? |
| 5.5 | Acceptable downtime window for cutover, per business domain. |
| 5.6 | Existing CI/CD process for Informatica deployments — manual, scripted, version-controlled? |

---

## 🔐 Section 6 — Access we need to deploy

What Canon must provision before the Sutherland engineer can start.

### Azure subscription + identities

| # | Item |
|---|---|
| 6.1 | Azure subscription ID + tenant ID. |
| 6.2 | Resource group with Contributor for the named Sutherland engineer. |
| 6.3 | Permission to deploy Bicep templates (`Microsoft.Resources/deployments/*`). |
| 6.4 | User Access Administrator at RG scope (for role assignments in the Bicep). If blocked, we run the role-assignment portion manually. |
| 6.5 | Azure AD POC user group containing Sutherland + Canon engineers. |

### Fabric environment

| # | Item |
|---|---|
| 6.6 | Fabric capacity (F16 minimum) assigned to a workspace. |
| 6.7 | Workspace Contributor for the Sutherland engineer. |
| 6.8 | Workspace GUID (paste into pipeline JSON placeholders). |

### Source connectivity

| # | Item |
|---|---|
| 6.9 | **Oracle EBS PROJ4** read-only service account + connection string. |
| 6.10 | **Oracle DW Datawarehouse** READ credentials — for reconciliation queries against existing output. |
| 6.11 | **Oracle DW Datawarehouse WRITE service account** — INSERT / UPDATE / DELETE / TRUNCATE on the in-scope target tables. This is the account Fabric notebooks use to load the warehouse. |
| 6.12 | **DELETE permission** on the IDMC queue table (Stage 3 of the IDMC chain). |
| 6.13 | Network path from Azure to Oracle EBS + Oracle DW (public + firewall, or SHIR). Both directions matter — read from EBS, write to DW. |
| 6.14 | Firewall whitelist for Function App outbound IPs to Salesforce. |
| 6.15 | Oracle DW connection-pool sizing — what's the existing concurrent-connection ceiling? Fabric jobs need a share without starving Informatica during parallel-run. |

### Salesforce

| # | Item |
|---|---|
| 6.16 | Salesforce sandbox URL. |
| 6.17 | Connected App with OAuth client-credentials flow — client ID + secret. |
| 6.18 | Connected App scopes: `api`, `refresh_token`, `offline_access`. |
| 6.19 | Object permissions for writer user (Account: Read/Create/Edit, External_ID__c indexed). |

### Code repo

| # | Item |
|---|---|
| 6.20 | Canon Git host (Azure DevOps / GitHub Enterprise / GitLab) with Contributor for Sutherland. |
| 6.21 | Commit strategy — direct main, PR with approval, gated CI? |

---

## 🧑‍💼 Section 7 — Names, not titles

| # | Question |
|---|---|
| 7.1 | **[BLOCKER]** Named Programme Sponsor (executive owner). |
| 7.2 | **[BLOCKER]** Named Technical Programme Lead — Canon-side SPOC. Same as Gagan, or different? |
| 7.3 | **[BLOCKER]** Named Business SME per domain (Finance / Sales / CRM / Operations) for sign-off. |
| 7.4 | Named DBA (Oracle EBS + Oracle DW). |
| 7.5 | Named Salesforce Admin. |
| 7.6 | Named Azure Admin. |
| 7.7 | Named Network/Security Engineer. |
| 7.8 | Change-Advisory Board cadence and approval requirements. |
| 7.9 | Compliance review needed before any data leaves Oracle DW (HIPAA, SOX)? |

---

## 💰 Section 8 — Commercial inputs

| # | Question |
|---|---|
| 8.1 | Current annual Informatica licence cost — PowerCenter + IDMC. |
| 8.2 | Current Oracle DW infrastructure run-rate (server, licence, support). |
| 8.3 | Headcount currently maintaining the Informatica platform (FTE). |
| 8.4 | Programme budget approved, or yet to be requested? If yet to be requested, what's the budget cycle? |
| 8.5 | Hard go-live date (financial year, infrastructure refresh, contract renewal)? |
| 8.6 | Preferred commercial model — T&M, fixed-price per mapping, outcome-based? |
| 8.7 | Procurement cycle from SOW signature to PO. |

---

## 📨 How to respond

We've split the work by role so Canon's team can answer in parallel:

| Section | Canon role |
|---|---|
| 1, 2 | Integration Lead |
| 3 | DBA |
| 4 | DBA + Network Engineer |
| 5 | Integration Lead + Operations |
| 6 | Azure Admin + DBA + Salesforce Admin |
| 7 | Gagan |
| 8 | Finance / Procurement |

**Suggested response:** fill this MD inline, or use the paired CSV for Section 2. We're offering a 2-hour working session if it's faster than email.

---

## 🛑 What we cannot commit without these answers

| SOW commitment | Depends on |
|---|---|
| Fixed price per mapping | Sections 1 + 2 |
| Programme calendar (6 months target) | Section 5 + Section 7 + 8.5 |
| Savings model | Section 8.1 + 8.2 + 8.3 |
| Wave plan with named go-live milestones | Section 5.5 + Section 7.3 |
| 100% reconciliation warranty | Section 3 + Section 4.6 + Section 7.3 |

Without these inputs, the SOW ships with assumption language — harder to close, easier to dispute later.

---

## 🎯 Cover note for Gagan

> *"Gagan — based on the demo, we're drafting the master SOW. To make it fixed-price and fixed-timeline rather than ranged, we need the attached discovery. Most items are 2–4 hours from the right Canon role; we've grouped by role so your team can fan out. Five **[BLOCKER]** items are non-negotiable; everything else, we can work around with assumptions. Holding 2 weeks for response, and offering a 2-hour live working session if that's faster."*

---

*Pair with `pattern_library_roadmap.md` for pattern detail, `infra/DEV_SETUP.md` for the deployment access list, and `Canon_Estate_Inventory_Template.csv` for the row-per-mapping inventory format.*
