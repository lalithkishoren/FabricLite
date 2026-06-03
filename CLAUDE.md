# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Repository purpose

This is not a code repository — it is a **documentation and artifact store** supporting a Microsoft Fabric / Informatica Intelligent Cloud Services (IICS) proof-of-concept migration. There are no build, test, or lint commands. Work here consists of reading, analyzing, and producing documents that describe ETL mappings and their target re-implementation.

## Layout

Everything lives under `docs/`:

- **`Microsoft Fabric POC V2.docx`** — the primary narrative document for the POC. Treat it as the authoritative description of scope, target architecture, and decisions.
- **`Informatica Identified Workflow.xlsx`** — the inventory/checklist of in-scope Informatica workflows being analyzed or migrated.
- **`Informatica Wf XML/Informatica Wf XML/*.XML`** — on-prem **PowerCenter** workflow exports (`<POWERMART>` / `powrmart.dtd` DTD, repository `PCRS_DEV`). Each XML contains SOURCE, TARGET, TRANSFORMATION, MAPPING, SESSION, and WORKFLOW nodes that together define an ETL job. These are the *source-of-truth* for what each legacy workflow does.
- **`M_CMSU_ACCOUNTS_ORACLE_TO_SFDC/`** and **`M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC/`** — **IICS (Informatica Cloud)** export packages, not PowerCenter. Each package has the same shape:
  - `ContentsofExportPackage_*.csv` — manifest listing every object in the package with its `objectPath`, `objectType`, and `id`.
  - `exportMetadata.v2.json` — IICS export metadata.
  - `exportPackage.chksum` — integrity checksum.
  - `Explore/<Project>/*.DTEMPLATE.zip` — the actual mapping/template object (zipped IICS artifact).
  - `SYS/*.Connection.zip`, `*.AgentGroup.zip` — referenced connections (Oracle EBS source, SFDC target) and secure agent group.

The two formats represent **two different Informatica products**: PowerCenter XML (legacy on-prem) vs. IICS export packages (cloud). Don't conflate them when answering questions or generating mapping documentation.

## How to work in this repo

- The recurring task is producing technical specs, mapping documents, or Fabric-target designs from the Informatica artifacts. Use `docs/Microsoft Fabric POC V2.docx` for context on conventions and target patterns before drafting new documents.
- For PowerCenter XMLs, the meaningful structure is `SOURCE` → `TRANSFORMATION` (chain) → `TARGET`, wired by `MAPPING` → `INSTANCE` / `CONNECTOR` elements, scheduled by `SESSION` and `WORKFLOW`. Field-level lineage lives in `CONNECTOR FROMFIELD`/`TOFIELD` attributes.
- For IICS packages, start from `ContentsofExportPackage_*.csv` to see what's in the package, then unzip the relevant `.zip` under `Explore/` or `SYS/` to inspect the object. The DTEMPLATE zips contain the mapping definition (XML/JSON inside).
- `.docx` and `.xlsx` files are binary — use the appropriate skill (`document-skills:docx`, `document-skills:xlsx`) rather than `Read` to view or modify them.
- When the user asks about a workflow by name (e.g. `M_CMSU_ACCOUNTS_ORACLE_TO_SFDC`), check both the PowerCenter XML folder and the IICS package folders — the same logical job may exist in either or both forms.
