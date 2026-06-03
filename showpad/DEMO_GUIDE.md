# FabricShift Lite — Demo Guide

**Audience:** Canon Medical Systems USA (or any Informatica → Fabric migration prospect)
**Duration:** 22–25 minutes live · 30 min with Q&A · IDMC segment adds ~2.5 min vs PowerCenter-only flow
**Format:** Live, screen-shared. Browser (Chrome / Edge) + terminal for the start.
**Goal:** Customer leaves convinced that (1) Fabric replaces Informatica at parity, (2) Sutherland's tooling does the heavy lifting, and (3) the engineer stays in the driver's seat.

---

## 🎯 The foundational promise — lead with this, return to it

> **"Your source stays the same. Your target schema stays the same. Your business logic stays the same. We replace the middleware — Informatica becomes Fabric. We don't touch what works."**

Everything else in the demo is a proof of this promise. State it at minute 1. Reinforce it after every capability. Close the demo by restating it.

### What stays the same vs what changes — the one-slide picture

| Layer | Before (today) | After (Fabric) | Status |
|---|---|---|---|
| Source — Oracle EBS R12.1.1 | Read by Informatica | Read by Fabric Data Factory + SHIR | **same schema, same data, untouched** |
| EBS reference tables (`MTL_PARAMETERS`, `HZ_*`, custom) | On Oracle | On Oracle (POC) / migrated later | **same** |
| Oracle PL/SQL packages | On Oracle | On Oracle (POC) / T-SQL post-POC | **same behaviour during POC** |
| OBIA conformed-dim layer (`W_*_D`) | Oracle DW | Cross-DB read (POC) / pre-migrated (production) | **same values, location moves later** |
| **Target DDL** (`WC_*`, `F_*`, `_FS`, `_D` tables) | Oracle DW | Fabric Warehouse | **column-for-column preserved · type-mapped 1:1** |
| **Target data values** | Oracle DW output | Fabric Warehouse output | **reconciled at 100% via the test runner** |
| Schedule / cadence | PowerCenter scheduler | ADF tumbling-window triggers | **preserved (daily / 6h / 5min / on-demand)** |
| Load semantics | Truncate+Insert, MERGE, etc. | Same — emitted faithfully | **preserved** |
| **ETL middleware** | Informatica PowerCenter + IDMC | Fabric Data Factory + PySpark notebooks | **THIS is what changes** |
| Orchestrator | PowerCenter / OBIA Execution Plan / DAC | Azure Data Factory | **modernised** |
| Compute platform | Informatica server + Oracle DW server | Fabric F-SKU capacity | **modernised** |
| Licence + maintenance | Informatica + Oracle DW | Fabric F-SKU | **eliminated / consolidated** |

### Three nuances to acknowledge (don't hide them — call them out)

1. **Oracle DW eventually retires.** Schema parity is preserved throughout. The *physical store* moves from Oracle DW → Fabric Warehouse over the wave plan. Downstream consumers cut over progressively.
2. **Surrogate-key values** — open decision per SOW Q-05. POC defaults to fresh `IDENTITY`. Production strategy locked with Canon Dev. Worth a slide if asked.
3. **PL/SQL behaviour parity** — guaranteed during POC (calls stay on Oracle). Re-implementation in T-SQL is post-POC and we test it against Oracle output before cutover.

---

## ✅ Pre-flight checklist — 5 minutes before the demo

### 1. Server health

```powershell
cd c:\LalithAI\Canon\showpad
python -m uvicorn web.app:app --port 8000 --reload
```

You should see `Uvicorn running on http://127.0.0.1:8000`.

### 2. Browser ready

Open <http://localhost:8000> · hard-refresh (Ctrl+Shift+R) to flush any cache · confirm the upload zone is visible.

### 3. Files within reach

Have these XMLs open in a file explorer tab so you can drag them onto the page quickly:

| Demo slot | File | Why |
|---|---|---|
| **Warm-up (Simple PowerCenter)** | `docs/Informatica Wf XML/.../Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V.XML` | Cleanest possible flow, 0 residuals — set the rhythm |
| **Showcase (Medium PowerCenter)** | `docs/Informatica Wf XML/.../TAMS_SDE_ORA_CUSTATTRFact.XML` | Real OBIA-pattern with 8 derivations, mapping variable, 2 lookups — the centerpiece |
| **Multi-mapping PowerCenter** | `docs/Informatica Wf XML/.../wf_Sales_Backlog_lines.XML` | 2 mappings (SDE+SIL) in one file — proves multi-mapping handling |
| **IDMC near-real-time (Simple)** | `docs/M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC/.../*.DTEMPLATE.zip` | IDMC DTEMPLATE format · Source → Lookup → Filter → SFDC Update + Oracle queue Delete · 5 transformation types in one mapping · proves same toolchain handles a completely different file format |
| **IDMC near-real-time (Medium)** | `docs/M_CMSU_ACCOUNTS_ORACLE_TO_SFDC/.../*.DTEMPLATE.zip` | 5,718-char source query · 39-field SFDC Upsert · queue-drain Post SQL · the stress-test for the IDMC pattern |
| **Complex stretch (optional)** | `docs/Informatica Wf XML/.../Custom_SDE_ECBillingDimension.XML` | OBIA-dim lookup flagged + ACCT prefix derivation — shows residual flagging |

### 4. Recovery tools

- A second tab on <https://mermaid.live> in case diagram renders fail
- The conversion report file path (`showpad/output/TAMS_SDE_ORA_CUSTATTRFact_report.md`) printed somewhere — fallback content if browser misbehaves

### 5. Mental warm-up

Practise saying the foundational promise (above) out loud once before the customer joins.

---

## 🎬 The 22-minute demo flow

### [0:00 – 1:30] · Open with the promise

**Show:** Whatever slide deck you have OR just the showpad landing page.

**Say:**
> "Canon's 600+ Informatica jobs need to move to Fabric. The fear with any migration of this size is — *will my downstream stuff still work?*
>
> Our answer is: it has to. So we built this — FabricShift. It takes an Informatica metadata file and produces everything you need to run the same logic, on Fabric, against your same source, writing to a target with the same schema. The middleware changes. Nothing else.
>
> Three things you'll see in the next 20 minutes:
> 1. We convert the code automatically
> 2. We capture the engineer's design decisions as an audit trail
> 3. We deliver a test plan that proves the new pipeline matches the old one at row + column level
>
> Let me show you with one of your actual mappings."

### [1:30 – 2:30] · The warm-up

**Show:** Drag `Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V.XML` onto the drop zone.

**Say (while it parses — <1 second):**
> "One of your simpler jobs. Daily refresh, a custom Oracle view to a warehouse table. No transformations. Watch what the tool produced in under a second."

**Walk briefly through:**
- The overview cards: source, target, schedule, complexity
- The pipeline diagram (Source → SQ → Expression → Target)
- The Fabric redesign diagram side-by-side
- One open of the **Main Notebook tab** — just to show it's real PySpark, not a JSON blob

**Say:**
> "Simple in, simple out. But this is **not** the impressive one. Let me show you the OBIA SDE pattern, which is what most of your estate looks like."

### [2:30 – 9:30] · The showcase (centrepiece — 7 minutes)

**Show:** Drag `TAMS_SDE_ORA_CUSTATTRFact.XML` onto the drop zone. New page populates in 1 second.

**Walk through, top-to-bottom:**

**(a) Overview cards** *(30 sec)*

> "63-column source view, 68-column target fact-staging table. `PROJ4` source connection, `Datawarehouse` target — we read those from the session XML. Six-hour cadence. One mapping variable `$$DATASOURCE_NUM_ID` which we'll wire to a pipeline parameter."

Point at the **Medium tier** badge. *"Auto-classified."*

**(b) Business narrative panel** *(1 min)* — **the credibility moment**

> "Before we look at the code, here's what the tool understands about this mapping — and equally important, what it doesn't.
>
> The auto-generated narrative says it's an OBIA Source-Dependent Extract; the `_FS` suffix means fact-staging; the source is a custom view that denormalises EBS Trading Community Architecture tables; 6-hour cadence is faster than typical, suggesting downstream reports need intra-day freshness.
>
> Now scroll down to the amber panel — these are the **Canon-specific terms we found but don't pretend to know**: `TAMS`, `IB`, `XE`. The tool **flags** them. It doesn't guess. Your team confirms what they mean — and once you give us a glossary CSV, those flags get replaced with the confirmed meanings."

**Say the key sentence:**
> "This is the difference between an AI tool that hallucinates and a tool that grounds itself in evidence. Every claim cites the XML or public OBIA conventions. Every Canon-specific item is flagged for your SME to validate, not invented."

**(c) Transformation cards** *(2 min)*

Expand `EXP_TAMS_QV_CUST_INFO`. Show the three confidence tiers:

> "Per-transformation. This expression has 7 derivations. Here's what the tool knows for certain — OBIA composite keys, OBIA audit timestamps, the mapping variable. Here's what it inferred from the SQL evidence — a substring-parse that splits an encoded multi-part identifier. Here's what's flagged for your SME."

Scroll the "Key derivations / SQL" subsection:

> "These are the actual expression bodies from your XML — `TO_CHAR(CUSTOMER_ACCT_SITE_ID) || '~' || TO_CHAR(ACCOUNT_NUMBER)` for the OBIA composite key. We don't paraphrase. We extract."

**(d) Diagrams** *(1 min)*

> "Two diagrams. Left: your current Informatica pipeline. Right: how this same mapping will look in Fabric — Oracle EBS through SHIR, into ADF with the 6-hour trigger, into Lakehouse Bronze, transformed by a Fabric notebook, into Fabric Warehouse Gold. Same source. Same target schema. Different middleware."

**(e) Engineer review** *(2 min — Phase B-1 / HITL moment)*

> "This is the human-in-the-loop part. The tool detected 3 items worth your engineer's attention.
>
> Each card has the tool's recommended default — see the green callout — with the **reasoning** for that recommendation given THIS mapping's context. For example: this is a 6-hour batch with no fact-measure inflation risk, so `Use Any Value` is fine. If it were a 5-minute queue-driven flow, the tool would recommend `First Match` instead — context-aware."

**Demonstrate the override flow:**
- Fill in your name in "Engineer"
- Change one multi-match radio button to `First Match`
- Write a rationale: "Customer is moving to sub-hourly cadence in Wave 2 — pre-empt non-determinism."
- Add an approver name
- Click **🔁 Apply & regenerate**

> "Watch what happens to the generated code."

Open the **Main Notebook** tab, scroll to the lookup cell:

> "Before this was a `LEFT JOIN`. Now there's a `Window` + `row_number()` deduplication ahead of it. The radio button changed the actual emitted code — 11 lines of different PySpark. And — scroll to the top of the notebook — the audit trail is embedded in the markdown header. Engineer name, approver name, rationale, timestamp. Forever. Future maintainer reads this notebook and knows exactly why the join was tightened."

### [9:30 – 12:30] · Testing strategy + test runner (3 minutes)

**Show:** Scroll to the **🧪 Testing & validation strategy** section. Expand Tier 3 (Key integrity).

**Say:**
> "Most migration tools stop at 'we converted your code.' This one keeps going. For every mapping, we auto-derive an 8-tier test plan — schema, volume, key integrity, aggregate parity, distinct-value parity, date range parity, business sample, performance — each with a defined pass criterion. No opinion-based testing."

**Open the Test Runner Notebook tab:**

> "And the test plan isn't just a document. It's also a **runnable PySpark notebook** that executes every tier, writes results to a `recon_results` table, and **fails the ADF pipeline if any tier fails.** Look at cell 4 — that's the composite-key uniqueness check executing in PySpark."

**Open the ADF Pipeline tab:**

> "And — look — the ADF pipeline has two activities chained: the main notebook, then the test runner with `dependsOn: Succeeded`. If tests fail, the pipeline run is marked Failed. Alerts fire. Downstream skips. No silent data-quality regressions."

**The closing line for this section:**
> "Same template ships for all 600+ of your mappings. Test discipline at scale, without writing 600 test plans by hand."

### [12:30 – 14:30] · Multi-mapping PowerCenter XML (2 minutes)

**Show:** Click "🔄 New file" → drag `wf_Sales_Backlog_lines.XML`.

**Say:**
> "OBIA SDE → SIL pairs come in one file. This XML has two mappings inside — the SIL that produces the 127-column conformed fact, and the SDE that feeds it. The tool reads both."

Point at the **amber picker** at the top:

> "Active mapping is the SIL — 18 transformations. Click the other tab — page rebuilds in half a second."

Click the SDE tab. The whole page refreshes — overview, narrative, diagrams, residuals, test strategy, artifacts.

> "16 transformations, different test strategy, different residuals — including PL/SQL package call flags because this one calls `apps.xxtams_booking_download_pkg`. Tool surfaced that immediately. We're not going to auto-convert PL/SQL — we'd flag it for your team to keep on Oracle (POC) or re-implement (post-POC). Honest residual."

### [14:30 – 17:00] · IDMC handling — different format, same toolchain (2.5 minutes)

**This is the moment that proves Canon's full estate fits.** PowerCenter is one Informatica product; IDMC is the other. Different file format, different transformation types, different target (Salesforce REST, not a warehouse table), different orchestration (queue-driven near-real-time, not batch). And it all works through the same UI.

**Show:** Click "🔄 New file" → drop the IDMC ZIP `M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC.DTEMPLATE.zip`.

**Say (while it parses):**
> "Completely different metadata format. This is an IICS / IDMC DTEMPLATE — a ZIP containing JSON, not the PowerCenter XML we've been seeing. The tool detects the format and routes it to the IDMC parser. Same `Mapping` model comes out the other side, so the entire UI you've been looking at works unchanged."

**Walk the new pieces:**

- **Source format badge:** "IDMC DTEMPLATE" appears in the file label (vs "PowerCenter XML" earlier)
- **5 transformations** — point at the variety:
  - `src_Account_Inactive` — Source Qualifier with a 4 887-char custom Oracle query
  - `tgt_Account` — **Salesforce Target** (new transformation type) — Update operation, External_ID__c upsert key
  - `lkp_Account` — Salesforce Lookup (different from the Oracle lookups in PowerCenter — it queries SFDC by external ID)
  - `flt_SFDC_ID` — **Filter** transformation (new type) — `NOT ISNULL(Id)`, skips rows where the SFDC account doesn't exist
  - `tgt_DEL_XX_TAMS_TERRITORY_UPDATES` — **Oracle Delete Writer** (new type) — the queue-drain target
- **Schedule:** "Every 5m" auto-derived as the IDMC near-real-time default

**Open the Main Notebook tab.** Show the cells:

> "The notebook for IDMC is different from PowerCenter — see the Salesforce target cell? That's a Python block using `simple-salesforce` for the Upsert / Update on External_ID__c. In production this code runs as an Azure Function triggered by the ADF pipeline — faster cold-start than a Spark cluster for an I/O-bound REST workload."

**Open the ADF Pipeline tab.** Show:

> "The pipeline shape is different — for IDMC mappings with queue-drain Post SQL, the pattern is 3-stage: Oracle Script polls the queue → SFDC writer Function processes the rows → Oracle Script drains the queue scoped to successful rows. Different shape, same orchestrator (ADF), same test framework."

**Drop the second IDMC file** if time allows — `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC.DTEMPLATE.zip`:

> "Same toolchain, the upsert variant — 5,718-char source query joining 9 EBS tables, 39-field SFDC Upsert. Two minutes from drop to ready-to-deploy."

**The closing line for this section:**
> "PowerCenter on-prem + IDMC cloud = your entire Informatica estate. One showpad, one engine, one UI, one test framework, one audit trail. Different parsers under the hood; nothing the engineer or you need to care about."

### [17:00 – 19:00] · The full artifact set (2 minutes)

**Show:** Walk the 8 tabs in the Generated Artifacts section.

| Tab | One-line description |
|---|---|
| **📓 Main Notebook** | PySpark code that executes the migration |
| **⚙️ ADF Pipeline** | JSON importable into Data Factory · main + test activity chained |
| **🗄️ Warehouse DDL** | T-SQL CREATE TABLE with Oracle→T-SQL type mapping |
| **🧪 Test Runner Notebook** | Executable PySpark that runs all 8 tiers, fails on FAIL |
| **📊 Recon Results DDL** | One-time table — captures every test outcome across every mapping, every run |
| **📝 Test Plan (doc)** | Formal test plan markdown — stakeholder deliverable |
| **✅ Recon SQL (manual)** | Ad-hoc SQL for SME-driven validation in the Fabric SQL Editor |
| **📋 Conversion Report** | Audit trail — parsed structure, residuals, decisions log |

**Click "Download bundle (zip)":**

> "Every one of those artifacts in a single ZIP. Drop it in a Git repo and you have a complete, audit-ready conversion package for this mapping. Same template ships for all 600+."

### [19:00 – 20:30] · The deploy moment (1.5 minutes)

**Click "🚀 Deploy to Fabric":**

> "Today this is a stub — clicks the button, shows the message that explains *what* would be deployed. When we have your Fabric workspace credentials, this becomes a real one-click push: notebook uploaded, ADF pipeline imported, Warehouse DDL run. That's a separate provisioning conversation but the toolchain is wired and ready."

### [20:30 – 22:30] · Close on coverage + value (2 minutes)

**Show:** A summary slide or the README.

**Say:**
> "Coverage today on the 6 source files you shared:
> - **8 of 8 mappings end-to-end (100%)** — 6 PowerCenter mappings across 4 XML files, plus both IDMC DTEMPLATE mappings
> - Same UI, same audit trail, same test framework for both Informatica products
> - Two PowerCenter pattern-library additions just shipped — Aggregator and Sequence Generator — which together cover the majority of OBIA SIL fact-load and surrogate-key patterns
>
> So we're at 100% of your 6-job sample running end-to-end through the tool today. And what you've seen is the **template** for the 600+. Same toolchain. Same audit trail. Same test discipline. **The number of jobs scales; the engineering effort per job drops massively.**
>
> Back to the foundational promise: your source is still EBS. Your target schema is identical to your Oracle DW DDL. Your business logic is preserved. The middleware is replaced. The licence and maintenance burden goes with it."

---

## 📋 Capabilities map — what proves what

| Capability | Customer value |
|---|---|
| Schema-preserving DDL generation (1:1 type mapping) | "Your downstream consumers see no schema change" |
| Dual-format parser — PowerCenter XML + IDMC DTEMPLATE ZIP | "Same tool covers your full Informatica estate · both products, one UI" |
| 8-tier auto-derived test strategy | "Migration parity is provable, not promised" |
| Executable test runner notebook chained in ADF | "Tests run automatically every pipeline run · regressions caught immediately" |
| Multi-mapping XML support + picker | "OBIA SDE+SIL pairs handled correctly · no silent half-drops" |
| Per-transformation business narrative with confidence tiers | "Tool grounds itself in evidence · doesn't invent business meaning" |
| Canon-specific terms explicitly flagged | "Tool tells you what it doesn't know · no hidden hallucination" |
| Context-aware recommendations | "Tool reads cadence, fact/dim, queue-driven before recommending" |
| Engineer rationale + approver workflow + audit trail in notebook | "Decisions are auditable forever · governance baked in" |
| Q&A radio buttons drive real code regeneration | "Tool helps the engineer · doesn't replace them" |
| ADF pipeline chain (main → test) · 3-stage queue-drain chain for IDMC | "Operational discipline at scale · 600 jobs, same template" |
| Salesforce REST writer scaffold (simple-salesforce) for IDMC targets | "Production-credible Azure Function code path for SFDC writes" |
| Aggregator + Sequence Generator emitters (Phase 2 patterns) | "OBIA SIL fact loads and surrogate-key allocation handled out of the box" |
| Reconciliation evidence pack | "SOW D-06 deliverable produced automatically" |

---

## ⚠️ What we're NOT showing today (and why)

Be upfront about scope — never let the customer ask before you say:

| Not shown | Why | Status |
|---|---|---|
| Real Fabric deployment | No workspace credentials yet · button is a stub | Pending P3 — needs Fabric workspace + service principal from Canon |
| Live Oracle EBS extraction | No SHIR / credentials in the demo environment · notebooks read from synthetic Bronze | Pending — Canon Week-0 setup item NW-04 |
| Live Salesforce write | No sandbox credentials · SFDC writer cell is a skeleton with `simple-salesforce` import + REST batch logic | Pending — Canon Week-0 setup item NW-06 |
| Programme-wide rollup across 600 jobs | We have 6 sample files (8 mappings) · need the full IDMC export to estimate the estate | Pending P4 + Canon NW-07 (full IDMC export under NDA) |
| LLM-polished prose narratives | No API key yet · current narratives are rule-based (correct, less prose-y) | Pending P2 — needs Anthropic / Azure OpenAI key |
| Glossary-augmented narratives (replaces "Canon to confirm" with confirmed meanings) | Canon hasn't shared a glossary | Pending P1 — needs `canon_glossary.csv` |
| PL/SQL auto-rewrite into T-SQL | No PL/SQL package source yet | Pending P9 + Canon NW-09 |
| True event-driven streaming (Eventstream + Event Hub + Oracle CDC) for IDMC | Out of POC scope — current pattern is 5-min polling, matching Canon's IDMC SLA today | Documented in D-07 as production upgrade path · build is post-POC programme decision |

---

## 🎯 What we need from Canon (the asks — frame as enabling, not blocking)

Close the demo with this slide. Frame each ask as "this unlocks this capability":

| What we need | What it unlocks | When |
|---|---|---|
| **Canon glossary CSV** (50–150 rows: term, context, definition, owner) | Replaces all `🔬 Canon to confirm` flags with confirmed business meanings — narratives become real business documentation | Anytime · 1 hour of Canon EBS admin + BI team |
| **Fabric workspace + service principal** | Real one-click deploy from the demo screen | After SOW Week 0 setup |
| **Oracle EBS read-only credentials** | Live extraction + reconciliation against your real data (proves the parity guarantee, not just promises it) | SOW dependency NW-04 |
| **Full IDMC export ZIP under NDA** | Estate-wide assessment (D-04 deliverable) · programme rollup with complexity classification across all 600+ jobs | SOW dependency NW-07 |
| **PL/SQL package source code** | AI-assisted T-SQL re-implementation drafts for engineer review (closes the PL/SQL gap explicitly instead of just flagging it) | SOW dependency NW-09 |
| **Mapping Task (`MT_*`) exports for the 2 IDMC mappings** | Schedule + parameter confirmation for IDMC conversion | SOW dependency NW-13 |
| **Anthropic API key** *(or Canon's Azure OpenAI endpoint)* | LLM polish on the rule-based narratives · senior-architect prose at scale | Anytime · ~$45 total cost for the 600-job estate one-time |
| **OBIA conformed-dim strategy decision** (cross-DB read vs pre-migrate vs inline-EBS) | Locks the migration sequencing for the wave plan | SOW Week 1 dependency NW-14 |

**The framing in your voice:**
> "Each of these unlocks a capability you've seen today at a higher fidelity. None of them block what we already do — but they each remove a 'we'd-need-to-confirm' caveat. Whichever you can share fastest determines what we sharpen first."

---

## 🆘 Recovery / contingency

| Problem | Recovery |
|---|---|
| Server won't start (`uvicorn` not found) | Use `python -m uvicorn web.app:app --port 8000 --reload` |
| Port 8000 already in use | Switch to `--port 8001`, update browser URL |
| Diagram won't render | The frontend already has a fallback — shows raw Mermaid + error. Paste into mermaid.live to debug. Move on. |
| Customer asks "what about my mapping that uses [feature]?" | "Show me the file — let's run it now and see." If supported, demo it live. If not, "that's in our Phase 2 pattern library — Aggregator, Joiner, Sorter, Router, Update Strategy are next." |
| "What if I don't have a glossary?" | "Then the narrative shows you what it doesn't know — flagged, not guessed. Today's output is grounded in public OBIA + EBS conventions only." |
| "But where's the AI?" | "Today's narrative is rule-based and evidence-cited — that's deliberate. LLM hallucination risk on a 600-job estate is real. We can add LLM polish on top of the rule-based foundation once an API key is provisioned — same engine, prose output instead of bullets." |
| "Won't this miss our customisations?" | "It detects them and flags them. Look — the residuals panel shows the 3 items the tool wants your engineer's input on. PL/SQL calls get flagged, not auto-converted." |
| "How does this compare to [competitor X]?" | Don't engage on the competitor directly. Pivot to: "Three things this tool does that we think matter — grounds narrative in evidence not generation; HITL audit trail in the code; tests are runnable not just documented. Happy to do a deeper dive on any of those." |
| Browser hard-cache (changes don't appear) | Ctrl+Shift+R for a hard refresh. Or open an incognito window. |

---

## 📨 Post-demo follow-up checklist

Within 24 hours, send the customer:

1. **The demo recording link** (record the live session if appropriate)
2. **This guide** ([DEMO_GUIDE.md](DEMO_GUIDE.md)) — so they can review the foundational promise
3. **The ZIP bundle** for the showcase mapping (`TAMS_SDE_ORA_CUSTATTRFact_fabricshift.zip`) so they can poke at the generated artifacts
4. **The SOW v3.2** ([Canon_Medical_FabricPOC_SOW_v3.md](../docs/Canon_Medical_FabricPOC_SOW_v3.md)) — commercial framing
5. **The Pending Tasks list** ([pending_tasks.md](pending_tasks.md)) — transparent backlog
6. **The "asks" table** as a one-pager — what we need to advance to full fidelity

---

## 📚 Reference — current capability state

As of last update (2026-05-14):

### What's converted end-to-end ✅

| # | Mapping | Source format | Complexity |
|---|---|---|---|
| 1 | `Custom_Extract_XX_OIC_RVP_DB_QLIK_V` | PowerCenter XML | Simple |
| 2a | `Custom_SDE_ECBillingCamera` | PowerCenter XML (SDE half of multi-mapping file) | Medium |
| 2b | `Custom_SIL_ECBillingCamera` | PowerCenter XML (SIL half of multi-mapping file) | Medium |
| 3 | `TAMS_SDE_ORA_CUSTATTRFact` | PowerCenter XML | Medium |
| 4a | `Custom_SIL_F_SALES_BACKLOG_LINES` | PowerCenter XML (SIL half) | Complex |
| 4b | `Custom_SDE_FS_SALES_BACKLOG_LINES` | PowerCenter XML (SDE half) | Complex |
| 5 | `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC` | IDMC DTEMPLATE ZIP | Complex |
| 6 | `M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC` | IDMC DTEMPLATE ZIP | Complex |

**Coverage: 8 of 8 mappings (100%)**

### Transformation types supported today

**PowerCenter (Phase 1 + Phase 2 partial):**
- ✅ Source Qualifier (with/without SQL Override, Source Filter)
- ✅ Expression (passthrough + derivations + common function library)
- ✅ Lookup Procedure (cached, SQL Override, multi-match policies, OBIA-dim detection)
- ✅ Update Strategy (basic DD_INSERT — full-refresh pattern)
- ✅ Aggregator (Phase 2 — `df.groupBy().agg()` with all standard aggregates)
- ✅ Sequence Generator (Phase 2 — `row_number()` over Window, honours start/increment, includes Q-05 engineer-choice notes)

**IDMC (Phase 1 shipped):**
- ✅ Source Qualifier (reused — for the source customQuery + Pre/Post SQL queue drain)
- ✅ Salesforce Target (new — emits `simple-salesforce` REST upsert/update Python code)
- ✅ Salesforce Lookup (reused — joins SFDC by external ID before downstream filter)
- ✅ Filter (new — translates Informatica conditions like `NOT ISNULL(Id)`)
- ✅ Oracle Delete Writer (new — for the queue-drain target)

### Capability checklist

- ✅ Multi-mapping XML support + picker dropdown
- ✅ Dual-format parser (PowerCenter XML + IDMC DTEMPLATE ZIP) · format-detection in upload
- ✅ Auto-derived business narrative (rule-based, evidence-grounded)
- ✅ Confidence-tiered transformation cards (known / inferred / flagged)
- ✅ Canon-specific term flagging
- ✅ Context-aware recommendations
- ✅ Engineer rationale + approver workflow
- ✅ Audit trail embedded in notebook header
- ✅ Q&A regeneration with materially-different emitted code
- ✅ 8-tier auto-derived test strategy
- ✅ Executable test runner notebook (PySpark)
- ✅ ADF pipeline chain (main → test with `dependsOn: Succeeded`)
- ✅ Recon results Delta table for trend analysis
- ✅ 2 architecture diagrams per mapping (current Informatica + future Fabric)
- ✅ 8 artifact tabs · downloadable ZIP bundle
- ⏳ Glossary integration (P1 — pending Canon CSV)
- ⏳ LLM polish (P2 — pending API key)
- ⏳ Real Fabric deployment (P3 — pending workspace credentials)
- ⏳ Programme rollup (P4 — engineering-only, 1.5 days)
- ⏳ IDMC Phase 2/3 — production-grade SFDC Function code emission + queue-drain success-key scoping
- ⏳ AI-assisted PL/SQL rewrite (P9 — pending API key + PL/SQL source)

See `pending_tasks.md`, `POC_remaining_scope.md`, and `pattern_library_roadmap.md` for full detail.

---

*Demo guide v2.1 · Updated 2026-05-14 after IDMC Phase 1 parser + Aggregator + Sequence Generator emitters shipped. Coverage now 8 of 8 sample mappings.*
