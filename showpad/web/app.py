"""
FabricShift Lite — Web frontend backend.

Wraps the existing fabricshift_lite.py converter with a FastAPI API and serves
a single-page HTML frontend. Designed for live customer demos.

Usage:
    cd showpad
    uvicorn web.app:app --reload --port 8000
    # Open http://localhost:8000 in a browser
"""

from __future__ import annotations

import io
import json
import sys
import uuid
import zipfile
from dataclasses import asdict
from pathlib import Path

from fastapi import Body, FastAPI, File, HTTPException, UploadFile
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse, Response

# Make the parent dir importable so we can reuse the engine
sys.path.insert(0, str(Path(__file__).resolve().parent.parent))
import fabricshift_lite as engine  # noqa: E402
from idmc_parser import IdmcDtemplateParser  # noqa: E402

app = FastAPI(title="FabricShift Lite", description="Informatica → Fabric auto-conversion showpad")
WEB_DIR = Path(__file__).resolve().parent
SESSIONS: dict[str, dict] = {}  # in-memory session store; fine for demo


# ---------- HTML ----------


@app.get("/", response_class=HTMLResponse)
def index():
    html = (WEB_DIR / "index.html").read_text(encoding="utf-8")
    return HTMLResponse(html)


# ---------- Upload & parse ----------


@app.post("/api/upload")
async def upload(file: UploadFile = File(...)):
    fname = (file.filename or "").lower()
    if not fname.endswith((".xml", ".zip")):
        raise HTTPException(400, "Please upload an Informatica PowerCenter XML or an IDMC DTEMPLATE ZIP.")

    payload = await file.read()
    is_zip = fname.endswith(".zip")

    if is_zip:
        tmp_path = WEB_DIR / "_uploads" / f"{uuid.uuid4()}.zip"
        tmp_path.parent.mkdir(exist_ok=True)
        tmp_path.write_bytes(payload)
        try:
            all_mappings = IdmcDtemplateParser(str(tmp_path)).parse_all()
            source_format = "IDMC DTEMPLATE"
        except Exception as e:
            raise HTTPException(400, f"Could not parse DTEMPLATE: {e}")
    else:
        tmp_path = WEB_DIR / "_uploads" / f"{uuid.uuid4()}.xml"
        tmp_path.parent.mkdir(exist_ok=True)
        tmp_path.write_text(payload.decode("utf-8", errors="replace"), encoding="utf-8")
        try:
            all_mappings = engine.PowerCenterParser(str(tmp_path)).parse_all()
            source_format = "PowerCenter XML"
        except Exception as e:
            raise HTTPException(400, f"Could not parse XML: {e}")

    if not all_mappings:
        raise HTTPException(400, "No mapping found in uploaded file.")

    # If multiple mappings, accept ?mapping_index=N to pick which to convert.
    # By default, convert the first one but report all in the response.
    mapping = all_mappings[0]
    mapping_index_options = [m.name for m in all_mappings]

    sid = uuid.uuid4().hex[:12]

    # Generate all artifacts up-front (cheap, ~few ms)
    notebook = engine.emit_notebook(mapping, engine.collect_residuals(mapping))
    pipeline = engine.emit_adf_pipeline(mapping)
    ddl = engine.emit_target_ddl(mapping)
    report = engine.emit_report(mapping, engine.collect_residuals(mapping))
    diagram = engine.emit_mermaid_diagram(mapping)
    fabric_diagram = engine.emit_fabric_redesign_diagram(mapping)
    complexity = engine.classify_complexity(mapping)
    residuals = engine.collect_residuals_structured(mapping)
    transformations = [engine.describe_transformation(t, mapping) for t in mapping.transformations]
    test_strategy = engine.emit_test_strategy(mapping)
    test_plan_md = engine.emit_test_plan_md(mapping)
    recon_sql = engine.emit_reconciliation_sql(mapping)
    test_runner_nb = engine.emit_test_runner_notebook(mapping)
    recon_results_ddl = engine.emit_recon_results_ddl()
    narrative = engine.emit_business_narrative(mapping)
    is_idmc = engine.is_idmc_queue_drain_mapping(mapping)
    function_app_files = engine.emit_sfdc_function_app(mapping) if is_idmc else {}

    SESSIONS[sid] = {
        "filename": file.filename,
        "mapping": mapping,
        "all_mappings": all_mappings,
        "xml_path": str(tmp_path),
        "notebook": notebook,
        "pipeline": pipeline,
        "ddl": ddl,
        "report": report,
        "diagram": diagram,
        "fabric_diagram": fabric_diagram,
        "complexity": complexity,
        "residuals": residuals,
        "test_plan_md": test_plan_md,
        "recon_sql": recon_sql,
        "test_runner_nb": test_runner_nb,
        "recon_results_ddl": recon_results_ddl,
        "narrative": narrative,
        "is_idmc": is_idmc,
        "function_app_files": function_app_files,
    }

    return {
        "sid": sid,
        "filename": file.filename,
        "source_format": source_format,
        "complexity": complexity,
        "overview": _overview(mapping),
        "diagram": diagram,
        "fabric_diagram": fabric_diagram,
        "residuals": residuals,
        "transformations": transformations,
        "test_strategy": test_strategy,
        "narrative": narrative,
        "mappings_in_file": mapping_index_options,
        "active_mapping_index": 0,
        "is_idmc": is_idmc,
        "function_app_file_count": len(function_app_files),
    }


def _overview(mapping: "engine.Mapping") -> dict:
    wf = mapping.workflow
    sess = mapping.session
    schedule = "(none)"
    if wf:
        if wf.schedule_type == "ONDEMAND":
            schedule = "On-demand (external trigger)"
        else:
            parts = []
            if wf.recurring_days:
                parts.append(f"{wf.recurring_days}d")
            if wf.recurring_hours:
                parts.append(f"{wf.recurring_hours}h")
            if wf.recurring_minutes:
                parts.append(f"{wf.recurring_minutes}m")
            schedule = f"Every {' '.join(parts) or '1d'}" if parts else "Recurring"
    return {
        "mapping_name": mapping.name,
        "description": mapping.description or "(no description)",
        "workflow_name": wf.name if wf else "(none)",
        "folder": wf.folder if wf else "(none)",
        "session_name": sess.name if sess else "(none)",
        "source_schema": mapping.source.owner,
        "source_name": mapping.source.name,
        "source_fields": len(mapping.source.fields),
        "target_name": mapping.target.name,
        "target_fields": len(mapping.target.fields),
        "source_conn": (sess.source_conn if sess else None) or "(unknown)",
        "target_conn": (sess.target_conn if sess else None) or "(unknown)",
        "schedule": schedule,
        "truncate": (sess.truncate if sess else False),
        "variables": [v.name for v in mapping.variables],
        "transformation_count": len(mapping.transformations),
    }


def _transformation_summary(mapping: "engine.Mapping") -> list[dict]:
    out = []
    for t in mapping.transformations:
        derived = sum(1 for f in t.fields if (t.expressions.get(f.name) or f.name) != f.name)
        has_sql = bool((t.attrs.get("Sql Query") or "").strip() or (t.attrs.get("Lookup Sql Override") or "").strip())
        out.append({
            "name": t.name,
            "type": t.ttype,
            "ports": len(t.fields),
            "derived": derived,
            "has_sql_override": has_sql,
        })
    return out


# ---------- Artifact retrieval ----------


@app.get("/api/artifact/{sid}/{kind}")
def artifact(sid: str, kind: str):
    sess = SESSIONS.get(sid)
    if not sess:
        raise HTTPException(404, "Session not found")
    if kind == "notebook":
        return JSONResponse({
            "filename": f"{sess['mapping'].name}.ipynb",
            "language": "json",
            "content": json.dumps(sess["notebook"], indent=2),
            "preview_language": "python",
            "preview_content": _notebook_to_preview(sess["notebook"]),
        })
    if kind == "pipeline":
        return JSONResponse({
            "filename": f"{sess['mapping'].name}_pipeline.json",
            "language": "json",
            "content": json.dumps(sess["pipeline"], indent=2),
        })
    if kind == "ddl":
        return JSONResponse({
            "filename": f"{sess['mapping'].target.name}.ddl.sql",
            "language": "sql",
            "content": sess["ddl"],
        })
    if kind == "report":
        return JSONResponse({
            "filename": f"{sess['mapping'].name}_report.md",
            "language": "markdown",
            "content": sess["report"],
        })
    if kind == "test_plan":
        return JSONResponse({
            "filename": f"{sess['mapping'].name}_test_plan.md",
            "language": "markdown",
            "content": sess["test_plan_md"],
        })
    if kind == "recon_sql":
        return JSONResponse({
            "filename": f"{sess['mapping'].name}_recon.sql",
            "language": "sql",
            "content": sess["recon_sql"],
        })
    if kind == "test_runner":
        return JSONResponse({
            "filename": f"{sess['mapping'].name}_test_runner.ipynb",
            "language": "json",
            "content": json.dumps(sess["test_runner_nb"], indent=2),
            "preview_language": "python",
            "preview_content": _notebook_to_preview(sess["test_runner_nb"]),
        })
    if kind == "recon_ddl":
        return JSONResponse({
            "filename": "recon_results.ddl.sql",
            "language": "sql",
            "content": sess["recon_results_ddl"],
        })
    if kind == "function_app":
        files = sess.get("function_app_files") or {}
        if not files:
            raise HTTPException(404, "No Function App artifacts — this mapping is not an IDMC queue-drain pattern.")
        # Render a single combined preview, file-separated for readability.
        preview_parts: list[str] = []
        for fname, content in files.items():
            preview_parts.append(f"# ===== {fname} =====\n{content}")
        preview = "\n\n".join(preview_parts)
        return JSONResponse({
            "filename": f"{sess['mapping'].name}_function_app.zip",
            "language": "python",
            "content": files.get("function_app.py", ""),  # primary file for raw download
            "preview_language": "python",
            "preview_content": preview,
            "files": files,  # full bundle for the frontend
        })
    raise HTTPException(404, f"Unknown artifact kind: {kind}")


def _notebook_to_preview(nb: dict) -> str:
    """Concatenate all cells of a .ipynb into a single readable Python preview."""
    parts: list[str] = []
    for i, cell in enumerate(nb["cells"]):
        src = cell["source"]
        if isinstance(src, list):
            src = "".join(src)
        if cell["cell_type"] == "markdown":
            md_lines = [f"# >>> Markdown cell {i}"]
            for line in src.splitlines():
                md_lines.append(f"# {line}")
            parts.append("\n".join(md_lines))
        else:
            parts.append(f"# >>> Code cell {i}\n{src}")
    return "\n\n".join(parts)


# ---------- Bundle download ----------


@app.get("/api/download/{sid}")
def download(sid: str):
    sess = SESSIONS.get(sid)
    if not sess:
        raise HTTPException(404, "Session not found")
    mp = sess["mapping"]
    buf = io.BytesIO()
    with zipfile.ZipFile(buf, "w", zipfile.ZIP_DEFLATED) as z:
        z.writestr(f"{mp.name}.ipynb", json.dumps(sess["notebook"], indent=2))
        z.writestr(f"{mp.name}_pipeline.json", json.dumps(sess["pipeline"], indent=2))
        z.writestr(f"{mp.target.name}.ddl.sql", sess["ddl"])
        z.writestr(f"{mp.name}_report.md", sess["report"])
        z.writestr(f"{mp.name}_test_plan.md", sess["test_plan_md"])
        z.writestr(f"{mp.name}_recon.sql", sess["recon_sql"])
        z.writestr(f"{mp.name}_test_runner.ipynb", json.dumps(sess["test_runner_nb"], indent=2))
        z.writestr("recon_results.ddl.sql", sess["recon_results_ddl"])
        # IDMC mappings ship the Function App alongside notebook + pipeline
        fa_files = sess.get("function_app_files") or {}
        for fname, content in fa_files.items():
            z.writestr(f"function_app/{fname}", content)
        z.writestr("README.txt", _bundle_readme(mp.name, bool(fa_files)))
    buf.seek(0)
    return Response(
        buf.getvalue(),
        media_type="application/zip",
        headers={"Content-Disposition": f"attachment; filename={mp.name}_fabricshift.zip"},
    )


def _bundle_readme(mapping_name: str, has_function_app: bool = False) -> str:
    base = (
        f"FabricShift Lite — Conversion bundle for {mapping_name}\n"
        f"========================================================\n\n"
        f"Contents:\n"
        f"  - {mapping_name}.ipynb               Fabric PySpark notebook\n"
        f"  - {mapping_name}_pipeline.json       ADF pipeline definition\n"
        f"  - <target>.ddl.sql                   Fabric Warehouse target DDL\n"
        f"  - {mapping_name}_report.md           Conversion report\n"
    )
    if has_function_app:
        base += (
            f"  - function_app/                      Azure Function App (IDMC SFDC writer)\n"
            f"      function_app.py, host.json, requirements.txt,\n"
            f"      local.settings.json, README.md\n"
        )
    base += (
        f"\nDeploy:\n"
        f"  1. Run the DDL in Fabric Warehouse\n"
        f"  2. Upload the .ipynb to Fabric workspace\n"
        f"  3. Import the pipeline JSON to ADF\n"
    )
    if has_function_app:
        base += (
            f"  4. Deploy function_app/ to Azure Functions (see function_app/README.md)\n"
            f"     - Configure Key Vault references for SFDC creds + Warehouse conn\n"
            f"     - Create LS_AzureFunction_SfdcWriter linked service in ADF\n"
            f"  5. Trigger and reconcile.\n"
        )
    else:
        base += f"  4. Trigger and reconcile.\n"
    return base


# ---------- Switch active mapping (multi-mapping XMLs) ----------


@app.post("/api/switch_mapping/{sid}/{idx}")
def switch_mapping(sid: str, idx: int):
    """Switch the active mapping when the XML contains multiple (SDE + SIL pairs)."""
    sess = SESSIONS.get(sid)
    if not sess:
        raise HTTPException(404, "Session not found")
    all_maps = sess.get("all_mappings") or []
    if idx < 0 or idx >= len(all_maps):
        raise HTTPException(400, f"mapping_index must be 0..{len(all_maps) - 1}")

    mapping = all_maps[idx]
    notebook = engine.emit_notebook(mapping, engine.collect_residuals(mapping))
    pipeline = engine.emit_adf_pipeline(mapping)
    ddl = engine.emit_target_ddl(mapping)
    report = engine.emit_report(mapping, engine.collect_residuals(mapping))
    diagram = engine.emit_mermaid_diagram(mapping)
    fabric_diagram = engine.emit_fabric_redesign_diagram(mapping)
    complexity = engine.classify_complexity(mapping)
    residuals = engine.collect_residuals_structured(mapping)
    transformations = [engine.describe_transformation(t, mapping) for t in mapping.transformations]
    test_strategy = engine.emit_test_strategy(mapping)
    test_plan_md = engine.emit_test_plan_md(mapping)
    recon_sql = engine.emit_reconciliation_sql(mapping)
    test_runner_nb = engine.emit_test_runner_notebook(mapping)
    recon_results_ddl = engine.emit_recon_results_ddl()
    narrative = engine.emit_business_narrative(mapping)
    is_idmc = engine.is_idmc_queue_drain_mapping(mapping)
    function_app_files = engine.emit_sfdc_function_app(mapping) if is_idmc else {}

    sess["mapping"] = mapping
    sess["notebook"] = notebook
    sess["pipeline"] = pipeline
    sess["ddl"] = ddl
    sess["report"] = report
    sess["diagram"] = diagram
    sess["fabric_diagram"] = fabric_diagram
    sess["complexity"] = complexity
    sess["residuals"] = residuals
    sess["test_plan_md"] = test_plan_md
    sess["recon_sql"] = recon_sql
    sess["test_runner_nb"] = test_runner_nb
    sess["recon_results_ddl"] = recon_results_ddl
    sess["narrative"] = narrative
    sess["is_idmc"] = is_idmc
    sess["function_app_files"] = function_app_files

    return {
        "sid": sid,
        "active_mapping_index": idx,
        "mappings_in_file": [m.name for m in all_maps],
        "complexity": complexity,
        "overview": _overview(mapping),
        "diagram": diagram,
        "fabric_diagram": fabric_diagram,
        "residuals": residuals,
        "transformations": transformations,
        "test_strategy": test_strategy,
        "narrative": narrative,
        "is_idmc": is_idmc,
        "function_app_file_count": len(function_app_files),
    }


# ---------- Regenerate with user choices ----------


@app.post("/api/regenerate/{sid}")
def regenerate(sid: str, payload: dict = Body(...)):
    """Re-emit artifacts honouring the user's residual choices + rationale.

    Body shape:
      {
        "choices":   { "multimatch_LKP_X": "first_match", ... },
        "rationales": { "multimatch_LKP_X": "SLA < 1 min...", ... },
        "engineer":  "Lalith K",
        "approver":  "Architect A. Lead"
      }

    For high-severity residuals (PL/SQL handling, OBIA-dim strategy),
    'approver' is required and a non-empty rationale is required.
    """
    from datetime import datetime
    sess = SESSIONS.get(sid)
    if not sess:
        raise HTTPException(404, "Session not found")
    mapping = sess["mapping"]
    body = payload or {}
    choices = body.get("choices", {}) or {}
    rationales = body.get("rationales", {}) or {}
    engineer = (body.get("engineer") or "").strip()
    approver = (body.get("approver") or "").strip()
    if not isinstance(choices, dict) or not isinstance(rationales, dict):
        raise HTTPException(400, "`choices` and `rationales` must be objects")

    # Validate: high-severity decisions need rationale + approver
    residuals = engine.collect_residuals_structured(mapping)
    by_id = {r["id"]: r for r in residuals}
    blocking: list[str] = []
    for rid, choice in choices.items():
        r = by_id.get(rid)
        if not r:
            continue
        if r.get("requires_approval"):
            if not (rationales.get(rid) or "").strip():
                blocking.append(f"`{rid}`: rationale required for high-severity decision")
            if choice != r["default"] and not approver:
                blocking.append(f"`{rid}`: approver required when overriding the recommended default")
    if blocking:
        raise HTTPException(400, "Validation failed: " + "; ".join(blocking))

    # Apply mapping-variable defaults
    for v in mapping.variables:
        key = f"mapvar_{v.name}"
        if key in choices and choices[key] not in ("default", ""):
            v.default = str(choices[key])

    # Build the design-decisions audit trail
    when = datetime.utcnow().strftime("%Y-%m-%d %H:%M UTC")
    decisions = []
    for rid, choice in choices.items():
        decisions.append({
            "residual_id": rid,
            "choice": choice,
            "rationale": rationales.get(rid, ""),
        })
    decisions_block = engine.emit_design_decisions_block(decisions, engineer, approver, when)

    # Re-emit artifacts honouring choices + decisions
    residuals_text = engine.collect_residuals(mapping)
    new_notebook = engine.emit_notebook(mapping, residuals_text, choices, decisions_block)
    new_pipeline = engine.emit_adf_pipeline(mapping)
    new_report = engine.emit_report(mapping, residuals_text)
    new_test_runner = engine.emit_test_runner_notebook(mapping)

    sess["notebook"] = new_notebook
    sess["pipeline"] = new_pipeline
    sess["report"] = new_report
    sess["test_runner_nb"] = new_test_runner
    sess["choices"] = choices
    sess["rationales"] = rationales
    sess["engineer"] = engineer
    sess["approver"] = approver
    sess["decisions"] = decisions
    sess["decisions_block"] = decisions_block

    return {
        "status": "regenerated",
        "applied_choices": [f"{k}={v}" for k, v in choices.items()],
        "engineer": engineer,
        "approver": approver,
        "decision_count": len(decisions),
        "decisions_block_preview": decisions_block[:1000],
        "message": "Notebook header now includes the design-decisions audit trail. Open the Main Notebook tab to see it.",
    }


# ---------- Deploy (Phase D placeholder) ----------


@app.post("/api/deploy/{sid}")
def deploy(sid: str):
    sess = SESSIONS.get(sid)
    if not sess:
        raise HTTPException(404, "Session not found")
    # Phase D: real Fabric REST + ADF API calls
    return {
        "status": "stub",
        "message": (
            f"Phase D — deployment of {sess['mapping'].name} to Fabric workspace + ADF "
            f"would happen here. Currently shows the artifacts that would be deployed."
        ),
        "would_deploy": {
            "notebook": f"{sess['mapping'].name}.ipynb",
            "pipeline": f"{sess['mapping'].name}_pipeline.json",
            "ddl": f"{sess['mapping'].target.name}.ddl.sql",
        },
    }


# ---------- Health ----------


@app.get("/api/health")
def health():
    return {"status": "ok", "engine": "fabricshift_lite", "sessions": len(SESSIONS)}
