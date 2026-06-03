# Pending Tasks — FabricShift Lite Showpad

**Purpose:** Tasks that have been designed but **not yet built** because they need inputs we don't have today. Each entry captures the full context so work can resume without re-discovery.

**Last updated:** 2026-05-14 · IDMC Phase 1 parser shipped + PowerCenter Phase 2 (Aggregator, Sequence Generator) added. **Coverage now 8 of 8 sample mappings (100%)**.

---

## 📊 Real conversion coverage (as of last update)

| # | Source file | Mappings inside | Status |
|---|---|---|---|
| 1 | `Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V.XML` | 1 | ✅ Converted |
| 2 | `Custom_SDE_ECBillingDimension.XML` | 2 (SDE + SIL) | ✅ Both converted |
| 3 | `TAMS_SDE_ORA_CUSTATTRFact.XML` | 1 | ✅ Converted |
| 4 | `wf_Sales_Backlog_lines.XML` | 2 (SDE + SIL) | ✅ Both converted |
| 5 | `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC/` (DTEMPLATE) | 1 | ✅ Converted (IDMC Phase 1 shipped) |
| 6 | `M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC/` (DTEMPLATE) | 1 | ✅ Converted (IDMC Phase 1 shipped) |

**Current: 8 of 8 mappings converted (100%).** IDMC Phase 1 parser (`idmc_parser.py`) routes IDMC DTEMPLATE ZIPs through the shared `Mapping` model. New transformation emitters added: `Filter`, `Salesforce Target`, `Oracle Delete Writer` (queue-drain). PowerCenter pattern library extended with `Aggregator` and `Sequence Generator` emitters.

**Current state:** Showpad is live with all of the following working end-to-end on the 4 PowerCenter XMLs + 2 IDMC packages from Canon:

- Informatica XML → Fabric notebook + ADF pipeline + Warehouse DDL conversion
- 8-tier test strategy + executable test runner notebook + recon results DDL
- ADF pipeline chains the main notebook → test runner (fails on test FAIL)
- Engineer-review Q&A with context-aware recommendations
- Rationale capture + engineer/approver identity + audit trail embedded in notebook header
- Choice-driven regeneration (e.g. `multimatch=first_match` rewrites the lookup join with `Window` + `row_number()` dedup)
- Auto-generated business narrative grounded in public OBIA/EBS conventions + parsed XML evidence

See `README.md` and `DEMO_GUIDE.md` for what works today. See `pending_tasks.md` (this file) for what's deferred and why.

---

## Quick legend

- 🟡 **Blocked on Canon input** — we need data/credentials from Canon before we can build
- 🟠 **Engineering-only** — Sutherland can do this without Canon, just hasn't been prioritised
- 🔵 **Optional polish** — quality-of-life improvements, not on the critical path

---

## P1 — Phase B-2b · Glossary-augmented business narrative · 🟡 BLOCKED

### Problem this solves

The current narrator (Phase B-2 shipped) flags Canon-specific terms (`TAMS`, `IB`, `XE`, `SID`, `PFA`, `DHC`, `MAX`, `GPO`, `IDN`, and EBS descriptive flexfields like `ATTRIBUTE3` / `ATTRIBUTE9`) but cannot say what they actually mean. Today's output explicitly says "Canon to confirm." With a glossary, the same panels would carry confirmed meanings.

### Inputs we need from Canon

**Minimum viable glossary** — a single CSV file `canon_glossary.csv` with columns:

```csv
term,context,definition,owner
TAMS,prefix,Canon TAMS application instance (Toshiba America Medical Systems legacy product family),Canon Product Mgmt
IB,prefix,Install Base — service equipment tracking,Canon Service Ops
SID,column,Sales Identifier — Canon-internal sales order identifier stored in OH.ATTRIBUTE3,Canon Sales
MODALITY,column,Imaging modality (CT/MR/XR/etc) stored in OH.ATTRIBUTE9,Canon Product
TAMS_BOOKED_DATE,column,Canon-internal booking date stored as YYYY/MM/DD HH24:MI:SS string in OH.ATTRIBUTE14,Canon Sales
ATTRIBUTE3,flexfield,SID — see above,Canon Sales
ATTRIBUTE9,flexfield,Modality — see above,Canon Product
ATTRIBUTE14,flexfield,TAMS_BOOKED_DATE — see above,Canon Sales
```

Estimated size: **50–150 rows** to cover the recurring Canon-specific terms across the 600+-job estate.

**Who provides:** Canon EBS admin + Canon BI / Reporting team (probably 1 session of 1–2 hours).

**Format:** CSV uploaded via the web UI (we add the upload endpoint as part of this task), OR placed in `showpad/canon_glossary.csv` for the engine to load on startup.

### Implementation outline

1. **Engine**
   - New: `load_canon_glossary(csv_path)` → returns dict keyed by term/column
   - Modify: `_decode_canon_terms()` to consult the glossary first; fall back to "Canon to confirm" only when no entry exists
   - Modify: `_narrate_transformation()` to enrich flexfield mentions (`ATTRIBUTE3`, etc.) with their business term + definition from the glossary
   - New helper: `_glossary_lookup(term)` returns `{term, definition, owner}` or None

2. **Backend** (`web/app.py`)
   - New endpoint: `POST /api/glossary` — accepts CSV upload, validates, stores in session (or globally, since one glossary serves all mappings)
   - New endpoint: `GET /api/glossary` — returns currently-loaded entries
   - Pass `glossary` argument through to `emit_business_narrative(mapping, glossary)`

3. **Frontend** (`web/index.html`)
   - New section above the upload zone (or on a settings page): "📚 Canon glossary (optional)" with drag-drop CSV upload
   - Status indicator: "Glossary: 124 terms loaded · last updated 2026-05-XX"
   - Per-narrative items: terms that previously said "Canon to confirm" now show the definition inline, with the owner attribution

4. **Smoke tests**
   - Verify the same XML produces different narratives with vs without glossary
   - Verify glossary terms appear inline in transformation cards
   - Verify `_recommend_*` functions also use glossary context (e.g., a `TAMS_BOOKED_DATE` field signals this is a sales-attribution job → may change recommendations)

### Effort

**~1 day** once Canon shares the CSV. Engine + backend + UI + tests.

### Risks

- Canon might not have a single glossary; might need to assemble it from multiple sources (EBS configuration, OBIA RPD, BI reports, business documentation)
- Glossary quality varies — some terms will have authoritative definitions, others might be lore. Capture both, attribute the owner.

### Trigger to start

Canon emails us `canon_glossary.csv` (or any starter glossary, even partial).

---

## P2 — Phase B-2c · LLM-assisted narrative polish · 🟡 BLOCKED

### Problem this solves

Current narratives are rule-based prose (structured bullets per confidence tier). They're correct but read robotically. An LLM can rewrite the same content as flowing paragraphs that read like senior-architect documentation — **without inventing new facts**, because the LLM is polishing structured facts, not generating them from nothing.

### Inputs we need

Choose one:

**Option A — Anthropic API**
- API key for `claude-sonnet-4-6` or `claude-haiku-4-5` (Haiku is fine — narratives don't need deep reasoning)
- ENV var: `ANTHROPIC_API_KEY`
- Cost estimate: ~$0.05–0.10 per mapping at Sonnet, ~$0.01 at Haiku. Full Canon 600-job estate: ~$30–60 total at Sonnet, ~$6 at Haiku
- Setup: `pip install anthropic`

**Option B — Azure OpenAI in Canon's tenant**
- Endpoint URL + API key + deployment name
- ENV vars: `AZURE_OPENAI_ENDPOINT`, `AZURE_OPENAI_KEY`, `AZURE_OPENAI_DEPLOYMENT`
- Cost: depends on Canon's existing Azure OpenAI commit; usually cheaper at scale
- Setup: `pip install openai`

**Why blocked:** we don't have the API key yet.

### Implementation outline

1. **Engine**
   - New: `llm_polish_narrative(structured_narrative, glossary=None, client=None)` — takes the rule-based output, sends it to the LLM with a careful prompt, returns prose
   - **Prompt design** (critical for grounding):
     ```
     You are a senior data architect documenting a migration. Below is the
     structured, rule-based analysis of one Informatica transformation. Rewrite
     it as 2-3 flowing paragraphs suitable for inclusion in technical documentation.

     RULES:
     1. Do NOT invent any business meaning. If the structured analysis says
        "Canon-specific — SME confirm", you say "Canon to confirm". Do not
        speculate about what the term means.
     2. Use the confidence tiers from the structured analysis: prefer "known"
        items as assertions; mark "inferred" with "appears to" or "likely";
        mark "flagged" as "Canon to confirm".
     3. Preserve all evidence citations (column names, SQL excerpts).
     4. Do not introduce new technical claims that aren't in the structured input.

     STRUCTURED ANALYSIS:
     {json.dumps(narrative, indent=2)}
     ```
   - Cache responses by hash(mapping_xml + glossary_version) so the same XML doesn't re-call the LLM
   - Graceful fallback: if API call fails, return the original rule-based narrative

2. **Backend**
   - Gate behind an env var check: if `ANTHROPIC_API_KEY` (or Azure equivalent) is set, run polish; otherwise ship rule-based output
   - Add `polished` field to the narrative response — frontend can display polished prose with a toggle to view the underlying structured analysis

3. **Frontend**
   - Add a toggle on the narrative panel: "View as: 📝 Polished prose / 🔍 Structured analysis"
   - Default to polished if available; otherwise structured

### Effort

**~0.5 day** once API key is available. Mostly prompt engineering + caching.

### Risks

- **Hallucination** — even with the prompt rules, the LLM may slip. Mitigation: a post-process validator that checks every claim in the polished output appears (in some form) in the structured input. If a claim doesn't, fall back to structured output for that section.
- **Cost surprises** — set a per-mapping token budget and abort if exceeded
- **Latency** — Sonnet polish adds ~5–10 sec per mapping. Acceptable for interactive use; for batch we cache.

### Trigger to start

API key provisioned and confirmed working with a smoke-test request.

---

## P3 — Phase C · One-click deploy to Fabric · 🟡 BLOCKED

### Problem this solves

Today the "Deploy to Fabric" button is a Phase-D stub that prints a message. Real deployment means clicking the button actually pushes:
- The Warehouse DDL → runs via Fabric Warehouse SQL endpoint
- The main notebook → uploaded to Fabric workspace
- The test runner notebook → uploaded to Fabric workspace
- The ADF pipeline JSON → imported into Azure Data Factory (or Fabric Data Factory)
- The `recon_results` DDL → runs once (idempotent)

### Inputs we need

**From Canon (or a Sutherland sandbox tenant)**:
- Fabric workspace ID (the target workspace for the POC)
- Service principal credentials with permissions on the workspace (`Microsoft.Fabric/workspaces/items/write`)
- ADF account name + resource group + service principal with `Data Factory Contributor` role
- Optional: ADO/Git repo URL for Git-integration deployment instead of direct API push

**Why blocked:** no Fabric workspace or service principal credentials yet.

### Implementation outline

1. **Backend** — `web/deploy.py` (new module)
   - `class FabricClient`: wraps Fabric REST API
     - `create_notebook(workspace_id, name, ipynb_content)` → POST `/v1/workspaces/{id}/notebooks`
     - `create_lakehouse_table(workspace_id, table_name, schema)` → uses Lakehouse APIs
     - `run_sql(workspace_id, warehouse_id, sql)` → uses Warehouse SQL endpoint
   - `class ADFClient`: wraps Azure Data Factory REST API
     - `create_or_update_pipeline(factory_name, pipeline_name, pipeline_json)`
     - `create_or_update_trigger(factory_name, trigger_name, trigger_json)`
   - Both clients use Azure AD service principal auth (`msal` library or `azure-identity`)

2. **API endpoint** (`web/app.py`)
   - Modify `POST /api/deploy/{sid}` from stub to real:
     1. Validate service principal credentials are configured
     2. Create or update Warehouse table (idempotent via `CREATE TABLE IF NOT EXISTS`)
     3. Upload main notebook + test runner notebook
     4. Import ADF pipeline JSON
     5. Stitch notebook IDs back into the ADF JSON (since the pipeline references them by ID)
     6. Return per-step status + URLs (so the UI can show "✓ Notebook uploaded — open in Fabric →")

3. **Frontend**
   - Replace the stub status with a real progress checklist:
     - ☐ Creating Warehouse table…  →  ✓ Created
     - ☐ Uploading main notebook…  →  ✓ Uploaded (link)
     - ☐ Uploading test runner notebook…  →  ✓ Uploaded (link)
     - ☐ Importing ADF pipeline…  →  ✓ Imported (link)
     - ☐ Triggering test run…  →  ✓ Triggered (link to monitor)
   - On error: show which step failed + retry button for that step alone

4. **Smoke tests**
   - Deploy all 6 mappings into a clean Fabric workspace
   - Verify notebooks, pipeline, and Warehouse table are visible in the Fabric UI
   - Trigger the pipeline; confirm it runs and the test runner reports results

### Dependencies

```bash
pip install azure-identity msal requests
```

### Effort

**~3 days** once credentials are available. Auth + Fabric API calls + ADF API calls + idempotency + error handling + UI progress tracker.

### Risks

- Fabric REST API for some operations (notebook upload) is still maturing — may require workarounds
- ADF API needs the pipeline JSON to reference notebooks by their Fabric IDs; we have to deploy notebooks first, capture IDs, then deploy the pipeline. Adds a stitching step.
- Service principal permission scope: Canon may need to grant specific RBAC roles — flag this in the pre-deploy checklist

### Trigger to start

Fabric workspace + service principal credentials shared (via Key Vault reference, not plain text).

---

## P4 — Phase D · Multi-mapping batch / programme rollup · 🟠 ENG-ONLY

### Problem this solves

Today the showpad is one-mapping-at-a-time. For the audition closer, Canon wants to see: **"Drop a folder of 50 XMLs, run conversion across all, see the programme-wide automation rate roll-up."** That's the moment the demo flips from "this converts one mapping" to "this converts the 600+-job estate."

### Inputs we need

Nothing from Canon. We have all 4 PowerCenter XMLs + 2 IDMC packages locally. For larger-scale testing we'd need:
- Canon's full IDMC export ZIP (the one named in SOW NW-07 — already a Canon dependency for Week 0)
- Or a synthetic batch of 20–50 mock XMLs to demo at scale

### Implementation outline

1. **Engine**
   - No engine changes — the existing `PowerCenterParser`, `emit_*` functions work per-mapping
   - New aggregator: `compute_programme_rollup(mappings)` → returns
     ```
     {
       "total": 50,
       "by_tier": {"Simple": 22, "Medium": 19, "Complex": 7, "Very Complex": 2},
       "by_pattern": {"SDE": 28, "SIL": 17, "IDMC": 5},
       "avg_automation_rate": 0.78,
       "engineer_residual_hours_estimate": 145,
       "estate_dependency_graph": [...],
       "canon_terms_frequency": {"TAMS": 47, "IB": 23, "SID": 31, ...},
     }
     ```

2. **Backend**
   - New endpoint: `POST /api/batch_upload` — accepts ZIP or multiple files
   - Background job that processes each file (use FastAPI BackgroundTasks for the POC; Celery if it grows)
   - Streams progress via SSE or WebSocket to the frontend

3. **Frontend**
   - New page: `/batch` (or modal) with bulk drop zone
   - Progress: "Processing 47 of 50…"
   - Roll-up dashboard when complete:
     - Bar chart: complexity tier distribution
     - Sankey: source-system → target-table flow
     - Heatmap: Canon-specific term frequency (which terms recur most → priority for the glossary)
     - Table: every mapping with link to individual converted output
     - Estimated programme effort (PD) by tier
   - Download: bulk ZIP of all converted artifacts

### Effort

**~1.5 days.** Backend batch endpoint + roll-up calculator + new UI page.

### Why this is high-value

- Single-mapping demo is good; programme roll-up is the auditing-winning moment
- The Canon-term frequency heatmap is a direct **prioritised glossary requirements list** — "here are the 30 most-common Canon-specific terms across your 600 jobs; we need a glossary entry for each to enrich the narrative"
- Programme effort estimate becomes the input to SOW D-08 (Migration Wave Plan)

### Trigger to start

Sutherland-internal decision — no Canon dependency.

---

## P5 — Context-aware severity classification · 🟠 ENG-ONLY

### Problem this solves

Today residual severity is templated per issue type (PL/SQL always = `high`, multi-match always = `medium`, mapvar always = `low`). It should consider the **containing mapping's** context:

- A `Use Any Value` lookup in a sub-5-min queue-driven IDMC flow → `high` (user-visible flapping)
- The same lookup in a nightly batch dim load → `low` (cosmetic only)
- A PL/SQL call in an on-demand monthly reporting job → `medium`
- The same PL/SQL call in a tier-1 OLTP-feeding integration → `high` (operational risk)

### Implementation outline

1. Add severity-context logic in `collect_residuals_structured()`:
   - `_severity_for_multimatch(signals)` — returns `high` if `is_realtime_like` or `is_queue_driven`, else `low`
   - `_severity_for_plsql(signals)` — returns `high` if production-critical, `medium` otherwise
   - Use the same `_mapping_signals(mapping)` we already extract

2. UI already renders severity colour-coded — no UI change needed; the upgrade is invisible but the right defaults appear

### Effort

**~2 hours.** Small surgical change to severity computation.

### Trigger to start

Anytime. Not urgent. Could ship in the next polish pass.

---

## P6 — Decision history persistence · 🟠 ENG-ONLY

### Problem this solves

Today design decisions live only in the current session's notebook header. For programme governance you want a **persistent table** that tracks every choice across every regeneration, across every mapping, across every engineer. Audit, trend, "show me every time someone overrode the OBIA-dim recommendation."

### Implementation outline

1. **Engine**
   - New DDL: `emit_design_decisions_ddl()` — single table per workspace
     ```sql
     CREATE TABLE IF NOT EXISTS design_decisions (
         mapping_name VARCHAR(200),
         run_timestamp DATETIME2,
         residual_id VARCHAR(200),
         choice VARCHAR(100),
         recommended_default VARCHAR(100),
         rationale VARCHAR(4000),
         engineer VARCHAR(200),
         approver VARCHAR(200),
         override_flag BIT  -- True when choice != recommended_default
     );
     ```
   - New: `emit_design_decisions_insert(decisions, engineer, approver)` → returns INSERT SQL

2. **Backend**
   - In `POST /api/regenerate/{sid}` — after building the decisions block, also build the INSERT SQL and either: (a) persist in-session, (b) write to a local SQLite, (c) push to Fabric Warehouse if deployed
   - New endpoint: `GET /api/decisions?mapping_name=...&engineer=...` — query the history

3. **Frontend**
   - New page: `/decisions` showing decision history with filters
   - In the regeneration response: "✓ Decision recorded. View history →"

### Effort

**~0.5 day.** Small DDL + insert + simple query API.

### Trigger to start

When Canon wants programme-wide governance visibility. Often asked for after the first wave of migration starts.

---

## P7 — Approver workflow with notifications · 🟠 ENG-ONLY (needs SMTP / Teams)

### Problem this solves

Today the approver name is captured but no actual approval workflow exists — the engineer just types whoever they think the approver is. Real approval = engineer requests, approver gets notified, approver clicks a link to approve/reject, only then does regeneration proceed.

### Inputs we need

- SMTP relay credentials (for email) — usually Canon has one
- OR Microsoft Teams webhook URL (simpler — post to a channel)

### Implementation outline

1. **Backend**
   - New endpoint: `POST /api/request_approval/{sid}` — engineer's regenerate becomes a 2-step process
   - Persistent approval queue (SQLite is fine for showpad): `approval_requests` table with id, mapping, decisions, requested_by, requested_at, status (pending/approved/rejected), approver, decided_at, notes
   - Email/Teams notification with a link `/approve/{token}` (signed JWT)
   - `/approve/{token}` page lets the approver see the decisions and approve/reject inline

2. **Frontend**
   - When a high-severity override is selected, change the green button from "🔁 Apply & regenerate" to "📨 Request approval"
   - After the approver acts, engineer gets a status update (poll or websocket)

### Effort

**~1 day.** SMTP/Teams + signed tokens + approval page + queue.

### Trigger to start

When the audition team asks for "but how do approvals work in real life?" question.

---

## P8 — IDMC DTEMPLATE parser · ✅ **PHASE 1 SHIPPED**

### ✅ Phase 1 complete (2026-05-14) — both IDMC mappings convert end-to-end. Coverage now 8 of 8 (100%).

**Phase 2/3/4 IDMC extensions** still pending (more polished SFDC writer, production-grade Azure Function code generation, full ADF queue-drain chain with success-key scoping, real Eventstream upgrade path documentation in D-07). See `pattern_library_roadmap.md` § P4-A for the breakdown.

### Problem this solves

Today the parser only handles PowerCenter XML. The 2 IDMC mappings in the POC (`M_CMSU_ACCOUNTS_*`) use a different metadata format — IICS `DTEMPLATE` JSON (extractable from the `.zip` files in the export package). Both still need to convert to Fabric.

### Inputs we need

Nothing extra — we already have the 2 IDMC export packages in `docs/M_CMSU_ACCOUNTS_*ORACLE_TO_SFDC/`.

### Implementation outline

1. **New parser**: `engine/idmc_parser.py` (separate from `PowerCenterParser`)
   - Reads the DTEMPLATE `.zip`, extracts `bin/@3.bin` (the JSON), parses the IICS mapping structure
   - Different field/transformation model (Salesforce target, REST upsert configuration, queue-driven pre/post SQL)
   - Same output shape (returns a `Mapping` model) so the rest of the engine reuses

2. **New emitter for IDMC pattern**
   - Target is Salesforce, not a Fabric Warehouse table — generate an Azure Function code template (not a Spark notebook)
   - ADF pipeline pattern is different: poll Oracle queue → land delta → Function does SFDC upsert → drain Oracle queue
   - Recon strategy is different: SFDC API queries the target vs Oracle Warehouse table reads

3. **UI**
   - Upload zone accepts `.zip` (DTEMPLATE) in addition to `.xml` (PowerCenter)
   - Different artifact tabs for IDMC (Function code instead of notebook; Oracle queue audit table instead of Warehouse Gold table)

### Effort

**~3 days.** Different parsing + different code emitter + different test strategy.

### Why this matters

The 2 IDMC mappings (#5 and #6) are part of the POC scope. The SOW commits to converting all 6 mappings. Currently we cover 4 of 6.

### Trigger to start

Whenever — it's overdue. Should likely be the next major engineering item.

---

## P9 — AI-assisted PL/SQL re-implementation suggestions · 🟡 BLOCKED (LLM key)

### Problem this solves

Mapping #4 (`wf_Sales_Backlog_lines`) calls Canon-specific PL/SQL functions: `apps.xxtams_booking_download_pkg.first_part_shipped_date()`, `.get_incl_in_booking_flag()`, and the IDMC mappings call `apps.XXTAMS_SFDC_UTIL_PKG.XXTAMS_SFDC_ACCOUNT_GPO()`. Today the tool flags these as "keep on Oracle (POC) / re-implement in T-SQL (post-POC)" but doesn't help with the rewrite.

With an LLM + the PL/SQL source, we can:
- Generate a **proposed T-SQL re-implementation** for engineer review
- Generate **unit tests** that compare PL/SQL output to T-SQL output for a sample of inputs
- Estimate **complexity per function** (lines, cyclomatic, external dependencies)

### Inputs we need

- LLM API key (same as P2)
- **The actual PL/SQL package source code from Canon** (SOW NW-09 — already a dependency)

### Implementation outline

1. New section in residuals UI: when a PL/SQL residual is detected, show a "🔧 Generate T-SQL draft" button
2. Engineer uploads / pastes the PL/SQL function body; LLM produces T-SQL
3. Generated T-SQL goes in a new artifact tab; flagged "AI-generated, engineer review required"
4. Generates a side-by-side comparison test harness: run sample inputs through both and compare outputs

### Effort

**~1 day** once API key + PL/SQL source are available.

### Trigger to start

After P2 (LLM polish), and after Canon shares PL/SQL package source.

---

## P10 — Multi-tenant / multi-customer workspace · 🟠 ENG-ONLY

### Problem this solves

Today the showpad is single-customer (Canon). For Sutherland to use this across audition/POC engagements, we want:
- Multi-tenant separation (Canon's glossary doesn't leak to the next prospect)
- Per-customer Fabric workspace credential management
- Per-customer audit trail
- Per-customer accelerator output retention policy

### Implementation outline

1. Add `customer_id` to every session, file, and persisted record
2. Add a customer-selector at the top of the page
3. Configure credentials per customer (Key Vault references)
4. Per-customer landing page with their session history

### Effort

**~2 days.** Mostly database schema + UI auth + credential isolation.

### Trigger to start

When Sutherland decides to operationalise the showpad as a reusable practice asset.

---

## Reference — Canon Inputs Pending (recap)

Tracked in canonical form in `docs/Pre_SOW_Open_Questions.md` and per-mapping in `docs/Fabric_POC_Findings.md`. Showpad-relevant subset:

| # | What we need from Canon | Blocks which task | When |
|---|---|---|---|
| 1 | Canon glossary CSV (50–150 rows) | P1 (B-2b) | Anytime |
| 2 | API key (Anthropic or Azure OpenAI) | P2 (B-2c), P9 | Anytime |
| 3 | Fabric workspace + service principal | P3 (Phase C deploy) | After Week 0 setup |
| 4 | PL/SQL package source code | P9 | Per SOW NW-09 |
| 5 | Full IDMC export ZIP (full estate) | P4 (batch demo at scale) | Per SOW NW-07 |
| 6 | SMTP relay or Teams webhook | P7 | Anytime |
| 7 | Mapping Task (`MT_*`) exports for the 2 IDMC mappings | P8 (IDMC parser confirmation) | Per SOW NW-13 |

---

## Reference — Engineering-only items (Sutherland can pick up anytime)

| Task | Effort | Why valuable |
|---|---|---|
| P4 — Multi-mapping batch + programme roll-up | 1.5d | Audition closer · scales the demo to 50–600 mappings |
| P5 — Context-aware severity | 2h | Reduces false-alarm severity on benign residuals |
| P6 — Decision history persistence | 0.5d | Programme governance — audit trail across all mappings |
| P8 — IDMC DTEMPLATE parser | 3d | Closes the 4-of-6 → 6-of-6 coverage gap |
| P10 — Multi-tenant workspace | 2d | Reusable asset for next 5 prospects |

**Total engineering-only backlog: ~7 days for a senior engineer.** Could ship as Phase E (post-Canon-POC).

---

## Notes on prioritisation

For the **Canon audition specifically**, my recommended order if/when inputs arrive:

1. **P4 (batch demo)** — engineering-only, biggest demo-impact. Ship before any audition meeting.
2. **P8 (IDMC parser)** — closes the 4-of-6 → 6-of-6 gap. Same audience-impact.
3. **P1 (glossary)** — first thing to ask Canon for in Week 1 discovery. Cheap to integrate.
4. **P3 (Fabric deploy)** — pairs with Week 0 environment provisioning.
5. **P2 + P9 (LLM polish + PL/SQL rewrite)** — quality polish, do once API key is provisioned.
6. **P5, P6, P7, P10** — programme operationalisation, post-POC.

---

*This document supersedes earlier "Phase B / C / D" mentions in chat transcripts. Update this file as new tasks are identified or completed.*
