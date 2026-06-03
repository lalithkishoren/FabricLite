# Pattern Library Roadmap — FabricShift Lite

**Last updated:** 2026-05-14
**Purpose:** Engineer-level inventory of which Informatica patterns the conversion engine handles today, which are Phase 2 priorities, and which are deferred. Pair with `POC_remaining_scope.md` for the engagement view.

> **Coverage headline (calibrated):** ~60–70% of typical OBIA SDE/SIL patterns work today · Phase 2 takes coverage to ~85–90% (≈2 weeks engineering) · Phase 3 to ~95% · Phase 4 closes IDMC and non-Oracle sources.

---

## 📊 Coverage at a glance

| Phase | Status | Coverage estimate | Effort to reach |
|---|---|---|---|
| **Phase 1 — today** | ✅ Shipped | 60–70% of OBIA SDE/SIL | Done |
| **Phase 2 — priority extensions** | ⏳ Planned | 85–90% of OBIA | ~10 PD (2 weeks senior engineer) |
| **Phase 3 — advanced PowerCenter** | ⏳ Planned | ~95% of OBIA | ~10 PD |
| **Phase 4 — IDMC + non-Oracle sources** | ⏳ Planned | Full 600+-estate | ~15 PD (P8 plus follow-ons) |

---

## ✅ Phase 1 — Today's coverage (shipped)

Tested against all 4 PowerCenter XMLs Canon shared, end-to-end. Specific patterns proven on the 6 mappings:

### Source Qualifier

| Capability | Status | Implementation | Tested on |
|---|---|---|---|
| Basic SQ (no override) | ✅ | `_emit_source_qualifier()` | All 6 mappings |
| SQ with **SQL Override** (push-down query) | ✅ | Preserved verbatim as comment + Oracle source-read | #2 (3-branch UNION ALL), #3, #4 (200-line override) |
| SQ with Source Filter | ✅ | Translated to `df.filter()` | Available, not hit in samples |
| SQ with multi-table SQL | ✅ | Passed through as Oracle query | #4 (9+ table join in SQL) |
| Pre-SQL / Post-SQL on SQ | ⚠️ Captured but not executed | Detected and noted in audit; not yet emitted as ADF pre/post script | Pending |

### Expression

| Capability | Status | Implementation | Tested on |
|---|---|---|---|
| Passthrough columns | ✅ | Default behaviour | All Expressions |
| Derived columns (`.withColumn()`) | ✅ | Per-port expression translation | All Expressions |
| Local variables (e.g. `VAL_INTEGRATION_ID`) | ✅ | Emitted as intermediate `withColumn` then referenced | #3 |
| Default-value error handling (`ERROR('...')`) | ✅ | Default value captured in cell comment | All |

### Lookup Procedure

| Capability | Status | Implementation | Tested on |
|---|---|---|---|
| Basic lookup with table name | ✅ | `LEFT JOIN` against Lakehouse Bronze copy | #2, #3, #4 |
| Lookup with **SQL Override** | ✅ | Preserved verbatim as comment + applied | #2, #3 |
| Lookup condition translation (`LEFT = RIGHT`) | ✅ | `_translate_lookup_condition()` helper | All lookups |
| **Multi-match policy** translation | ✅ | `keep_any` / `first_match` (Window + row_number) / `fail_on_dup` (assertion) | #2 multimatch radio in residuals |
| Cached vs uncached lookups | ✅ | Captured in narrative; default = cached | #3 |
| Static vs dynamic lookups | ⚠️ Detected | Not yet exposed as separate emit path | Phase 2 |
| **OBIA conformed-dim detection** (`W_*_D` tables) | ✅ | Auto-flagged as residual with 3-option resolution (cross-DB / pre-migrate / inline-EBS) | #2 (`W_CUSTOMER_ACCOUNT_D`) |

### Update Strategy

| Capability | Status | Implementation | Tested on |
|---|---|---|---|
| `DD_INSERT` (constant `0`) | ✅ | Documented as no-op; combines with target truncate → full-refresh | #4 (both SDE + SIL) |
| `DD_UPDATE` / `DD_DELETE` (constants `1` / `2`) | ❌ | Not yet implemented | Phase 2 |
| **Data-driven expression** (`IIF(...) ? DD_INSERT : DD_UPDATE`) | ❌ | Not yet implemented — needs SCD Type 2 / MERGE emission | Phase 2 |

### Workflow / Schedule

| Capability | Status | Implementation | Tested on |
|---|---|---|---|
| `ONDEMAND` → ADF ManualTrigger | ✅ | `_build_adf_trigger()` | #4 |
| Recurring Daily → TumblingWindowTrigger (Day) | ✅ | Same | #1 |
| Recurring Hourly (6h, etc.) → TumblingWindowTrigger (Hour) | ✅ | Same | #3 |
| Sub-hourly (5-min) → TumblingWindowTrigger (Minute) | ✅ | Same | IDMC pattern (not yet via parser) |
| ON_SERVER_INIT → ADF startup trigger | ⚠️ Treated as recurring | Acceptable for POC | Phase 2 polish |
| Multi-session workflow (SDE → SIL chain with `dependsOn`) | ⚠️ Each session emits as separate ADF pipeline | No master orchestrator yet linking them | Phase 2 |
| Workflow variables `$wf.var` | ❌ | Not yet supported | Phase 3 |

### Mapping Variables / Parameters

| Capability | Status | Implementation | Tested on |
|---|---|---|---|
| `$$DATASOURCE_NUM_ID` and similar OBIA vars | ✅ | Translated to `params['DATASOURCE_NUM_ID']`, wired to ADF pipeline parameter | #3 |
| Parameter files (`.parm`) | ❌ | Not yet supported | Phase 3 |
| Workflow-level variables | ❌ | Not yet supported | Phase 3 |

### Source Definitions

| Capability | Status | Tested on |
|---|---|---|
| Oracle relational source | ✅ | All 4 PowerCenter XMLs |
| Custom Oracle view source | ✅ | #1 (`XX_OIC_RVP_DB_QLIK_V`), #3 (`TAMS_QV_CUST_INFO`) |
| Flat file source (CSV / delimited) | ❌ | Phase 3 |
| Web service source (REST / SOAP) | ❌ | Phase 4 |
| Mainframe / VSAM source | ❌ | Phase 4 |
| BPCS (legacy) source | ❌ | Phase 4 (BPCS_* columns suggested in #3) |

### Target Definitions

| Capability | Status | Tested on |
|---|---|---|
| Oracle relational target → Fabric Warehouse | ✅ | All 6 PowerCenter mappings |
| 1:1 Oracle → T-SQL type mapping | ✅ | Auto-generated DDL |
| Salesforce target | ❌ | Phase 4 (IDMC #5, #6) |
| Flat file target | ❌ | Phase 3 |
| Web service target | ❌ | Phase 4 |

### Informatica function library — expression translation

| Function | Status | Translation |
|---|---|---|
| `SESSSTARTTIME`, `SYSDATE` | ✅ | `F.lit(pipeline_run_start_time)`, `F.current_timestamp()` |
| `TO_CHAR(x)` | ✅ | `F.cast_str(x)` (helper aliased to `.cast(StringType())`) |
| `TO_DATE(x, fmt)` | ✅ | `F.to_timestamp(x, fmt)` |
| `TO_DECIMAL(x)`, `TO_NUMBER(x)` | ✅ | `F.cast_decimal(x)` (helper) |
| `SUBSTR(s, start, len?)` | ✅ | `F.substring(s, start, len?)` |
| `ISNULL(x)` | ✅ | `F.isnull(x)` |
| `DECODE(value, s1, r1, s2, r2, …, default)` | ✅ | `_decode()` helper → chained `F.when().otherwise()` |
| `NVL(a, b)` | ✅ | `F.coalesce(a, b)` |
| `IIF(cond, t, f)` | ✅ | `_iif()` helper |
| `\|\|` (Oracle string concat) | ✅ | `+` |
| `LTRIM`, `RTRIM`, `TRIM` | ⚠️ Passthrough only | Phase 2 — add explicit handlers |
| `UPPER`, `LOWER`, `INITCAP` | ⚠️ Passthrough only | Phase 2 |
| `LENGTH`, `INSTR`, `LPAD`, `RPAD` | ⚠️ Passthrough only | Phase 2 |
| `REPLACE`, `REG_REPLACE`, `REG_MATCH`, `REG_EXTRACT` | ⚠️ Passthrough only | Phase 2 |
| `TRUNC(date)`, `ADD_TO_DATE`, `LAST_DAY`, `DATE_DIFF` | ⚠️ Passthrough only | Phase 2 |
| `IS_DATE`, `IS_NUMBER`, `IS_SPACES` | ⚠️ Passthrough only | Phase 2 |
| `MAKE_DATE_TIME`, `GET_DATE_PART` | ⚠️ Passthrough only | Phase 2 |
| `ABORT('msg')`, `ERROR('msg')` | ⚠️ Detected as residual | Phase 2 |
| `LKP.<lookup_name>(args)` (unconnected lookup) | ❌ | Phase 3 |
| `SETVARIABLE`, `SETMAXVARIABLE` | ❌ | Phase 3 |

### OBIA-specific patterns

| Pattern | Status | Tested on |
|---|---|---|
| Composite `INTEGRATION_ID` = `key1 \|\| '~' \|\| key2` | ✅ Translated | #3 |
| `DATASOURCE_NUM_ID` from mapping variable | ✅ Translated to pipeline param | #3 |
| `W_INSERT_DT` / `W_UPDATE_DT` from `SESSSTARTTIME` | ✅ Translated | #3 |
| OBIA conformed-dim lookup (`W_*_D` tables) | ✅ Detected + 3-option engineer choice | #2 |
| OBIA two-stage SDE→SIL pattern in one workflow | ⚠️ Each emits separate ADF pipeline; no master chain yet | #2, #4 — both halves emitted |

### Generation outputs (per mapping)

| Output | Status |
|---|---|
| PySpark notebook (Fabric-compatible `.ipynb`) | ✅ |
| ADF pipeline JSON (importable) | ✅ |
| Warehouse target DDL (T-SQL `CREATE TABLE`) | ✅ |
| Test runner notebook (8-tier executable) | ✅ |
| Reconciliation SQL (manual SME-driven) | ✅ |
| Test plan markdown (formal deliverable) | ✅ |
| Conversion report (audit + residuals) | ✅ |
| Business narrative (rule-based, evidence-grounded) | ✅ |
| ZIP bundle (all artifacts) | ✅ |
| `recon_results` DDL (shared across all mappings) | ✅ |

### UX / governance

| Feature | Status |
|---|---|
| Web-frontend (Tailwind + Alpine.js + Mermaid) | ✅ |
| Multi-mapping XML with picker dropdown | ✅ |
| Context-aware recommendations per residual | ✅ |
| Engineer rationale + approver workflow | ✅ |
| Audit trail embedded in notebook header | ✅ |
| Q&A radio buttons drive real code regeneration | ✅ |
| Live regeneration after engineer choices | ✅ |
| Download bundle as ZIP | ✅ |

---

## ⏳ Phase 2 — Priority extensions (≈10 PD / 2 weeks)

These patterns are common in OBIA estates and **will appear in Canon's 600+-job estate**. Each is a 1–2 day add. Building them takes coverage from ~60–70% to ~85–90%.

### P2-A · Aggregator transformation · 1.5 PD

**What it does:** `GROUP BY` + aggregate functions (`SUM`, `COUNT`, `AVG`, `MIN`, `MAX`, `STDDEV`, `VARIANCE`). Standard in SIL fact loads.

**Where it appears in OBIA:** Almost every `F_*` fact load. SIL_F_SALES_*_F etc.

**Translation:** PySpark `df.groupBy(*group_cols).agg(F.sum("col1"), F.count("col2"), ...)`.

**Implementation:**
- Add `_emit_aggregator(t, in_df)` in `fabricshift_lite.py`
- Parse `Group By Ports` table attribute (PowerCenter XML element)
- Parse aggregate expressions per output port
- Handle `SORTED INPUT` flag (pre-sorted aggregation — perf hint)

**Demo value:** High — every SIL_F_* mapping will fail without this.

### P2-B · Joiner transformation · 1 PD

**What it does:** Explicit join between two pipelines (where the Source Qualifier can't push the join to the source database — e.g. when sources are different connections).

**Where it appears:** Multi-source mappings, heterogeneous joins.

**Translation:** PySpark `df1.join(df2, on=..., how=...)`.

**Implementation:**
- Add `_emit_joiner(t, in_df_master, in_df_detail)` — joiner has TWO input pipelines (master + detail)
- Parse `Join Type` (Normal / Master Outer / Detail Outer / Full Outer) → Spark `inner` / `left` / `right` / `full`
- Parse `Join Condition` (multiple `=` clauses) → list of column-pair expressions
- Update notebook orchestration to handle merge-point cells

**Complication:** Notebook cell flow today is linear. Joiner introduces a fork-and-join, so the cell-graph emitter needs a small re-think.

### P2-C · Sorter transformation · 0.5 PD

**What it does:** ORDER BY before downstream Aggregator (often the input to a sorted-input Aggregator).

**Translation:** `df.orderBy(F.col("c1"), F.col("c2").desc(), ...)`.

**Implementation:** Trivial — add `_emit_sorter(t, in_df)`.

### P2-D · Router transformation · 1 PD

**What it does:** One input pipeline split into N output groups based on `IIF` conditions per output group (plus a default group for unmatched rows).

**Where it appears:** Conditional load patterns — e.g. "credit transactions → fact_credits, debit → fact_debits".

**Translation:** N separate `df.filter(condition_i)` DataFrames + a default.

**Implementation:**
- Add `_emit_router(t, in_df)` returning N output DataFrames
- Parse `<TRANSFORMATION TYPE="Router">` group conditions
- Cell flow forks N ways

### P2-E · Sequence Generator transformation · 1 PD

**What it does:** Allocates monotonically-increasing surrogate keys to rows (the `ROW_WID` columns in OBIA conformed dims/facts).

**Translation options:**
- `F.row_number().over(Window.orderBy(F.lit(1)))` for offset-based allocation
- `F.monotonically_increasing_id()` for unique-but-not-sequential
- Fabric Warehouse `IDENTITY` column (preferred for target writes — emits DDL with IDENTITY)

**Implementation:**
- Add `_emit_sequence(t, in_df)` that wires the sequence-output port as a `row_number()` window
- For SIL writes, prefer emitting IDENTITY in target DDL and let the DB allocate
- **Engineer-choice handle** (SOW Q-05): "preserve existing Oracle sequence values" vs "fresh IDENTITY"

### P2-F · Update Strategy with data-driven expression · 2 PD

**What it does:** Per-row tagging of `DD_INSERT` / `DD_UPDATE` / `DD_DELETE` / `DD_REJECT` based on a condition. The downstream target writer then dispatches accordingly.

**Where it appears:** SCD Type 2 dimension loads. Merge-into-fact patterns.

**Translation:**
- For mixed strategies → emit a target-side T-SQL `MERGE` keyed on the natural / business key
- Tag column gets translated to MERGE branches (`WHEN MATCHED UPDATE`, `WHEN NOT MATCHED INSERT`, etc.)
- Inserted to target via 2-step: write to staging Delta + run MERGE script-activity

**Complication:** Notebook stops being the simple `df.write` at the end — needs a staging-table + MERGE handoff.

### P2-G · Stored Procedure transformation · 0.5 PD

**What it does:** Calls a database stored procedure from within the mapping (different from PL/SQL in a SQL Override).

**Translation:**
- Keep on Oracle (POC) — emit as an ADF Script activity invoking the procedure
- Re-implement (post-POC) — engineer-assisted

**Implementation:** Add `_emit_stored_procedure(t)` that flags as residual + emits the ADF Script activity placeholder.

### P2-H · Pre/Post-SQL chains · 1 PD

**What it does:** SQL statements that run on source / target / lookup connections before or after the row pipeline.

**Where it appears:** Heavy in IDMC mappings (already seen in #5: Post-SQL drains the queue table) and in PowerCenter for stat refresh, audit log writes, etc.

**Translation:** Emit as ADF Script activities chained before (Pre-SQL) and after (Post-SQL) the main notebook activity.

**Implementation:** Update `emit_adf_pipeline()` to scan for pre/post SQL and add chained activities.

### P2-I · OBIA expression function library completion · 1 PD

Add proper emitters for: `LTRIM`, `RTRIM`, `TRIM`, `UPPER`, `LOWER`, `INITCAP`, `LENGTH`, `INSTR`, `LPAD`, `RPAD`, `REPLACE`, `REG_REPLACE`, `REG_MATCH`, `TRUNC(date)`, `ADD_TO_DATE`, `LAST_DAY`, `DATE_DIFF`, `GET_DATE_PART`, `IS_DATE`, `IS_NUMBER`, `MAKE_DATE_TIME`, `ABORT`, `ERROR`.

Most are simple regex pattern additions to `_EXPR_PATTERNS`.

### P2-J · SDE → SIL master pipeline chaining · 0.5 PD

When an XML contains an SDE + SIL pair, emit a **master ADF pipeline** that runs the SDE pipeline, then the SIL pipeline with `dependsOn: Succeeded`, instead of two standalone pipelines.

**Phase 2 total: ~10 PD.** Brings coverage to ~85–90%.

---

## ⏳ Phase 3 — Advanced PowerCenter patterns (≈10 PD)

After Phase 2, these are the remaining un-covered patterns.

### P3-A · Mapplets · 2–3 PD

Reusable transformation groups (a sub-mapping that's invoked from multiple parent mappings). Need to:
- Parse `<MAPPLET>` definitions
- Flatten mapplet contents into the invoking mapping at conversion time, OR emit them as PySpark functions / utility modules
- Track usage counts (which parent mappings use which mapplet)

### P3-B · Parameterised mappings with `.parm` files · 1 PD

PowerCenter supports per-session parameter files (`$$PARAM_NAME=value` per environment). Translate to ADF pipeline parameter overrides per trigger.

### P3-C · SCD Type 2 history-tracking dim loads · 2 PD

Standard OBIA dim history pattern — effective-from/effective-to date columns, current-flag, surrogate key allocation. Composite of Sequence Generator + Lookup + Update Strategy + MERGE.

### P3-D · Workflow variables (`$wf.var`) · 0.5 PD

PowerCenter workflows can carry variables that persist across sessions. Translate to ADF pipeline variables.

### P3-E · Transaction Control transformation · 0.5 PD

Per-row commit / rollback boundaries. Mostly relevant for high-volume loads; in Fabric usually replaced with batch sizing.

### P3-F · Normalizer / Denormalizer transforms · 1 PD

Pivots one row into many (or many into one). PySpark `explode()` / `groupBy + collect_list()`.

### P3-G · Java Transformation · flag-as-residual

Custom Java code embedded in a mapping. **No auto-translation possible.** Flag as residual with the Java source captured for engineer review.

### P3-H · External Procedure transformation · flag-as-residual

Calls into a C/Java DLL/SO. Same — flag as residual.

### P3-I · Flat file source/target (CSV, fixed-width) · 1 PD

Common for inbound landing patterns. PySpark `spark.read.format("csv" | "text")`.

### P3-J · Unconnected lookups (`LKP.<name>(args)` in expressions) · 1 PD

Lookups invoked as functions inside an expression body, rather than as a pipeline stage. Requires expression-parser awareness.

**Phase 3 total: ~10 PD.** Brings coverage to ~95% of OBIA estate.

---

## ⏳ Phase 4 — IDMC + non-Oracle sources (≈15 PD)

### P4-A · IDMC DTEMPLATE parser · 3 PD (= P8 in `pending_tasks.md`)

Closes the 6-of-8 → 8-of-8 coverage gap. Separate parser module that:
- Reads `*.DTEMPLATE.zip` → extracts `bin/@3.bin` (the JSON mapping definition)
- Parses IICS mapping structure (different from PowerCenter — Salesforce / SFTP / REST connectors, queue-driven Pre/Post SQL, REST-based target writes)
- Emits Azure Function code (not PySpark notebook) for SFDC REST upsert pattern
- Emits ADF pipeline with poll → process → drain pattern

#### IDMC tech stack — POC default vs production option

Canon's current IDMC mappings (`M_CMSU_ACCOUNTS_*`) are **soft real-time / near-real-time** — 5-minute polling of an Oracle queue table, not true streaming. This shapes what we build for the POC vs what we recommend for production.

| Aspect | POC default · build now | Production option · document only (in D-07) |
|---|---|---|
| **Trigger** | ADF 5-min Tumbling-Window Trigger | Fabric Eventstream + Azure Event Hub |
| **Source change capture** | Polled SELECT against the EBS queue table `XX_TAMS_TERRITORY_UPDATES` | Oracle CDC (GoldenGate or Debezium) emitting row-level changes to Event Hub |
| **Transformation compute** | Azure Function (Python, simple-salesforce) — I/O bound, no Spark needed | Same Azure Function, triggered per-event instead of per-batch |
| **Orchestration** | 3-stage ADF chain: Oracle Script (SELECT) → Function (SFDC upsert) → Oracle Script (queue DELETE) | Event Hub partition → Function → SFDC upsert → ack-on-success message back to Oracle (or maintain separate audit) |
| **Audit substrate** | OneLake Delta audit table (same as batch) | OneLake Delta + Event Hub message retention (90 days default) |
| **Latency** | 0–5 min P95 (matches today's IDMC SLA, satisfies SOW SC-08) | < 1 sec typically |
| **Components on Azure side** | 3 (ADF, Function, Lakehouse) | 5+ (Event Hub, Eventstream, Function, GoldenGate or equivalent CDC tooling, KQL DB for monitoring) |
| **Cost profile** | Lower — ADF triggers + Function consumption + OneLake storage | Higher — Event Hub capacity units + GoldenGate licence (if used) + Function continuous |
| **Operational complexity** | Low | Higher — CDC tooling discipline, schema-evolution governance, dead-letter replay |
| **Match to Canon's current behaviour** | ✅ Exact — preserves polling-based parity | Behaviour-changing — Canon's downstream SFDC ops may not be tuned for <1-sec latency · validate SC-08 isn't over-delivered in a way that breaks downstream consumers |
| **Engineer choice in residuals UI** | "5-min polling (POC default)" | "True streaming (post-POC)" — emit as a residual radio option once Phase 2 lands |

**Why the POC stays on polling, not streaming:**

1. **Match-current-behaviour reduces POC risk.** SOW guarantees parity with today's IDMC output. Over-engineering to <1-sec latency invalidates the SC and adds risk to the 5-week window.
2. **Same Azure stack as the batch mappings.** ADF + Function + OneLake. Same orchestrator, same audit substrate, same test framework — extends with 3 new IDMC-specific test tiers (SOW SC-07/08/09) and the queue-drain pattern.
3. **The upgrade path is real and clean.** When Canon decides to go event-driven, the SFDC Function stays — only the trigger and source-capture change. The Function becomes Event-Hub-triggered instead of ADF-triggered. The audit table stays. The test framework stays.
4. **GoldenGate availability is a Canon prerequisite, not ours.** SOW NW-15: "Oracle GoldenGate availability confirmed by Week 0; if absent, watermark polling / Mirroring used." Until GG is confirmed in Canon's environment, polling is the only viable production option too.

**Documentation in D-07:** the Solution Architecture deliverable must contain a "Real-time integration — production architecture options" section explaining when polling is sufficient (Canon's current SLA) vs when true streaming is required (sub-second downstream consumers, multi-source event consolidation, etc.). The decision criteria + the cutover steps belong there.

#### P4-A-streaming · Production streaming option — defer-and-document only

**Not built in POC.** Documented as a future-state architecture in D-07. The emitter logic and engineer choice would be added in a hypothetical Phase 6 if Canon commits to event-driven post-POC. Effort estimate for that future build: ~10–15 PD (CDC integration is the biggest item).

### P4-B · Salesforce target connector pattern · 2 PD

Per-row upsert / update on `External_ID__c`, batch sizing, REST API auth, error capture to audit table. Emits Azure Function code or Fabric Notebook with Simple Salesforce client.

### P4-C · Queue-drain pattern · 1 PD

Specific to Canon's IDMC mappings (#5 and #6): `XX_TAMS_TERRITORY_UPDATES` queue. The pattern is: poll queue → process row → drain queue entry. Emit as 3-stage ADF activity chain.

### P4-D · File-based sources/targets · 1 PD

Flat file / CSV / XML / fixed-width inbound/outbound. Often used in cross-application file exchanges. Standard PySpark `read.format()`.

### P4-E · Web service source/target (REST, SOAP) · 2 PD

`POST` / `GET` payload-based integrations. Emit as Azure Function or notebook + `requests` library.

### P4-F · CDC / watermark-based incremental patterns · 2 PD

Watermark column (`LAST_UPDATE_DATE`) for incremental extraction. Emit as parameterised pipeline with high-water-mark tracking in a control table.

### P4-G · Mainframe / VSAM source · 3 PD

Canon's BPCS legacy hints in XML #3 — `BPCS_*` columns suggest legacy AS/400 or mainframe origin. Requires specialised source connector (typically via SHIR + ODBC driver or file-extract pattern).

### P4-H · Non-Oracle relational sources (DB2, SQL Server, MySQL) · 1 PD

Same SHIR + JDBC pattern as Oracle, different driver and dialect translation rules. Small extension.

**Phase 4 total: ~15 PD.** Closes the cloud-integration + non-Oracle source surface.

---

## 🗓 Recommended rollout sequence

If we have ~5 weeks before a real audition or POC, the priority order is:

| Week | Priority | What | Coverage delta |
|---|---|---|---|
| **Week 1** | 🔴 P1 | **P8 — IDMC parser** (closes the 6/8 → 8/8 demo-coverage gap) | All 6 demo files convert |
| Week 1–2 | 🟠 P2 | **Aggregator, Joiner, Sorter, Sequence Generator** (top 4 most-common OBIA Phase 2 patterns) | 60% → 80% |
| Week 2–3 | 🟠 P3 | **Update Strategy data-driven, Router, Pre/Post SQL** | 80% → 88% |
| Week 3 | 🟡 P4 | **Expression function library completion** (LTRIM/RTRIM/REG_*/date functions) | Polish |
| Week 3–4 | 🟡 P5 | **SDE → SIL master pipeline chaining** (replaces today's two-separate-pipelines emission) | UX polish |
| Week 4 | 🟢 Optional | **Mapplets** (if Canon estate is mapplet-heavy) | 88% → 92% |
| Week 4–5 | 🟢 Optional | **SCD Type 2** (if any dim is history-tracked) | 92% → 95% |

After Week 5: programme rollout patterns (file sources, CDC, web services) layered on as Canon's estate inventory (D-04) reveals them.

---

## 📌 What we DON'T plan to auto-convert (residual-flag only)

These are explicitly out of scope for auto-translation — they get flagged as residuals for engineer-assisted conversion. Honest scope:

- **Java Transformation** — custom Java code. No auto-translation.
- **External Procedure transformation** — calls a C/Java DLL. No auto-translation.
- **PowerCenter Custom Transformation** — vendor extensions.
- **Inline PL/SQL package bodies** — captured but kept on Oracle (P9 adds AI-assisted T-SQL draft generation when an API key is provisioned).
- **Vendor-specific transforms** — SAP, Salesforce-CDC plugin, etc. Flag-and-document only.

These will appear in the residuals panel of any mapping that uses them, with clear "engineer must implement" language. No silent gaps.

---

## 🎯 Coverage promise — calibrated

Numbers we can defend honestly:

| Claim | Defensible because |
|---|---|
| **"~60–70% of OBIA patterns work today"** | Counted against Canon's 6 sample mappings · all 4 PowerCenter XMLs work · only IDMC + Update Strategy (data-driven) are notable gaps |
| **"~85–90% in 2 weeks"** | Phase 2 list above adds Aggregator, Joiner, Sorter, Router, Sequence Generator, Update Strategy data-driven, Pre/Post SQL, Expression function library completion. These are common but each has clear translation rules. |
| **"~95% in 4 weeks"** | Phase 3 adds Mapplets, SCD Type 2, Workflow vars, Transaction Control, Normalizer/Denormalizer, file sources, unconnected lookups |
| **"100% surfaced — no silent gaps"** | Engineer residual cards flag every unsupported pattern explicitly. Canon SME sees what needs manual work. |

What we **don't** claim:
- ❌ "100% auto-conversion" — false. Java/External/Custom transformations are out.
- ❌ "Zero engineer effort" — false. SME review and validation always required.
- ❌ "Works on any Informatica estate without tuning" — false. Pattern library extends per customer estate.

---

## 📁 Where each pattern lives in the codebase

For engineers maintaining the tool:

| Concern | File | Function |
|---|---|---|
| Top-level mapping → artifacts | `fabricshift_lite.py` | `emit_notebook()`, `emit_adf_pipeline()`, `emit_target_ddl()` |
| Source Qualifier emit | `fabricshift_lite.py` | `_emit_source_qualifier()` |
| Expression emit | `fabricshift_lite.py` | `_emit_expression()` |
| Lookup emit (with choices) | `fabricshift_lite.py` | `_emit_lookup()` |
| Function library | `fabricshift_lite.py` | `_EXPR_PATTERNS` (regex list) + `translate_informatica_expression()` |
| Schedule translation | `fabricshift_lite.py` | `_build_adf_trigger()` |
| Multi-mapping XML | `fabricshift_lite.py` | `PowerCenterParser.parse_all()` |
| Business narrative | `fabricshift_lite.py` | `emit_business_narrative()`, `_narrate_transformation()` |
| Test runner | `fabricshift_lite.py` | `emit_test_runner_notebook()` |
| Residual detection | `fabricshift_lite.py` | `collect_residuals_structured()` |

Adding Phase 2 patterns = adding more `_emit_<type>()` functions + wiring them into `emit_notebook()`'s dispatch loop. Each is independently testable.

---

*Pair this document with `POC_remaining_scope.md` (engagement view) and `pending_tasks.md` (broader backlog).*
