# POC Remaining Scope — What's Left After the Showpad

**Last updated:** 2026-05-15
**Purpose:** Honest accounting of what the **showpad** has built vs what the **5-week SOW POC engagement** still needs to deliver. The showpad is the tool we'll use during the POC. The POC itself is the customer-facing engagement that's still to start.

> **One-line summary:** The showpad gets us ~40–50% of the POC's value (the tool + IaC). The other 50–60% is deployment, real-data validation, SME sign-off, and the formal programme-level deliverables (wave plan, savings model, estate assessment) — none of which can happen until Canon provisions access.

---

## 📊 At a glance

| Layer | What "complete" means | Status |
|---|---|---|
| **Showpad (the tool)** | Engineer drops Informatica XML or IDMC DTEMPLATE → gets runnable Fabric notebook + ADF pipeline + Function App (IDMC) + test runner + DDL + audit trail | ✅ **8 of 8 mappings (100%)** — PowerCenter + IDMC Phase 2 complete |
| **Infra-as-Code** | Bicep + DEV_SETUP runbook to provision the Azure dev environment one command | ✅ **Done** (`showpad/infra/`) |
| **POC engagement (SOW v3.2 Weeks 0–5)** | Real Canon environment · live Oracle EBS extraction · real Fabric workspace · Canon SME validation · 100% reconciliation against current Oracle DW · D-04 estate assessment · D-08 wave plan · D-09 savings model · Canon sign-off | ❌ **Not started** — gated on Canon provisioning |

---

## 🧭 What's actually left — three buckets

This is the honest "what's left to deliver the POC" framing. Use this in steering meetings instead of the deliverables-list (which can mask the real risk).

### 🪣 Bucket 1 — Deployment plumbing (~2–3 days · low risk)

Mechanical work. Risk is naming-mismatch and credential-config fiddling on first deploy.

- Canon provisions Fabric capacity + workspace (Canon-side, NW-01)
- Run `infra/main.bicep` → Function App + ADF + Key Vault + roles provisioned
- Create the 4 ADF linked services manually (`LS_AzureFunction_SfdcWriter`, `LS_Oracle_EBS`, `LS_Fabric_Workspace`, `LS_KeyVault`) — no first-party Bicep for these yet
- Deploy each mapping's bundle: Function App (`func azure functionapp publish`), Warehouse DDL, notebooks to Fabric, pipeline JSON to ADF
- Replace `<TODO: notebook id>` / `<TODO: workspace id>` placeholders in the pipeline JSON after notebooks are uploaded

### 🪣 Bucket 2 — Real-data validation (~3–5 days per mapping · **this is the real risk**)

Most of the bugs in any migration live here. The code passes static checks; running it against real data is the moment of truth.

- **Oracle EBS extracts actually work** — auth, network reachability, SCN/timestamp watermarks, NLS settings, CLOB handling
- **Generated PySpark logic matches Informatica output row-for-row** on real data — test runner's job, never run against real data yet
- **SFDC writer auth works** with Canon's Connected App, handles rate limits, retries on transient 503s
- **Queue-drain success-key scoping behaves correctly** under partial-failure scenarios (some rows succeed, some don't)
- **Schedule drift** — does the 5-min ADF tumbling window actually match IDMC's polling cadence?
- **OBIA conformed-dim joins** resolve correctly when Canon's dim strategy decision (Q-01) lands
- **PL/SQL packages** (NW-09) — kept on Oracle for POC; need to confirm Fabric notebooks can call them via JDBC

### 🪣 Bucket 3 — Programme-level deliverables (~14 PD · need Canon inputs)

These are the formal documents the Steering Committee signs off on. They're blocked on Canon inputs more than on engineering.

- **D-04 IDMC Estate Assessment** — needs NW-07 (full IDMC export under NDA)
- **D-08 Migration Wave Plan** — needs D-04 + effort calibration from real POC builds
- **D-09 Licence Savings Model** — needs NW-17 (Canon Procurement actuals for current Informatica + Oracle DW run-rate)
- **D-13 Accelerator Suite Automation Report** — needs measurement against real estate
- **D-07 Solution Architecture approval** — drafted; needs Canon IT lead sign-off (SC-20)

### 🪣 Out-of-scope for POC (explicit · called out in SOW)

- **Production cutover plan** — parallel-run strategy, switch-over rollback, monitoring runbooks
- **Production streaming upgrade** for IDMC (D-07 option) — Eventstream + Event Hub + Oracle CDC
- **Network hardening** — Private Endpoints, VNet integration, public-endpoint lockdown
- **Application Insights / alerting / paging**
- **Migration of the 594+ remaining jobs** — wave plan is the *plan*, not the execution

---

## 👥 Roles required — Sutherland side

Maths: 5 weeks × 5 days = 25 working days per 1.0 FTE. Effort below is honest FTE × 25, not aspirational.

| Role | FTE | In-POC effort (PD) | What they own |
|---|---|---|---|
| **Solution Architect** | 0.5 | 12.5 | D-07 architecture, OBIA dim strategy decision, Canon IT engagement, mid-POC + final demo |
| **Data Engineering Lead** | 1.0 | 25 | Mapping #1–#4 build & recon, real-data validation, residual review |
| **Data Engineer (support)** | 0.5 | 12.5 | Pair with Lead on mappings, Function App SFDC testing, recon evidence pack |
| **Accelerator/Tooling Lead** | 0.5 | 12.5 | FabricShift live conversion #5 + #6, pattern extensions if needed, D-13 measurement |
| **Azure Platform Engineer** | 0.3 | 7.5 | Bicep deploy, ADF linked services, Function App publish, KV/IAM, Bucket 1 plumbing |
| **QA / Recon Engineer** | 0.5 | 12.5 | Recon SQL execution, sample audit, SC-04 SME interview support, D-06 pack |
| **Delivery Manager** | 0.2 | 5 | Weekly cadence, Steering co-ord, blocker escalation, D-12 open-questions tracking |
| **Programme/Estate Analyst** (shared) | 0.3 | 7.5 | D-04 estate classification, D-08 wave plan, D-09 savings model |
| **In-POC subtotal** | — | **~95 PD** | Weeks 0–5 execution |
| **Pre-POC mobilisation** | — | ~8 PD | W-1: SOW kick-off, environment access requests, Bicep dry-run, demo prep |
| **Post-POC handover** | — | ~7 PD | Week 6: code repo handover, KT session, transition deck, retro |
| **Total** | — | **~110 PD** | Matches SOW v3.2 §14 envelope |

This reconciles with the **~68 PD workstream estimate** below: the ~95 PD in-POC roles include ~27 PD of oversight, governance, demo prep, recon audit, and inter-team coordination that aren't itemised as discrete workstream lines.

---

## 👥 Roles required — Canon side

These people *must* be named and available, or the corresponding workstreams stall. The single biggest predictor of POC success.

| Canon role | Time commitment | What they unblock |
|---|---|---|
| **Technical POC Lead** (named SPOC) | 4–6 hrs/week × 5 weeks (~25 hrs) | NW-12 · single throat-to-choke. Without this role every blocker fans out |
| **Azure Admin** | 1 day Week 0 + 2 hrs/week after (~12 hrs) | NW-02 · subscription, RG, Bicep deploy permission, AAD POC group (NW-11) |
| **IT Lead / Architect (decision-maker)** | 4 hrs Week 0 + 1 hr/week + mid-POC + final (~12 hrs) | NW-01 (Fabric capacity), D-07 approval (SC-20), SC-23 confirmation |
| **Oracle DBA** | 2 days Week 0 + 2 days across W1–W2 troubleshooting + ad-hoc (~4 days total) | NW-04, NW-05, NW-08, NW-09, NW-10 · real-data extracts will need DBA pairing on NLS/CLOB/watermark issues |
| **Salesforce Admin** | 4 hrs Week 0 + 4 hrs Week 1 (Connected App debug) | NW-06 · sandbox/prod creds, Connected App OAuth scopes, IP allowlist for Function App |
| **Integration Lead / IDMC owner** | 1 day Week 0 + 2 hrs/week (~15 hrs) | NW-07 (full IDMC export under NDA), NW-13 (mapping task exports #5 + #6) |
| **Network/Security Engineer** | 4 hrs Week 0 + on-call W1 | NW-03 (SHIR if private connectivity), firewall, Oracle EBS reachability from Azure |
| **Finance / Procurement SME** | 2–4 hrs Week 2–3 | NW-17 · current Informatica + Oracle DW run-rate for D-09 |
| **Business SME — one per mapping** (Finance / Sales Ops / Customer Master) | **4–6 hrs per mapping** for sign-off (prep + walkthrough + sample review + written approval) — total ~30 hrs across 6 mappings | NW-16 · SC-04 — without this, recon is technically green but business-wise unsigned. **Most under-estimated Canon dependency.** |
| **Steering Committee** (CFO delegate, IT VP, Integration lead) | Mid-POC checkpoint (W3, 2 hrs) + Final demo (W5, half day) | Approve D-07, D-08, programme go/no-go (SC-17, SC-18) |
| **Optional: Canon engineer for pair-build** | 1 day in W5 | NW-19, SC-22 — evidence Canon can own post-POC |

---

## 📋 SOW v3.2 deliverables — current status

### Technical deliverables

| # | Deliverable | Showpad equivalent | Engagement gap | Status |
|---|---|---|---|---|
| **D-01** | Fabric workspace with Bronze + Gold populated | DDL + notebooks generated | Need real workspace + real data | ❌ |
| **D-02** | 6 ADF pipelines with reconciliation evidence | Pipeline JSON generated for all 8 mappings | Deploy + run against real Oracle DW | ❌ |
| **D-03** | OneLake audit tables (IDMC queue + PowerCenter run history) | `recon_results.ddl.sql` + `sfdc_writer_audit_log` emitted | Deploy + capture real runs | ❌ |
| **D-10** | Accelerator live-conversion packages for #5 + #6 | ✅ Shows live conversion · IDMC Phase 2 bundle (Function App + 4-stage ADF chain) generated | Need real Fabric workspace to deploy | ⚠️ Code ready, deployment pending |
| **D-11** | Code repo (Git) | ZIP bundle downloadable per mapping | Canon-owned Git repo with all artifacts committed + CI scaffold | ❌ |
| **D-13** | Accelerator Suite Automation Report | Per-module structure emitted | **Measure** automation rate against Canon's 600+-job estate (needs NW-07) | ❌ |

### Documentation deliverables

| # | Deliverable | Showpad equivalent | Engagement gap | Status |
|---|---|---|---|---|
| **D-04** | IDMC Estate Assessment Report | n/a | Needs full IDMC export · inventory across 150–200 jobs · classify · forecast | ❌ |
| **D-05** | Per-mapping technical specs + lineage | ✅ Generated per mapping (visible in Conversion Report tab) | Consolidate + format for stakeholder distribution | ⚠️ |
| **D-06** | Reconciliation evidence pack | Test runner + recon SQL generated | Actual recon runs · Canon SME sign-off per mapping (SC-04) | ❌ |
| **D-07** | Solution Architecture + Production Recommendations | Drafted · IDMC polling vs streaming decision rationale documented | Formal Canon IT lead approval (SC-20) | ⚠️ |
| **D-08** | Migration Wave Plan (594+ jobs) | Not built | Needs estate inventory (D-04 prereq) + effort calibration + Steering approval | ❌ |
| **D-09** | Licence Savings Model | Not built | Needs NW-17 (Canon Procurement actuals) | ❌ |
| **D-12** | Open-questions closure log | Tracked in `Pre_SOW_Open_Questions.md` | Close each item via Canon answers in Week 1 | ⚠️ |

---

## ✅ Success criteria — status

### Track 1 — PowerCenter Migration

| SC | Criterion | Status |
|---|---|---|
| SC-01 | All 6 target tables built in Fabric Warehouse | ⚠️ DDL generated, not deployed |
| SC-02 | Row counts match Oracle DW, 24-month sample, variance = 0% | ❌ No live access |
| SC-03 | Column-level checksums match | ❌ |
| SC-04 | Canon Finance SME validates 10 random rows per mapping | ❌ No SME engagement yet |
| SC-05 | Each pipeline schedulable in ADF on matching cadence | ⚠️ Trigger JSON generated |

### Track 2 — IDMC Migration

**Architecture decision:** POC matches Canon's current IDMC pattern — 5-min polling (ADF tumbling-window trigger). Stage 2 Azure Function performs the SFDC write and returns `successful_external_ids`; Stage 3 Oracle Script DELETEs the queue scoped to those keys. This is the **at-least-once** upgrade over IDMC's current at-most-once behaviour. True event-driven streaming (Eventstream + Event Hub + Oracle CDC) is **out of POC scope** — documented as the production upgrade path in D-07.

| SC | Criterion | Status |
|---|---|---|
| SC-06 | 7-day parallel-run reconciliation against current IDMC | ❌ Needs live access |
| SC-07 | Idempotency replay produces zero duplicate SFDC records | ❌ Needs live access |
| SC-08 | End-to-end latency P95 < 5 min · matches current polling SLA | ❌ Needs live access |
| SC-09 | Queue-drain integrity (100% success drained, 0% failure drained) | ⚠️ Pattern implemented (Stage 3 scoped to Stage 2 output) · needs real run validation |

### Track 3 — Accelerator Suite

| SC | Criterion | Status |
|---|---|---|
| SC-10 | Accelerator live-converts mappings #5 + #6 | ✅ Live conversion works for both PC and IDMC |
| SC-11 | Generated pipelines reconcile against original IDMC output | ❌ Needs live access |
| SC-12 | Measured automation rate published (D-13) | ❌ Needs measurement against real estate |
| SC-13 | Engineer residual visible — Canon SMEs see what needed manual work | ✅ |
| SC-14 | Per-mapping technical specs + lineage generated | ✅ |

### Track 4 — Estate Assessment

| SC | Criterion | Status |
|---|---|---|
| SC-15 | Full IDMC estate classified by complexity tier | ❌ Needs NW-07 |
| SC-16 | Per-tier programme effort forecast | ❌ Needs SC-15 |

### Track 5 — Programme Artefacts

| SC | Criterion | Status |
|---|---|---|
| SC-17 | Migration Wave Plan delivered + Steering approved | ❌ |
| SC-18 | Licence Savings Model + CFO delegate reviewed | ❌ |

### Cross-cutting

| SC | Criterion | Status |
|---|---|---|
| SC-19 | All 6 pipelines pass live runs in Week 5 demo | ❌ |
| SC-20 | D-07 Solution Architecture approved by Canon IT | ⚠️ Drafted |
| SC-21 | Full code repo handed over | ⚠️ ZIP bundles emit; formal repo pending |

### Should-Have

| SC | Criterion | Status |
|---|---|---|
| SC-22 | Canon engineer pair-builds a 7th mapping live in Week 5 | ❌ |
| SC-23 | Canon IT confirms architecture implementable post-POC | ❌ |
| SC-24 | Canon-owned Git repo with CI/CD scaffold | ❌ |

---

## 📞 Canon dependencies — checklist

### Week 0 (12 items — all pending)

| # | Item | Owner role | Status |
|---|---|---|---|
| NW-01 | Fabric capacity (F16) with Sutherland contributors | IT Lead | ❌ |
| NW-02 | Azure RG + Functions + Key Vault (or run our Bicep) | Azure Admin | ❌ |
| NW-03 | SHIR VM (if private connectivity required) | Network Eng | ❌ |
| NW-04 | EBS production read-only credentials (`PROJ4`) | Oracle DBA | ❌ |
| NW-05 | Oracle DW read-only credentials | Oracle DBA | ❌ |
| NW-06 | Salesforce sandbox + prod credentials + Connected App | SF Admin | ❌ |
| NW-07 | **Full IDMC project export under NDA** | Integration Lead | ❌ |
| NW-08 | Custom Oracle view DDL | Oracle DBA | ❌ |
| NW-09 | **PL/SQL package source** | Oracle DBA | ❌ |
| NW-10 | Custom reference-table DDL | Oracle DBA | ❌ |
| NW-11 | Azure AD POC user group | IT Lead | ❌ |
| NW-12 | Named Technical POC Lead | IT Mgmt | ❌ |

### During POC (7 items)

| # | Item | When | Owner role | Status |
|---|---|---|---|---|
| NW-13 | IDMC Mapping Task exports (#5 + #6) | W1 | Integration Lead | ❌ |
| NW-14 | OBIA conformed-dim strategy decision | W1 | IT Lead + Data Architect | ❌ |
| NW-15 | Surrogate-key continuity decision | W1 | IT Lead | ❌ |
| NW-16 | Business sign-off contact per mapping | W1 | POC Lead | ❌ |
| NW-17 | Current Informatica + Oracle DW run-rate | W3 | Finance/Procurement | ❌ |
| NW-18 | Steering attendance (mid-POC + final demo) | W3, W5 | Steering | ❌ |
| NW-19 | Optional Canon engineer for pair-build | W5 | POC Lead | ❌ |

---

## 💰 Effort estimate

| Workstream | Effort (PD) | Critical path |
|---|---|---|
| Bicep deploy + connectivity validation + linked services | 3 PD | Week 0 |
| Mapping conversion + real reconciliation × 6 | 25 PD | Weeks 1–3 |
| Pattern library extensions if estate hits new patterns (Aggregator, Joiner, Sorter, Router, Sequence covered already; mapplets, normalizer still gaps) | 6 PD | Week 1–3 contingent |
| D-04 Estate Assessment Report | 4 PD | Week 2 |
| D-07 Solution Architecture finalisation | 2 PD | Week 4 |
| D-08 Migration Wave Plan | 5 PD | Week 4–5 |
| D-09 Licence Savings Model | 3 PD | Week 4 |
| D-13 Automation Report (measured) | 2 PD | Week 5 |
| Reconciliation evidence pack + SME sign-offs | 4 PD | Weeks 2–5 |
| Live conversion demo prep + Week 5 demo execution | 3 PD | Week 5 |
| Mid-POC + Final demo + handover | 2 PD | Weeks 3, 5 |
| Contingency (~15%) | 9 PD | Spread |
| **Total** | **~68 PD** | 5 weeks |

(Down ~6 PD from previous estimate because IDMC parser, Phase 2 patterns, and infra IaC are now done.)

---

## 🛑 Critical-path blockers (priority order)

1. **Canon environment provisioning (NW-01 through NW-12)** — #1 blocker. Nothing real happens without these.
2. **Named Canon Technical POC Lead (NW-12)** — without a single SPOC, every blocker fans out. Get this name in writing.
3. **Canon Procurement input (NW-17)** for D-09. Historically slow — engage in Week 1, not Week 3.
4. **OBIA dim strategy decision (NW-14)** — affects every SIL mapping conversion. Default to cross-DB read if not decided by Week 1 end.
5. **Business SME availability for per-mapping sign-off (NW-16, SC-04)** — POC closes weak without this evidence even if all the tech works.

---

## ⚠️ Risks to completion

| Risk | Likelihood | Impact | Mitigation |
|---|---|---|---|
| Canon delays Week 0 provisioning beyond Day 3 of Week 1 | Med | High | Synthetic-data fallback for build · invalidates SC-01–04 until real data lands |
| Real Oracle EBS extracts fail (network, NLS, CLOB, watermarks) on first try | High | Med | Reserve 2 days in Week 1 for connectivity + smoke; this is the highest probability Bucket-2 risk |
| Canon estate has transformations beyond current coverage (mapplets, normalizer) | Med | Med | Phase 2 patterns already in · escalate honestly via residual cards · 6 PD contingency |
| PL/SQL package source not provided (NW-09) | Med | Med | Keep PL/SQL on Oracle for POC · re-implementation post-POC |
| Canon Procurement doesn't deliver actuals by Week 4 | Med | Med | D-09 ships with industry-benchmark ranges + caveat |
| Canon SMEs unavailable for per-mapping sign-off | Med | High | Escalate immediately · POC closes weak without SC-04 evidence |
| IDMC export incomplete (POC mappings only, not full estate) | Med | High | D-04 reduced to sample-based estimate with confidence interval |
| Function App auth to SFDC fails on Canon's Connected App (scopes, IP allowlist) | Med | Med | Engage SF Admin (NW-06) in Week 0, not Week 2 |

---

## 🎯 Net summary

**Showpad + IaC work done:**
- 8 of 8 mappings (100% coverage) for both PowerCenter XML and IDMC DTEMPLATE
- IDMC Phase 2: production-grade Azure Function App + 4-stage ADF chain (success-key scoped queue drain)
- Bicep + DEV_SETUP runbook for the Azure dev environment
- All 13 SOW deliverables have a generator inside the tool (where applicable)
- Demo guide, technical findings, SOW v3.2, pattern roadmap, infra docs — all artifacts exist

**POC engagement work remaining (~68 PD):**
- **Bucket 1 (3 PD)** — deployment plumbing once Canon provisions
- **Bucket 2 (~30 PD)** — real-data validation × 6 mappings + Function App live test + SME sign-offs
- **Bucket 3 (~14 PD)** — D-04, D-07 approval, D-08, D-09, D-13 formal deliverables (need Canon inputs)
- **Demos + handover (~5 PD)**
- **Contingency (~9 PD)**

**What Canon would see if we went into a real POC Week 1 tomorrow:**
- ✅ Fully-operational converter for PC + IDMC · evidence-grounded narratives · HITL audit trail
- ✅ 8-tier test framework that runs in the ADF pipeline
- ✅ One-command Bicep to stand up the Azure side
- ✅ Production-grade IDMC pattern (Function App + scoped queue drain) — strict upgrade over current at-most-once behaviour
- ❌ Real reconciliation against Canon data (needs access)
- ❌ Programme-level wave plan + savings model (needs estate inventory + procurement numbers)
- ❌ Canon SME sign-offs (needs named SMEs)

**The showpad proves the capability. The POC engagement proves the delivery.**

---

*Pair this document with [`pattern_library_roadmap.md`](pattern_library_roadmap.md) for the engineering view of conversion coverage, and [`infra/DEV_SETUP.md`](infra/DEV_SETUP.md) for the deployment runbook.*
