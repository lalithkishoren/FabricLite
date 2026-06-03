"""
IDMC DTEMPLATE parser — produces the SAME Mapping model that PowerCenterParser
produces, so the rest of the engine (emitters, narrator, residual collector,
test strategy, business narrative, UI) works unchanged.

Tested against:
  - M_CMSU_ACCOUNTS_ORACLE_TO_SFDC.DTEMPLATE.zip   (Oracle → SFDC Upsert)
  - M_CMSU_ACCOUNTS_INACTIVE_ORACLE_TO_SFDC.DTEMPLATE.zip   (Oracle → SFDC Update with Lookup + Filter + Oracle queue Delete)
"""

from __future__ import annotations

import json
import re
import zipfile
from pathlib import Path

# Reuse the shared Mapping model
from fabricshift_lite import (
    Mapping, Source, Target, Field, Transformation,
    Instance, Connector, MappingVariable, SessionInfo, WorkflowInfo,
)


class IdmcDtemplateParser:
    """
    Parse an IDMC `.DTEMPLATE.zip` archive into the shared `Mapping` model.

    DTEMPLATE structure:
        <zip>
          bin/
            @3.bin     ← the JSON mapping definition (this is what we parse)
            @2.bin     ← a screenshot image (ignored)
          mappingTemplate.json (often empty placeholder)
          fileRecord.json
          metadata.meta

    The interesting content is under `bin/@3.bin` → `.content`.
    """

    def __init__(self, zip_path: str):
        self.zip_path = zip_path
        self.raw = self._load_content()

    def _load_content(self) -> dict:
        with zipfile.ZipFile(self.zip_path) as z:
            with z.open("bin/@3.bin") as f:
                doc = json.load(f)
        return doc.get("content", {})

    # --- public API mirroring PowerCenterParser -------------------------------

    def parse(self) -> Mapping:
        return self.parse_all()[0]

    def parse_all(self) -> list[Mapping]:
        # IDMC DTEMPLATEs carry a single mapping per template; the API mirrors
        # PowerCenterParser so the caller doesn't need to special-case.
        return [self._build_mapping()]

    # --- internals ------------------------------------------------------------

    def _build_mapping(self) -> Mapping:
        c = self.raw
        mapping_name = c.get("name", "unknown")

        all_transforms_json = c.get("transformations") or []
        src_json = self._find_source_transform(all_transforms_json)
        primary_tgt_json = self._find_primary_sfdc_target(all_transforms_json)

        source = self._build_source(src_json, mapping_name)
        target = self._build_target(primary_tgt_json, mapping_name)

        transformations = [self._build_transformation(t) for t in all_transforms_json]

        # IDMC: connector relationships derived from `links` + `flowOrderEntries`
        connectors = self._build_connectors(c)
        instances = self._build_instances(all_transforms_json)

        # IDMC mapping variables typically live in the Mapping Task (MT), not
        # in the DTEMPLATE. We default to none and flag in the narrative.
        variables: list[MappingVariable] = []

        session = self._build_session_info(src_json, primary_tgt_json, mapping_name)
        workflow = self._build_workflow_info(mapping_name)

        return Mapping(
            name=mapping_name,
            description=self._extract_description(src_json),
            source=source,
            target=target,
            transformations=transformations,
            instances=instances,
            connectors=connectors,
            variables=variables,
            session=session,
            workflow=workflow,
            target_load_order=[t.get("name", "") for t in all_transforms_json if t.get("name", "").startswith("tgt_")],
        )

    # --- transformation classification ----------------------------------------

    @staticmethod
    def _classify_idmc_transformation(t_json: dict) -> str:
        """Map IDMC transformation type to a `Transformation.ttype` value.

        Reuses PowerCenter type strings where the semantics match (so the
        existing emitter dispatch in fabricshift_lite.emit_notebook works
        without changes for common types).
        """
        name = (t_json.get("name") or "").lower()
        da = t_json.get("dataAdapter") or {}
        type_system = (da.get("typeSystem") or "").lower()
        wo = da.get("writeOptions") or {}
        ops = wo.get("operations") or []

        if name.startswith("src_"):
            return "Source Qualifier"   # reuse — has customQuery / Pre+Post SQL
        if name.startswith("flt_"):
            return "Filter"             # NEW
        if name.startswith("lkp_"):
            return "Lookup Procedure"   # reuse — SFDC lookups still join semantically
        if name.startswith("tgt_"):
            if type_system == "salesforce":
                return "Salesforce Target"   # NEW
            if "delete" in [str(o).lower() for o in ops]:
                return "Oracle Delete Writer"   # NEW — queue-drain writer
            return "Relational Target"   # NEW — fallback
        return "Unknown IDMC Transformation"

    def _build_transformation(self, t_json: dict) -> Transformation:
        ttype = self._classify_idmc_transformation(t_json)
        fields = self._extract_fields(t_json)
        attrs = self._extract_attrs(t_json)
        expressions: dict[str, str] = {}
        return Transformation(
            name=t_json.get("name", ""),
            ttype=ttype,
            fields=fields,
            expressions=expressions,
            attrs=attrs,
        )

    def _extract_fields(self, t_json: dict) -> list[Field]:
        out: list[Field] = []
        for f in (t_json.get("fields") or []):
            ntype = (f.get("nativeType") or "string").lower()
            out.append(Field(
                name=f.get("name", ""),
                datatype=self._idmc_type_to_canonical(ntype),
                precision=int(f.get("precision", "0") or 0),
                scale=int(f.get("scale", "0") or 0),
                nullable=(str(f.get("nullable", "true")).lower() == "true"),
                keytype=("PRIMARY KEY" if str(f.get("key", "false")).lower() == "true" else ""),
            ))
        return out

    @staticmethod
    def _idmc_type_to_canonical(nt: str) -> str:
        """Map IDMC nativeType to the same canonical type strings the
        PowerCenter parser uses. The downstream tsql_type / pyspark_type
        properties on Field handle the rest."""
        nt = (nt or "").lower()
        if nt in ("varchar2", "varchar", "string", "char", "nvarchar2", "id", "reference", "url", "email", "phone", "picklist", "textarea"):
            return "varchar2"
        if nt in ("number", "decimal", "currency", "percent"):
            return "number(p,s)"
        if nt in ("int", "integer", "long"):
            return "number"
        if nt in ("date", "datetime"):
            return "date"
        if nt in ("boolean", "checkbox"):
            return "varchar2"  # represented as text in target
        return "varchar2"

    def _extract_attrs(self, t_json: dict) -> dict:
        """Lift IDMC properties into the same `attrs` dict the PowerCenter
        emitter expects (so SQL Override, Pre/Post SQL, lookup condition,
        multi-match policy, etc. flow through naturally)."""
        attrs: dict = {}

        # advancedProperties — common location for Pre/Post SQL, tracing, etc.
        for p in (t_json.get("advancedProperties") or []):
            n = p.get("name", "")
            v = p.get("value", "")
            if not n:
                continue
            attrs[n] = v
            # Mirror to PowerCenter-equivalent keys where naming differs
            if n == "Sql Override":
                attrs["Sql Query"] = v

        # Source / target: dataAdapter.object.customQuery
        da = t_json.get("dataAdapter") or {}
        obj = da.get("object") or {}
        if obj.get("customQuery"):
            attrs["Sql Query"] = obj["customQuery"]
        if obj.get("name"):
            attrs["Lookup table name"] = obj["name"]

        # Target write options
        wo = da.get("writeOptions") or {}
        if wo:
            ops = wo.get("operations") or []
            if ops:
                attrs["SFDC Operation"] = ", ".join(ops) if isinstance(ops, list) else str(ops)
            upo = wo.get("upsertOptions") or {}
            if upo.get("idField"):
                attrs["Upsert Key Field"] = upo["idField"]
            for k_in, k_out in [
                ("setFieldsToNull", "Set Fields To Null"),
                ("useBulkApi", "Use Bulk API"),
                ("useBulkApiV2", "Use Bulk API V2"),
                ("batchSize", "Batch Size"),
                ("truncate", "Truncate target table option"),
            ]:
                if k_in in wo:
                    attrs[k_out] = str(wo[k_in])

        # Lookup conditions
        lc = t_json.get("lookupConditions") or []
        if lc:
            parts = []
            for c in lc:
                parts.append(f"{c.get('leftOperand', '')} {c.get('operator', '=')} {c.get('rightOperand', '')}")
            attrs["Lookup condition"] = " AND ".join(parts)

        # Filter
        if "advancedFilterCondition" in t_json:
            attrs["Filter Condition"] = t_json["advancedFilterCondition"]
            attrs["Source Filter"] = t_json["advancedFilterCondition"]

        # Multi-match — IDMC uses different config; map to PowerCenter idiom
        if t_json.get("inputSorted") is not None:
            attrs["Sorted Input"] = str(t_json.get("inputSorted"))

        # Lookup caching toggle (IDMC carries it in advancedProperties typically)
        for p in (t_json.get("advancedProperties") or []):
            if p.get("name") == "Lookup caching enabled":
                attrs["Lookup caching enabled"] = p.get("value", "")

        return attrs

    # --- source / target ------------------------------------------------------

    @staticmethod
    def _find_source_transform(transforms: list[dict]) -> dict | None:
        for t in transforms:
            name = (t.get("name") or "").lower()
            da = t.get("dataAdapter") or {}
            if name.startswith("src_"):
                return t
            if da.get("objectType") == "QUERY":
                return t
        return transforms[0] if transforms else None

    @staticmethod
    def _find_primary_sfdc_target(transforms: list[dict]) -> dict | None:
        """The primary SFDC target — the one that does the Upsert/Update on Account."""
        for t in transforms:
            name = (t.get("name") or "").lower()
            da = t.get("dataAdapter") or {}
            if name.startswith("tgt_") and (da.get("typeSystem") or "").lower() == "salesforce":
                return t
        # fallback: first target
        for t in transforms:
            if (t.get("name") or "").lower().startswith("tgt_"):
                return t
        return None

    def _build_source(self, src_json: dict | None, mapping_name: str) -> Source:
        if not src_json:
            return Source(name=f"{mapping_name}_source", db_name="Oracle", owner="(IDMC source)")
        return Source(
            name=src_json.get("name", "unknown_source"),
            db_name="Oracle",
            owner="(IDMC source connection)",
            fields=self._extract_fields(src_json),
        )

    def _build_target(self, tgt_json: dict | None, mapping_name: str) -> Target:
        if not tgt_json:
            return Target(name=f"{mapping_name}_target", db_name="Salesforce", fields=[])
        da = tgt_json.get("dataAdapter") or {}
        obj = da.get("object") or {}
        sfdc_obj_name = obj.get("name") or tgt_json.get("name", "")
        return Target(
            name=sfdc_obj_name or tgt_json.get("name", ""),
            db_name=(da.get("typeSystem") or "Salesforce"),
            fields=[],  # SFDC target fields are managed Salesforce metadata; we don't emit DDL for them
        )

    def _extract_description(self, src_json: dict | None) -> str:
        if not src_json:
            return ""
        # Look for any description-like field
        for p in (src_json.get("advancedProperties") or []):
            if p.get("name", "").lower() == "description" and p.get("value"):
                return p["value"]
        return "IDMC near-real-time integration — Oracle → Salesforce (5-min polling pattern)."

    # --- session / workflow info ---------------------------------------------

    def _build_session_info(self, src_json: dict | None, tgt_json: dict | None, mapping_name: str) -> SessionInfo:
        # IDMC: Mapping Task (MT) carries the runtime parameters — not in the
        # DTEMPLATE we have. We capture what we can and flag the gap.
        info = SessionInfo(
            name=f"MT_{mapping_name}",
            mapping_name=mapping_name,
            source_conn="(IDMC source — confirm via MT export)",
            target_conn="(IDMC target — confirm via MT export)",
            target_load_type="REST",
            truncate=False,
            commit_interval=200,
        )
        if tgt_json:
            da = tgt_json.get("dataAdapter") or {}
            wo = da.get("writeOptions") or {}
            if wo.get("batchSize"):
                info.commit_interval = int(wo["batchSize"])
        # Capture queue-drain Post SQL if present (mapping #5 pattern)
        if src_json:
            for p in (src_json.get("advancedProperties") or []):
                if p.get("name") == "Post SQL" and p.get("value"):
                    info.post_sql = p["value"]
                if p.get("name") == "Pre SQL" and p.get("value"):
                    info.pre_sql = p["value"]
        return info

    @staticmethod
    def _build_workflow_info(mapping_name: str) -> WorkflowInfo:
        # IDMC schedule lives in the MT — not exposed in DTEMPLATE.
        # Default to 5-min cadence consistent with SOW SC-08 (current IDMC SLA).
        return WorkflowInfo(
            name=f"WF_{mapping_name}",
            folder="INFA_INTEGRATIONS",
            schedule_type="RECURRING",
            recurring_days=0,
            recurring_hours=0,
            recurring_minutes=5,
            start_time="(MT export needed for actual schedule)",
        )

    # --- instances / connectors (for downstream emitter compat) --------------

    @staticmethod
    def _build_instances(all_transforms_json: list[dict]) -> list[Instance]:
        out: list[Instance] = []
        for t in all_transforms_json:
            name = t.get("name", "")
            n_lower = name.lower()
            if n_lower.startswith("src_"):
                out.append(Instance(name=name, transformation_name=name, transformation_type="Source Definition", type_="SOURCE"))
            elif n_lower.startswith("tgt_"):
                out.append(Instance(name=name, transformation_name=name, transformation_type="Target Definition", type_="TARGET"))
            else:
                out.append(Instance(name=name, transformation_name=name, transformation_type="Transformation", type_="TRANSFORMATION"))
        return out

    @staticmethod
    def _build_connectors(content: dict) -> list[Connector]:
        # Connector reconstruction from `links` is detailed work; for the MVP
        # we leave this empty (the emitters work off transformation order +
        # explicit fields). Phase 2 of the IDMC parser will resolve precise
        # field-level wiring from manualMappings.
        return []


# Convenience: top-level helper so callers can just write a single line.
def parse_idmc_zip(zip_path: str) -> Mapping:
    return IdmcDtemplateParser(zip_path).parse()
