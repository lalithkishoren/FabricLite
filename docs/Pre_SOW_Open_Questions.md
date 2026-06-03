# Pre-SOW Open Questions — Canon Medical × Fabric Migration POC

**Purpose.** Canon's stated goal is to fully decommission Informatica (PowerCenter + IDMC) and migrate the 600+-job estate to Microsoft Fabric, eliminating Informatica licence cost. The 6-job POC is the **partner-selection audition** for the full programme. This document captures the questions Sutherland needs answered (or explicitly closed as assumptions) before the POC SOW is drafted. Pre-SOW alignment shortens Week 1 discovery and makes scope, success criteria, and commercials defensible.

**Status legend:** 🔴 Blocker for SOW shape · 🟡 Material to SOW scope · 🟢 Refinement / can default to an assumption

---

## 1. Strategic scope & success vision

| # | Question | Why it matters | Sev |
|---|---|---|---|
| S-01 | What exactly does "decommission Informatica" mean by end of programme? Both **PowerCenter on-prem** AND **IDMC cloud** retired? Any informatica licences kept for non-migrated systems (e.g. MDM, EDC)? | Sets the decom scope and licence-savings model. | 🔴 |
| S-02 | What is the **partner-selection scoring rubric**? Is it (a) technical execution only, (b) commercial competitiveness, (c) accelerator IP, (d) team / on-site model, (e) some combination — and weights? | We need to know what we're being judged on to shape the POC demo. | 🔴 |
| S-03 | Are other partners in the bake-off doing the **same 6 jobs**, or different 6? If same: side-by-side comparable. If different: we should optimise for what shows breadth. | Affects scope choices (e.g. would we add a 7th showing real-time streaming?). | 🟡 |
| S-04 | What's Canon's **target programme go-live date** for full Informatica retirement? Is there a contract-renewal event driving urgency? | Sets the post-POC roadmap urgency and pricing posture. | 🟡 |
| S-05 | Does the POC need to produce a **Total-Cost-of-Ownership / Licence Savings Model** as a deliverable, or only a Fabric design? | Determines whether D-20-style cost model from SOW v2.1 stays. | 🔴 |
| S-06 | Is the **Power BI / Copilot / embedded-Salesforce** work from SOW v2.1 still in POC scope, or out (per "BI scope removed" decision)? | Massive scope swing — the v2.1 SOW gave that ~50% of effort. | 🔴 |

---

## 2. POC mapping selection & coverage

| # | Question | Why it matters | Sev |
|---|---|---|---|
| M-01 | Are the **6 jobs in the Excel inventory final**, or are they a starting point we can adjust to maximise demo coverage? E.g. swap one for a real-time SFDC CDC flow, or add a Sequence-Generator-heavy job. | Affects whether we can deliberately pick coverage of all FabricShift complexity tiers. | 🔴 |
| M-02 | Of the 600+ jobs in the broader estate, what's the **rough distribution across complexity tiers** (Simple / Medium / Complex / Very Complex)? Does Canon have any inventory of transformation types, SQL-override usage, PL/SQL calls, sequence generators, mapplets, etc.? | Lets us estimate the post-POC programme. We can also offer a **free inventory pass** of the whole IDMC export to anchor the partner-selection conversation. | 🟡 |
| M-03 | Are there **mapplets, parameterised mappings, reusable transformations** in the estate that are *not* represented in the 6 samples? | Mapplet handling is a known FabricShift-accelerator gap. If they exist, we should add coverage. | 🟡 |
| M-04 | Are there **real-time IDMC application-integration flows** (SFDC CDC, Salesforce Platform Events, REST/SOAP webservices) beyond the 2 Account queue-sync mappings? | We have evidence of queue-driven near-real-time; real streaming is a different architecture. | 🔴 |
| M-05 | Are there **PowerCenter mappings that load from non-Oracle sources** (flat files, mainframe, BPCS, web services)? The 6 samples are all Oracle-source. | The BPCS column names in XML #3 hint at a legacy source. | 🟡 |
| M-06 | Confirm **selection of the 2 FabricShift live-conversion demo mappings** (SOW §4.3 / SC-21). Recommended pair: **#6 (Simple) + #5 (Medium)** from the IDMC side. Acceptable? | Locks the live-demo scope. | 🔴 |

---

## 3. Target architecture commitments

| # | Question | Why it matters | Sev |
|---|---|---|---|
| T-01 | **Fabric Warehouse (T-SQL / Synapse-style tables) for Gold** — confirmed. Confirm also: **Bronze landing in Lakehouse (Delta) or Warehouse?** Both are technically fine; Lakehouse is the standard pattern. | Drives the storage layout and pipeline mechanics. | 🟡 |
| T-02 | **Fabric capacity SKU** — has Canon committed to F-SKU sizing yet (F64 is the typical minimum for Copilot + Direct Lake)? For a Warehouse-heavy ETL POC without BI, **F8 or F16 may suffice**. | Affects POC cost and partner sizing. | 🟡 |
| T-03 | **Orchestrator: ADF, Fabric Data Factory pipelines, or both?** Canon already named ADF in our session. Confirm whether the production target is ADF (mature, broader connector set) or Fabric DF (native, in-workspace). | Major architectural call. | 🔴 |
| T-04 | **Spark notebooks vs T-SQL stored procs vs Pipeline Dataflows Gen2** as the transformation engine for non-trivial logic. Recommendation: T-SQL Warehouse primarily; notebooks for jobs that genuinely need PySpark (none in the 6 samples). | Sets the developer skill profile and the FabricShift output target. | 🟡 |
| T-05 | **Oracle source connectivity**: SHIR (self-hosted IR), Fabric Mirroring for Oracle (when GA), or Oracle GoldenGate? For the POC, default = SHIR. Production target = Mirroring when GA. | Network and provisioning prerequisite. | 🔴 |
| T-06 | **Salesforce connectivity** for the 2 IDMC mappings: Fabric SFDC connector (Bulk API 2.0 / REST), Eventstream SFDC CDC source, or Azure Function calling REST? | Choice affects throughput and idempotency posture. | 🟡 |
| T-07 | **Security model** for the POC: service principal vs managed identity vs SQL auth on the Oracle source; OAuth vs JWT on SFDC. | Affects setup time and Canon dependencies. | 🟡 |
| T-08 | **Network path**: ExpressRoute, VPN, or public endpoints? | Drives SHIR placement and latency expectations. | 🔴 |
| T-09 | **Workspace topology**: one POC workspace, or split Dev / Test / Prod from day one? | Affects deployment scaffolding and CI/CD scope. | 🟢 |
| T-10 | **Git integration & CI/CD** in scope for POC (Fabric Git integration + deployment pipelines)? Useful as a partner-differentiation point. | If yes, add deliverable. | 🟡 |

---

## 4. Source environment readiness

| # | Question | Why it matters | Sev |
|---|---|---|---|
| E-01 | Confirm production EBS read-only credentials (the connection alias `PROJ4` referenced consistently across XMLs 1–4). | Blocker for POC start. | 🔴 |
| E-02 | Confirm production Oracle DW (`Datawarehouse` connection alias) is the target / lookup source for the 4 PowerCenter jobs, and that **read access to OBIA conformed dims (`W_*_D`)** is available. | Without this, no SIL mapping can run. | 🔴 |
| E-03 | Confirm Salesforce sandbox/prod access for upsert+update against `Account` on `External_ID__c`. | Blocker for IDMC mapping validation. | 🔴 |
| E-04 | Provide **DDL for the source Oracle views**: `XX_OIC_RVP_DB_QLIK_V`, `TAMS_QV_CUST_INFO`, and any view-of-view. | These views *are* the source logic — without them we can't validate end-to-end. | 🔴 |
| E-05 | Provide **source of the PL/SQL packages** used in XMLs #4 and #5/#6: `apps.xxtams_booking_download_pkg.{first_part_shipped_date, get_incl_in_booking_flag}` and `apps.XXTAMS_SFDC_UTIL_PKG.XXTAMS_SFDC_ACCOUNT_GPO`. | Hard blocker for those mappings unless we keep on Oracle. | 🔴 |
| E-06 | Provide DDL/snapshot of custom reference tables: `apps.XX_TAMS_TERRITORY_UPDATES` (queue), `apps.xxtams_dhc_data_load`, `apps.xxtams_max_account_info`, `xx_aso_opptrak_opportunities`. | Needed for source landing and reconciliation. | 🔴 |
| E-07 | Provide **Mapping Task** (`MT_*`) exports for the 2 IDMC mappings — schedule / parameter file / runtime overrides. | The DTEMPLATE alone doesn't carry the schedule. | 🔴 |
| E-08 | Provide **24-month sample data** (or row-count baselines) for each of the 6 jobs, so we can validate parity and size compute. | Needed for SC-22 reconciliation. | 🔴 |

---

## 5. Migration methodology — preserve, redesign, or modernise?

| # | Question | Why it matters | Sev |
|---|---|---|---|
| H-01 | **Preserve schema exactly** — confirmed. Confirm also: **preserve target table content** byte-for-byte against current Oracle DW (row counts + checksum match), or "business-equivalent" (column values reconciled but timestamps / surrogate keys may differ)? | Defines acceptance bar for SC-22. | 🔴 |
| H-02 | **Preserve current logic exactly, or modernise where obvious?** E.g. the inefficiencies in #6 (selecting 46 columns to use 1), or the at-most-once delivery in #5 — do we replicate as-is or fix? | If "exact", FabricShift produces faithful but inefficient output; if "modernise", we add review overhead but a better long-term codebase. | 🔴 |
| H-03 | **Hardcoded business filters** (10-camera list in XML #2, `attribute2 IN ('INT','IBC','SBG')` in #5, `ORGANIZATION_ID=83` in #4, etc.) — keep hardcoded or parameterise? | Affects future maintenance and accelerator output. | 🟡 |
| H-04 | **Migration sequencing strategy** for the 600+ jobs — by source-system grouping, by complexity tier, by business domain, or by dependency graph (build conformed dims first)? | Shapes the post-POC roadmap deliverable. | 🟡 |
| H-05 | Are there **operational SLAs** (run-windows, latency targets) on the current Informatica jobs that the Fabric replacements must meet? | Affects sizing and capacity planning. | 🟡 |

---

## 6. OBIA / dependency layer — the single biggest decision

| # | Question | Why it matters | Sev |
|---|---|---|---|
| O-01 | The OBIA conformed-dimension layer (`W_PARTY_D`, `W_CUSTOMER_ACCOUNT_D`, `W_INV_PRODUCT_D`, …) is referenced by SIL lookups in XMLs #2 and #4. **Pick the migration strategy for the dim layer**:<br>**(A) Inline-replace** lookups with direct EBS joins (drop OBIA dims).<br>**(B) Pre-migrate** the OBIA dim layer to Fabric Warehouse first (preserve current values).<br>**(C) Cross-DB read** from Oracle DW at runtime (POC short-cut; doesn't decom OBIA). | Drives the migration ordering for the entire 600+-job programme. Without this decision, the dependency graph is unknown. | 🔴 |
| O-02 | If (B): does Canon already have an OBIA-dim inventory + DDL we can use, or do we need to discover that as part of the programme? | Effort estimate hinges on this. | 🟡 |
| O-03 | If (A): are there documented business-rule differences between OBIA-conformed values and raw EBS values (e.g. name normalisation, dedup, hierarchy roll-up) that we'll need to re-implement? | The "ACCT:" prefix strip in XML #2 is an example — there are likely many more. | 🟡 |
| O-04 | Is the **Oracle DW itself** also being decommissioned at programme end (as OneLake + Warehouse take over), or kept as a long-term system? | Affects whether option (C) is viable beyond the POC. | 🔴 |

---

## 7. Custom code & PL/SQL

| # | Question | Why it matters | Sev |
|---|---|---|---|
| P-01 | **Inventory of all PL/SQL packages / functions / triggers** referenced by Informatica jobs across the 600+ estate. We've found 3 in the sample; the real count will be 10x-50x. | Needed for accurate migration estimate. The "keep on Oracle vs port to T-SQL" choice differs per function. | 🔴 |
| P-02 | Are any PL/SQL packages **invoked from Informatica only** (so they retire with the migration) vs **shared with EBS app code** (so they stay on Oracle)? | Determines port-or-stay. | 🟡 |
| P-03 | **Stored Procedure transformations** in PowerCenter — are any in scope for the broader estate? None in the 6 samples but common in OBIA. | Affects FabricShift coverage. | 🟡 |
| P-04 | **Java transformations** in PowerCenter? **Custom transformations**? **PowerExchange CDC**? | Hard to auto-convert; needs Canon awareness. | 🟡 |

---

## 8. Orchestration, scheduling, and dependencies

| # | Question | Why it matters | Sev |
|---|---|---|---|
| C-01 | What's the **current Informatica scheduling mechanism** — DAC, Control-M, native Informatica scheduler, OBIA Execution Plan, cron? | Drives the equivalent ADF / Fabric design. The XMLs show daily, 6-hourly, and ON-DEMAND patterns. | 🟡 |
| C-02 | **Dependency graph** between the 600+ jobs — does Canon maintain one (DAC / spreadsheet / runbook), or will we discover it? | The XML #4 ONDEMAND workflow proves there is an external orchestrator. | 🟡 |
| C-03 | **Restart / recovery semantics** today — when a job fails, what happens (manual restart, auto-retry, downstream skip, alert-only)? | Mirrors must be designed into the ADF target. | 🟡 |
| C-04 | **Monitoring & alerting** today — what tools, who's on-call, what's the runbook? | Sets the operational handover bar. | 🟢 |

---

## 9. Validation, reconciliation, acceptance criteria

| # | Question | Why it matters | Sev |
|---|---|---|---|
| V-01 | **Reconciliation method** for the 6 POC outputs: row-count match? checksum (column-by-column SUM/HASH)? business-validation sample? all three? | Defines SC-22 acceptance bar. | 🔴 |
| V-02 | Who in Canon **owns sign-off** on each of the 6 mapping reconciliations? (named individual per mapping) | Removes the "Canon SME" handwave. | 🟡 |
| V-03 | What level of **post-POC reconciliation evidence** is required to be considered audition-winning? Numeric tolerance? A presentation? A Canon-led validation run? | Sets the demo bar. | 🟡 |
| V-04 | Is a **parallel run** (Fabric + Informatica running side-by-side for N days) part of the POC, or only after partner selection? | Big effort delta. | 🟡 |

---

## 10. Team, timeline, commercials

| # | Question | Why it matters | Sev |
|---|---|---|---|
| K-01 | **POC duration** — keep at 6 weeks (per v2.1)? Compressed to 4 if BI scope is dropped? Or stretched to 8 if we add inventory-wide IDMC assessment? | Material to pricing. | 🔴 |
| K-02 | **Commercial model** — fixed-price (Sutherland's preference), T&M, or capped T&M? Canon's preference? | Drives commercial proposal shape. | 🔴 |
| K-03 | **On-site cadence** — keep 3 visits (kick-off, mid-POC, final demo)? Or fully remote? | Affects pricing + relationship. | 🟢 |
| K-04 | **Team size we can quote against** — has Canon set a maximum partner cost ceiling for the POC? | Sets the team profile (lean expert vs broader bench). | 🟡 |
| K-05 | If we win the post-POC programme, is the commercial model **fixed-price-per-mapping**, **monthly-team**, **outcome-based**, or other? | Lets us position the POC pricing as loss-leader if we want. | 🟡 |
| K-06 | **Liability / IP terms** for the FabricShift accelerator — Canon retains licence to generated Fabric artifacts (yes), Sutherland retains accelerator IP (yes), open-source posture? | Standard but worth nailing now. | 🟢 |

---

## 11. Future-state (decommission) plan — POC deliverable

| # | Question | Why it matters | Sev |
|---|---|---|---|
| F-01 | Is the **decommissioning plan** (sequence, cut-over strategy, run-parallel period, Informatica final-shutdown date) a POC deliverable, or post-POC? | Differentiates Sutherland's bid. | 🟡 |
| F-02 | Is the **target Fabric reference architecture for the full estate** a POC deliverable? (Diagram + workspace layout + naming conventions + CI/CD + security model.) | High partner-audition value. | 🟡 |
| F-03 | Is the **wave plan** (e.g. Wave 1 = 50 Simple jobs in 8 weeks, Wave 2 = 200 Medium in 16 weeks, Wave 3 = Complex…) part of the POC? | This is what differentiates audition-winners. | 🔴 |
| F-04 | Is the **licence-savings model** comparing current Informatica annual licence + maintenance + Oracle DW costs vs target Fabric F-SKU annualised a POC deliverable? Canon Procurement to provide current numbers. | Required for the CFO conversation. | 🔴 |

---

## 12. Governance & operational handoff

| # | Question | Why it matters | Sev |
|---|---|---|---|
| G-01 | **Steering committee cadence** during POC — weekly, biweekly, only mid-POC + final? | Standard SOW field. | 🟢 |
| G-02 | **Internal Canon stakeholders** — named owners for: IT lead, EBS DBA, OBIA admin, SF admin, Finance SME, Integration lead, IDMC owner, Procurement. | Required for the dependencies table in the SOW. | 🟡 |
| G-03 | Will Canon **embed engineers** alongside the POC team for skills-transfer, or treat it as black-box delivery? | Affects pricing and post-POC continuity. | 🟡 |
| G-04 | **NDA / data-handling** — is the source IDMC export / EBS sample data Confidential / Restricted? Any data-residency requirements (US-only)? | Determines compute region for Fabric capacity. | 🟢 |

---

## 13. Hot-spot summary — the **8 questions** Sutherland must get answered before SOW lock

If we can only ask Canon a short list, these are the ones that change the SOW shape the most:

1. **S-02** — Partner-selection scoring rubric (so we know what to optimise for in the demo).
2. **S-06** — Is BI / Copilot / Salesforce-embedded scope in or out? (50%-effort swing.)
3. **M-01** — Are the 6 mappings final, or can we adjust for coverage breadth?
4. **O-01** — OBIA conformed-dim migration strategy A/B/C (the single biggest architectural decision).
5. **H-01 / H-02** — Preserve-exact vs business-equivalent vs modernise.
6. **T-03 + T-05** — ADF vs Fabric DF, and Oracle source path (SHIR / Mirroring / GG).
7. **K-01 + K-02** — Duration and commercial model.
8. **F-03 + F-04** — Are wave plan + licence-savings model POC deliverables?

Get answers (or explicit assumptions documented) to those 8 and the SOW writes itself in 1–2 days. The rest can default to reasonable assumptions noted in the SOW.

---

*Compiled by: Fabric Solution Architect view · Status: Draft, pending Canon discovery alignment*
