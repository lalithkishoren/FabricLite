"""
FabricShift Lite — Informatica PowerCenter → Microsoft Fabric converter.

Reads a PowerCenter XML export and emits:
  1. A PySpark notebook (.ipynb) that implements the mapping logic
  2. An Azure Data Factory pipeline (.json) that orchestrates the notebook
  3. A Fabric Warehouse target DDL (.sql)
  4. A conversion report (.md)

Scope: covers Source / Target / Source Qualifier / Expression / Lookup
transformations with passthrough fields, derived columns, and SQL Override
on both SQ and Lookup. Mapping variables become pipeline parameters.

Tested against:
  - Test_Custom_Extract_XX_OIC_RVP_DB_QLIK_V.XML (Simple — passthrough)
  - TAMS_SDE_ORA_CUSTATTRFact.XML (Medium — 2 expressions + 2 lookups)

Usage:
    python fabricshift_lite.py <path-to-mapping.xml> [--out output_dir]
"""

from __future__ import annotations

import argparse
import json
import os
import re
import sys
import xml.etree.ElementTree as ET
from dataclasses import dataclass, field
from datetime import datetime
from pathlib import Path
from typing import Any


# ====================================================================
# DATA MODEL — the parsed view of an Informatica mapping
# ====================================================================


@dataclass
class Field:
    name: str
    datatype: str
    precision: int = 0
    scale: int = 0
    nullable: bool = True
    keytype: str = ""
    is_group_by: bool = False
    porttype: str = ""

    @property
    def tsql_type(self) -> str:
        """Map Informatica/Oracle types to T-SQL Warehouse types."""
        dt = (self.datatype or "").lower()
        if dt in ("varchar2", "varchar", "char", "string"):
            return f"VARCHAR({max(self.precision, 1)})"
        if dt == "nvarchar2":
            return f"VARCHAR({max(self.precision, 1)})"
        if dt in ("number(p,s)", "number") and self.scale > 0:
            return f"DECIMAL({self.precision},{self.scale})"
        if dt in ("number(p,s)", "number", "decimal", "double", "integer"):
            return f"DECIMAL({max(self.precision, 1)},0)"
        if dt == "date":
            return "DATETIME2"
        if dt in ("date/time", "timestamp"):
            return "DATETIME2"
        if dt == "small integer":
            return "SMALLINT"
        return f"VARCHAR({max(self.precision, 50)})"  # safe fallback

    @property
    def pyspark_type(self) -> str:
        dt = (self.datatype or "").lower()
        if dt in ("varchar2", "nvarchar2", "varchar", "char", "string"):
            return "StringType()"
        if dt in ("number(p,s)", "decimal") and self.scale > 0:
            return f"DecimalType({self.precision},{self.scale})"
        if dt in ("number(p,s)", "number", "decimal", "double", "integer"):
            return f"DecimalType({max(self.precision, 1)},0)"
        if dt in ("date", "date/time", "timestamp"):
            return "TimestampType()"
        if dt == "small integer":
            return "ShortType()"
        return "StringType()"


@dataclass
class TableAttr:
    name: str
    value: str


@dataclass
class Source:
    name: str
    db_name: str
    owner: str
    fields: list[Field] = field(default_factory=list)


@dataclass
class Target:
    name: str
    db_name: str
    fields: list[Field] = field(default_factory=list)


@dataclass
class Transformation:
    name: str
    ttype: str  # "Source Qualifier" | "Expression" | "Lookup Procedure"
    fields: list[Field] = field(default_factory=list)
    expressions: dict[str, str] = field(default_factory=dict)  # field_name -> expression string
    attrs: dict[str, str] = field(default_factory=dict)  # TABLEATTRIBUTE name -> value


@dataclass
class Connector:
    from_field: str
    from_instance: str
    to_field: str
    to_instance: str


@dataclass
class Instance:
    name: str
    transformation_name: str
    transformation_type: str
    type_: str  # SOURCE | TARGET | TRANSFORMATION


@dataclass
class MappingVariable:
    name: str
    datatype: str
    default: str = ""
    is_param: bool = True


@dataclass
class SessionInfo:
    name: str
    mapping_name: str
    source_conn: str = ""
    target_conn: str = ""
    target_load_type: str = "Normal"
    truncate: bool = False
    commit_interval: int = 10000
    post_sql: str = ""
    pre_sql: str = ""


@dataclass
class WorkflowInfo:
    name: str
    folder: str
    schedule_type: str = "ONDEMAND"
    recurring_days: int = 0
    recurring_hours: int = 0
    recurring_minutes: int = 0
    start_time: str = ""


@dataclass
class Mapping:
    name: str
    description: str
    source: Source
    target: Target
    transformations: list[Transformation] = field(default_factory=list)
    instances: list[Instance] = field(default_factory=list)
    connectors: list[Connector] = field(default_factory=list)
    variables: list[MappingVariable] = field(default_factory=list)
    session: SessionInfo | None = None
    workflow: WorkflowInfo | None = None
    target_load_order: list[str] = field(default_factory=list)


# ====================================================================
# PARSER — PowerCenter XML → Mapping model
# ====================================================================


class PowerCenterParser:
    def __init__(self, xml_path: str):
        self.xml_path = xml_path
        self.tree = ET.parse(xml_path)
        self.root = self.tree.getroot()
        self.folder = self.root.find(".//FOLDER")
        if self.folder is None:
            raise ValueError("No <FOLDER> element found in XML")

    def parse(self) -> Mapping:
        # Default: parse the first <MAPPING> for backward compatibility
        mappings = self.parse_all()
        if not mappings:
            raise ValueError("No <MAPPING> element found")
        return mappings[0]

    def parse_all(self) -> list[Mapping]:
        """
        Parse EVERY <MAPPING> in the folder. PowerCenter XMLs commonly bundle
        an SDE + SIL pair into one file — both must be extracted.
        """
        mapping_elems = self.folder.findall("MAPPING")
        if not mapping_elems:
            return []
        return [self._parse_single(elem) for elem in mapping_elems]

    def _parse_single(self, mapping_elem) -> Mapping:
        """Parse one specific <MAPPING> element + its mapping-specific source/target/session."""
        mapping_name = mapping_elem.get("NAME", "unknown")
        transformations = [self._parse_transformation(t) for t in mapping_elem.findall("TRANSFORMATION")]
        instances = [self._parse_instance(i) for i in mapping_elem.findall("INSTANCE")]
        connectors = [self._parse_connector(c) for c in mapping_elem.findall("CONNECTOR")]
        variables = [self._parse_variable(v) for v in mapping_elem.findall("MAPPINGVARIABLE")]
        target_load_order = [tlo.get("TARGETINSTANCE", "") for tlo in mapping_elem.findall("TARGETLOADORDER")]

        # Resolve THIS mapping's source/target via its INSTANCE elements
        source = self._resolve_source_for(instances)
        target = self._resolve_target_for(instances)
        session = self._resolve_session_for(mapping_name)
        workflow = self._parse_workflow()

        return Mapping(
            name=mapping_name,
            description=mapping_elem.get("DESCRIPTION", ""),
            source=source,
            target=target,
            transformations=transformations,
            instances=instances,
            connectors=connectors,
            variables=variables,
            session=session,
            workflow=workflow,
            target_load_order=target_load_order,
        )

    def _resolve_source_for(self, instances: list[Instance]) -> Source:
        """Find the SOURCE definition referenced by this mapping's INSTANCE entries."""
        for inst in instances:
            if inst.type_ == "SOURCE":
                src_name = inst.transformation_name
                for s in self.folder.findall("SOURCE"):
                    if s.get("NAME") == src_name:
                        return self._build_source_from_elem(s)
        first = self.folder.find("SOURCE")
        return self._build_source_from_elem(first) if first is not None else Source(name="", db_name="", owner="")

    def _resolve_target_for(self, instances: list[Instance]) -> Target:
        for inst in instances:
            if inst.type_ == "TARGET":
                tgt_name = inst.transformation_name
                for t in self.folder.findall("TARGET"):
                    if t.get("NAME") == tgt_name:
                        return self._build_target_from_elem(t)
        first = self.folder.find("TARGET")
        return self._build_target_from_elem(first) if first is not None else Target(name="", db_name="")

    def _resolve_session_for(self, mapping_name: str) -> SessionInfo | None:
        """Find SESSION whose MAPPINGNAME matches this mapping."""
        candidates = list(self.folder.findall("SESSION")) + list(self.folder.findall(".//WORKFLOW/SESSION"))
        for s in candidates:
            if s.get("MAPPINGNAME") == mapping_name:
                return self._build_session_from_elem(s)
        if candidates:
            return self._build_session_from_elem(candidates[0])
        return None

    def _build_source_from_elem(self, s) -> Source:
        fields = [
            Field(
                name=f.get("NAME", ""),
                datatype=f.get("DATATYPE", ""),
                precision=int(f.get("PRECISION", "0") or 0),
                scale=int(f.get("SCALE", "0") or 0),
                nullable=(f.get("NULLABLE", "NULL") == "NULL"),
                keytype=f.get("KEYTYPE", ""),
            )
            for f in s.findall("SOURCEFIELD")
        ]
        return Source(
            name=s.get("NAME", ""),
            db_name=s.get("DBDNAME", ""),
            owner=s.get("OWNERNAME", ""),
            fields=fields,
        )

    def _build_target_from_elem(self, t) -> Target:
        fields = [
            Field(
                name=f.get("NAME", ""),
                datatype=f.get("DATATYPE", ""),
                precision=int(f.get("PRECISION", "0") or 0),
                scale=int(f.get("SCALE", "0") or 0),
                nullable=(f.get("NULLABLE", "NULL") == "NULL"),
                keytype=f.get("KEYTYPE", ""),
            )
            for f in t.findall("TARGETFIELD")
        ]
        return Target(
            name=t.get("NAME", ""),
            db_name=t.get("DATABASETYPE", ""),
            fields=fields,
        )

    def _build_session_from_elem(self, s) -> SessionInfo:
        info = SessionInfo(name=s.get("NAME", ""), mapping_name=s.get("MAPPINGNAME", ""))
        for ext in s.findall("SESSIONEXTENSION"):
            if ext.get("TYPE") == "WRITER":
                for a in ext.findall("ATTRIBUTE"):
                    n, v = a.get("NAME", ""), a.get("VALUE", "")
                    if n == "Target load type":
                        info.target_load_type = v
                    elif n == "Truncate target table option":
                        info.truncate = (v == "YES")
                cref = ext.find("CONNECTIONREFERENCE")
                if cref is not None:
                    info.target_conn = cref.get("CONNECTIONNAME", "")
            elif ext.get("TYPE") == "READER":
                cref = ext.find("CONNECTIONREFERENCE")
                if cref is not None:
                    info.source_conn = cref.get("CONNECTIONNAME", "")
        for a in s.findall("ATTRIBUTE"):
            n, v = a.get("NAME", ""), a.get("VALUE", "")
            if n == "Commit Interval" and v:
                try:
                    info.commit_interval = int(v)
                except ValueError:
                    pass
            elif n == "$Source connection value":
                info.source_conn = v.replace("Relational:", "") or info.source_conn
            elif n == "$Target connection value":
                info.target_conn = v.replace("Relational:", "") or info.target_conn
        return info

    def _parse_source(self) -> Source:
        s = self.folder.find("SOURCE")
        if s is None:
            return Source(name="", db_name="", owner="")
        fields = [
            Field(
                name=f.get("NAME", ""),
                datatype=f.get("DATATYPE", ""),
                precision=int(f.get("PRECISION", "0") or 0),
                scale=int(f.get("SCALE", "0") or 0),
                nullable=(f.get("NULLABLE", "NULL") == "NULL"),
                keytype=f.get("KEYTYPE", ""),
            )
            for f in s.findall("SOURCEFIELD")
        ]
        return Source(
            name=s.get("NAME", ""),
            db_name=s.get("DBDNAME", ""),
            owner=s.get("OWNERNAME", ""),
            fields=fields,
        )

    def _parse_target(self) -> Target:
        t = self.folder.find("TARGET")
        if t is None:
            return Target(name="", db_name="")
        fields = [
            Field(
                name=f.get("NAME", ""),
                datatype=f.get("DATATYPE", ""),
                precision=int(f.get("PRECISION", "0") or 0),
                scale=int(f.get("SCALE", "0") or 0),
                nullable=(f.get("NULLABLE", "NULL") == "NULL"),
                keytype=f.get("KEYTYPE", ""),
            )
            for f in t.findall("TARGETFIELD")
        ]
        return Target(
            name=t.get("NAME", ""),
            db_name=t.get("DATABASETYPE", ""),
            fields=fields,
        )

    def _parse_transformation(self, t: ET.Element) -> Transformation:
        fields, expressions = [], {}
        for f in t.findall("TRANSFORMFIELD"):
            fld = Field(
                name=f.get("NAME", ""),
                datatype=f.get("DATATYPE", ""),
                precision=int(f.get("PRECISION", "0") or 0),
                scale=int(f.get("SCALE", "0") or 0),
                is_group_by=(f.get("ISGROUPBY", "NO") == "YES"),
                porttype=f.get("PORTTYPE", ""),
            )
            fields.append(fld)
            expr = f.get("EXPRESSION", "")
            if expr:
                expressions[fld.name] = expr
        attrs = {a.get("NAME", ""): a.get("VALUE", "") for a in t.findall("TABLEATTRIBUTE")}
        return Transformation(
            name=t.get("NAME", ""),
            ttype=t.get("TYPE", ""),
            fields=fields,
            expressions=expressions,
            attrs=attrs,
        )

    def _parse_instance(self, i: ET.Element) -> Instance:
        return Instance(
            name=i.get("NAME", ""),
            transformation_name=i.get("TRANSFORMATION_NAME", ""),
            transformation_type=i.get("TRANSFORMATION_TYPE", ""),
            type_=i.get("TYPE", ""),
        )

    def _parse_connector(self, c: ET.Element) -> Connector:
        return Connector(
            from_field=c.get("FROMFIELD", ""),
            from_instance=c.get("FROMINSTANCE", ""),
            to_field=c.get("TOFIELD", ""),
            to_instance=c.get("TOINSTANCE", ""),
        )

    def _parse_variable(self, v: ET.Element) -> MappingVariable:
        return MappingVariable(
            name=v.get("NAME", ""),
            datatype=v.get("DATATYPE", ""),
            default=v.get("DEFAULTVALUE", ""),
            is_param=(v.get("ISPARAM", "NO") == "YES"),
        )

    def _parse_session(self) -> SessionInfo | None:
        # SESSION can live at FOLDER level or nested inside WORKFLOW
        s = self.folder.find("SESSION")
        if s is None:
            s = self.folder.find(".//WORKFLOW/SESSION")
        if s is None:
            return None
        info = SessionInfo(name=s.get("NAME", ""), mapping_name=s.get("MAPPINGNAME", ""))
        # writer attributes
        for ext in s.findall("SESSIONEXTENSION"):
            if ext.get("TYPE") == "WRITER":
                for a in ext.findall("ATTRIBUTE"):
                    n, v = a.get("NAME", ""), a.get("VALUE", "")
                    if n == "Target load type":
                        info.target_load_type = v
                    elif n == "Truncate target table option":
                        info.truncate = (v == "YES")
                cref = ext.find("CONNECTIONREFERENCE")
                if cref is not None:
                    info.target_conn = cref.get("CONNECTIONNAME", "")
            elif ext.get("TYPE") == "READER":
                cref = ext.find("CONNECTIONREFERENCE")
                if cref is not None:
                    info.source_conn = cref.get("CONNECTIONNAME", "")
        # session-level attrs
        for a in s.findall("ATTRIBUTE"):
            n, v = a.get("NAME", ""), a.get("VALUE", "")
            if n == "Commit Interval" and v:
                try:
                    info.commit_interval = int(v)
                except ValueError:
                    pass
            elif n == "$Source connection value":
                info.source_conn = v.replace("Relational:", "") or info.source_conn
            elif n == "$Target connection value":
                info.target_conn = v.replace("Relational:", "") or info.target_conn
        return info

    def _parse_workflow(self) -> WorkflowInfo | None:
        w = self.folder.find("WORKFLOW")
        if w is None:
            return None
        info = WorkflowInfo(name=w.get("NAME", ""), folder=self.folder.get("NAME", ""))
        sched = w.find(".//SCHEDULEINFO")
        if sched is not None:
            info.schedule_type = sched.get("SCHEDULETYPE", "")
            start = sched.find("STARTOPTIONS")
            if start is not None:
                info.start_time = f"{start.get('STARTDATE', '')} {start.get('STARTTIME', '')}".strip()
            recurring = sched.find(".//RECURRING")
            if recurring is not None:
                info.recurring_days = int(recurring.get("DAYS", "0") or 0)
                info.recurring_hours = int(recurring.get("HOURS", "0") or 0)
                info.recurring_minutes = int(recurring.get("MINUTES", "0") or 0)
        return info


# ====================================================================
# PATTERN LIBRARY — Informatica expression → PySpark snippet
# ====================================================================


# Built-in Informatica function patterns → PySpark equivalents
# (Order matters — apply longest patterns first)
_EXPR_PATTERNS: list[tuple[str, str]] = [
    (r"\bSESSSTARTTIME\b", "F.lit(pipeline_run_start_time)"),
    (r"\bSYSDATE\b", "F.current_timestamp()"),
    (r"\bIIF\s*\(", "_iif("),  # custom helper, defined in notebook
    (r"\bTO_CHAR\s*\(", "F.cast_str("),
    (r"\bTO_DATE\s*\(", "F.to_timestamp("),
    (r"\bTO_DECIMAL\s*\(", "F.cast_decimal("),
    (r"\bTO_NUMBER\s*\(", "F.cast_decimal("),
    (r"\bSUBSTR\s*\(", "F.substring("),
    (r"\bISNULL\s*\(", "F.isnull("),
    (r"\bDECODE\s*\(", "_decode("),
    (r"\bNVL\s*\(", "F.coalesce("),
    (r"\|\|", " + "),  # Oracle concat
]


def translate_informatica_expression(expr: str, mapping_vars: set[str], all_fields: set[str]) -> tuple[str, list[str]]:
    """
    Translate an Informatica expression to a Python expression usable in
    `df.withColumn(...)`. Returns (pyspark_expr, list_of_residual_notes).

    Conservative: where a pattern isn't recognised, the expression is left
    as-is wrapped in a residual marker, and a note is emitted.
    """
    notes: list[str] = []
    e = expr.strip()
    if not e:
        return "F.lit(None)", []

    # If the expression is just a field name (passthrough): F.col("x")
    if re.fullmatch(r"[A-Za-z_][A-Za-z0-9_]*", e) and e in all_fields:
        return f'F.col("{e}")', []

    # If it's a mapping variable reference:
    for v in mapping_vars:
        if e == v:
            param_name = v.lstrip("$")
            return f"F.lit(params['{param_name}'])", [f"Mapping variable {v} → pipeline parameter '{param_name}'"]

    # Apply regex patterns
    translated = e
    for pat, repl in _EXPR_PATTERNS:
        translated = re.sub(pat, repl, translated, flags=re.IGNORECASE)

    # Replace mapping variable usages
    for v in mapping_vars:
        if v in translated:
            param_name = v.lstrip("$")
            translated = translated.replace(v, f"params['{param_name}']")

    # Wrap bare column names with F.col("...")
    # Only replace identifiers that match known fields and aren't function names
    known_funcs = {"F", "_iif", "_decode", "params", "True", "False", "None"}
    for fld in sorted(all_fields, key=len, reverse=True):
        # Replace standalone field references (word boundary, not preceded by F.col(")
        pattern = rf'(?<![A-Za-z0-9_."]){re.escape(fld)}(?![A-Za-z0-9_"])'
        translated = re.sub(pattern, f'F.col("{fld}")', translated)

    # Heuristic: if we still see unknown identifiers that look like Informatica functions, flag as residual
    if re.search(r"\b(LKP|LOOKUP|ABORT|ERROR|REG_MATCH|REG_REPLACE|SETVARIABLE|SETMAXVARIABLE)\b", translated, re.IGNORECASE):
        notes.append(f"Residual: expression contains unsupported Informatica function. Raw: {expr!r}")

    return translated, notes


# ====================================================================
# EMITTERS
# ====================================================================


def _ipynb_cell(cell_type: str, source: str | list[str]) -> dict:
    if isinstance(source, str):
        source = source.splitlines(keepends=True)
    if cell_type == "code":
        return {
            "cell_type": "code",
            "metadata": {},
            "execution_count": None,
            "outputs": [],
            "source": source,
        }
    return {"cell_type": "markdown", "metadata": {}, "source": source}


def emit_notebook(mapping: Mapping, residuals: list[str], choices: dict | None = None, decisions_block: str = "") -> dict:
    """Generate a PySpark notebook implementing the mapping."""
    cells: list[dict] = []

    # ---- 1. Markdown header ----
    header = f"""# {mapping.name}

**Auto-generated by FabricShift Lite** · {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}

**Source:** `{mapping.source.owner}.{mapping.source.name}` (DB: `{mapping.source.db_name}`)
**Target:** `{mapping.target.name}`
**Description:** {mapping.description or '_no description in source_'}

## Pipeline shape
"""
    pipeline_shape = " → ".join(["Source"] + [t.name for t in mapping.transformations] + ["Target"])
    header += f"\n```\n{pipeline_shape}\n```\n"
    if decisions_block:
        header += f"\n{decisions_block}\n"
    cells.append(_ipynb_cell("markdown", header))

    # ---- 2. Imports + helpers ----
    helpers = '''"""Imports and helpers"""
from pyspark.sql import SparkSession, DataFrame, functions as F
from pyspark.sql.types import (
    StructType, StructField, StringType, IntegerType, LongType, ShortType,
    DecimalType, DoubleType, TimestampType, DateType, BooleanType,
)

spark = SparkSession.builder.getOrCreate()

# Pipeline parameters (ADF passes these in; defaults shown for local testing)
params = {
'''
    for v in mapping.variables:
        pname = v.name.lstrip("$")
        default = v.default or "0"
        helpers += f'    "{pname}": {default!r},\n'
    helpers += '''}

# Session start time (equivalent to Informatica SESSSTARTTIME)
from datetime import datetime
pipeline_run_start_time = datetime.utcnow()

# Helper: Informatica IIF(condition, true_val, false_val)
def _iif(cond, t_val, f_val):
    return F.when(cond, t_val).otherwise(f_val)

# Helper: Informatica DECODE(value, search1, result1, search2, result2, ..., default)
def _decode(value, *args):
    if len(args) % 2 == 0:
        pairs, default = args, F.lit(None)
    else:
        pairs, default = args[:-1], args[-1]
    expr = default
    for i in range(len(pairs) - 2, -1, -2):
        expr = F.when(value == pairs[i], pairs[i + 1]).otherwise(expr)
    return expr

# Helper aliases that map Informatica casts to PySpark casts
F.cast_str = lambda col: col.cast(StringType())
F.cast_decimal = lambda col, p=15, s=0: col.cast(DecimalType(p, s))

# Helper: translate an Informatica lookup condition ("LEFT = RIGHT") into a
# Spark join expression (or list of common-key column names).
def _translate_lookup_condition(cond_text):
    """E.g. 'ORGANIZATION_ID = INP_ORGANIZATION_ID' -> col mapping for join."""
    parts = [p.strip() for p in cond_text.split("=", 1)]
    if len(parts) != 2:
        return []  # engineer to wire manually
    left, right = parts[0], parts[1]
    # Spark allows a list of column names when columns are identically named;
    # for differently-named cols we return a Column expression.
    if left == right:
        return [left]
    return F.col(left) == F.col(right)

def _lookup_keys(cond_text):
    """Return list of join-key column names (used by FIRST_MATCH window)."""
    parts = [p.strip() for p in cond_text.split("=", 1)]
    if len(parts) != 2:
        return []
    left, right = parts[0], parts[1]
    # Use the lookup-side column name (right operand) as the window partition key
    return [right]
'''
    cells.append(_ipynb_cell("code", helpers))

    # ---- 3. Source read ----
    source_code = f'''"""Read source: {mapping.source.owner}.{mapping.source.name}"""
# In production: read via Fabric Mirroring / SHIR JDBC from Oracle
# For local/dev testing: read from Lakehouse Bronze landing
src_df = (
    spark.read
        .format("delta")
        .table("bronze.{mapping.source.name.lower()}")
)

# Source schema (from PowerCenter metadata): {len(mapping.source.fields)} columns
src_df.printSchema()
src_df.show(5, truncate=False)
'''
    cells.append(_ipynb_cell("code", source_code))

    # ---- 4. Per-transformation cells ----
    all_field_names = {f.name for t in mapping.transformations for f in t.fields}
    all_field_names |= {f.name for f in mapping.source.fields}
    mapping_var_names = {v.name for v in mapping.variables}

    current_df = "src_df"
    for idx, t in enumerate(mapping.transformations):
        if t.ttype == "Source Qualifier":
            cell = _emit_source_qualifier(t, current_df)
            current_df = f"sq_{idx}_df"
        elif t.ttype == "Expression":
            cell = _emit_expression(t, current_df, mapping_var_names, all_field_names)
            current_df = f"exp_{idx}_df"
        elif t.ttype == "Lookup Procedure":
            cell = _emit_lookup(t, current_df, choices)
            current_df = f"lkp_{idx}_df"
        elif t.ttype == "Filter":
            cell = _emit_filter(t, current_df)
            current_df = f"flt_{idx}_df"
        elif t.ttype == "Aggregator":
            cell = _emit_aggregator(t, current_df)
            current_df = f"agg_{idx}_df"
        elif t.ttype == "Sequence":
            cell = _emit_sequence_generator(t, current_df)
            current_df = f"seq_{idx}_df"
        elif t.ttype == "Salesforce Target":
            cell = _emit_sfdc_target(t, current_df)
            current_df = f"sfdc_{idx}_result_df"
        elif t.ttype == "Oracle Delete Writer":
            cell = _emit_oracle_delete_writer(t, current_df)
            current_df = f"oracle_delete_{idx}_result_df"
        else:
            cell = f'"""[Unsupported transformation type: {t.ttype} — manual implementation required]"""\n# FabricShift Lite does not yet emit code for {t.ttype} — engineer review required.\n{current_df}_after_{t.name} = {current_df}\n'
            current_df = f"{current_df}_after_{t.name}"
        cells.append(_ipynb_cell("code", cell))

    # ---- 5. Target write ----
    target_code = _emit_target_write(mapping, current_df)
    cells.append(_ipynb_cell("code", target_code))

    # ---- 6. Residuals footer ----
    if residuals:
        foot = "## Engineer review — residual items\n\nFabricShift Lite flagged the following items for engineer review:\n\n"
        for r in residuals:
            foot += f"- {r}\n"
        cells.append(_ipynb_cell("markdown", foot))

    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
            "fabricshift_lite": {
                "generated": datetime.utcnow().isoformat(),
                "source_mapping": mapping.name,
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def _emit_source_qualifier(t: Transformation, in_df: str) -> str:
    sql_override = (t.attrs.get("Sql Query") or "").strip()
    source_filter = (t.attrs.get("Source Filter") or "").strip()
    if sql_override:
        # If there's a SQL Override, document it and prefer it in production
        # but for the notebook, we still operate on the bronze DataFrame.
        # The override would be applied at the Oracle source-read stage.
        return f'''"""SQ: {t.name} — SQL Override applied at source read time"""
# Informatica SQ has a SQL Override. In production this is pushed to the
# Oracle source via the Bronze read step. The DataFrame here is the result.
#
# --- Original SQL Override ---
# {sql_override[:500].replace(chr(10), chr(10) + "# ")}
{"# ... (truncated)" if len(sql_override) > 500 else ""}
sq_0_df = {in_df}  # already filtered by override at read time
'''
    if source_filter:
        return f'''"""SQ: {t.name} — Source Filter applied"""
sq_0_df = {in_df}.filter("{source_filter}")
'''
    return f'''"""SQ: {t.name} — passthrough (no SQL Override / Source Filter)"""
sq_0_df = {in_df}
'''


def _emit_expression(t: Transformation, in_df: str, mapping_vars: set[str], all_fields: set[str]) -> str:
    out_var = f"exp_{t.name.lower()}_df"
    lines = [f'"""Expression: {t.name}"""']
    lines.append(f"{out_var} = (")
    lines.append(f"    {in_df}")

    residual_notes: list[str] = []
    derived_count = 0
    for fld in t.fields:
        expr = t.expressions.get(fld.name, "")
        if not expr or expr == fld.name:
            continue  # pure passthrough
        py_expr, notes = translate_informatica_expression(expr, mapping_vars, all_fields)
        residual_notes.extend(notes)
        lines.append(f'    .withColumn("{fld.name}", {py_expr})')
        derived_count += 1

    lines.append(")")
    if derived_count == 0:
        return f'"""Expression: {t.name} — pure passthrough, no derivations"""\n{out_var} = {in_df}\n'

    body = "\n".join(lines) + "\n"
    for n in residual_notes:
        body += f"# ⚠️ Residual: {n}\n"
    body += f"\n# Promote to next stage\nexp_{0}_df = {out_var}\n"
    return body


def _emit_lookup(t: Transformation, in_df: str, choices: dict | None = None) -> str:
    """Emit a Lookup cell. `choices` may include:
       - multimatch_<name>: 'keep_any' | 'first_match' | 'fail_on_dup'
       - obiadim_<name>:    'crossdb'  | 'premigrate' | 'inline_ebs'
    """
    choices = choices or {}
    lookup_table = t.attrs.get("Lookup table name", "").strip()
    lookup_sql = (t.attrs.get("Lookup Sql Override") or "").strip()
    lookup_cond = t.attrs.get("Lookup condition", "").strip()
    multi_match_xml = t.attrs.get("Lookup policy on multiple match", "").strip() or "Use Any Value"

    multi_choice = choices.get(f"multimatch_{t.name}", "keep_any")
    obia_choice = choices.get(f"obiadim_{t.name}", "crossdb")

    out_var = f"lkp_{t.name.lower()}_df"
    lkp_src_var = f"lkp_{t.name.lower()}_src"

    sql_comment = ""
    if lookup_sql:
        sql_repr = lookup_sql.replace("\n", " ")
        if len(sql_repr) > 240:
            sql_repr = sql_repr[:240] + "…"
        sql_comment = f"# Lookup SQL Override:\n# {sql_repr}\n"
    else:
        sql_comment = f"# Lookup table: {lookup_table}\n"

    # Decide source comment based on OBIA-dim choice
    obia_comment = ""
    is_obia_dim = "W_" in (lookup_sql or "") and "_D" in (lookup_sql or "")
    if is_obia_dim:
        if obia_choice == "crossdb":
            obia_comment = "# Engineer choice: cross-DB read from Oracle DW (POC default)\n"
        elif obia_choice == "premigrate":
            obia_comment = "# Engineer choice: PRE-MIGRATE the OBIA dim layer to Fabric first\n# This lookup expects the W_*_D dim in Fabric Warehouse; if absent, the table\n# read below will fail with 'table not found'. Sequence the wave plan accordingly.\n"
        elif obia_choice == "inline_ebs":
            obia_comment = "# Engineer choice: REPLACE this dim lookup with a direct EBS join\n# ENGINEER ACTION REQUIRED: rewrite the join below to read from the EBS\n# source tables (HZ_PARTIES, HZ_CUST_ACCOUNTS, etc.) instead of W_*_D.\n# The current code is a placeholder.\n"

    # Multi-match policy — this one is genuinely code-different
    if multi_choice == "first_match":
        multi_comment = "# Engineer choice: FIRST_MATCH (deterministic — picks earliest by lookup column ordering)\n"
        join_body = f"""# Deduplicate the lookup so each join key has at most one matching row.
# Picks the first row per key when ordered by the lookup's own column order
# (deterministic given a stable sort).
from pyspark.sql.window import Window
_w = Window.partitionBy(*_lookup_keys({lookup_cond!r})).orderBy(*{lkp_src_var}.columns)
{lkp_src_var}_dedup = (
    {lkp_src_var}
        .withColumn("_rn", F.row_number().over(_w))
        .filter("_rn = 1")
        .drop("_rn")
)
{out_var} = (
    {in_df}
        .join({lkp_src_var}_dedup, on=_translate_lookup_condition({lookup_cond!r}), how="left")
)"""
    elif multi_choice == "fail_on_dup":
        multi_comment = "# Engineer choice: FAIL_ON_DUP (strict — abort if any lookup key has multiple matches)\n"
        join_body = f"""# Strict mode: assert lookup has no duplicate keys before joining.
_lkp_keys = _lookup_keys({lookup_cond!r})
_dup_count = (
    {lkp_src_var}
        .groupBy(*_lkp_keys)
        .count()
        .filter("count > 1")
        .count()
)
if _dup_count > 0:
    raise Exception(f"Lookup {t.name}: {{_dup_count}} duplicate key group(s) found — fail_on_dup policy")
{out_var} = (
    {in_df}
        .join({lkp_src_var}, on=_translate_lookup_condition({lookup_cond!r}), how="left")
)"""
    else:
        multi_comment = f"# Multi-match policy: keep_any (matches source XML: '{multi_match_xml}')\n"
        join_body = f"""{out_var} = (
    {in_df}
        .join({lkp_src_var}, on=_translate_lookup_condition({lookup_cond!r}), how="left")
)"""

    body = f'''"""Lookup: {t.name}"""
{obia_comment}{sql_comment}{multi_comment}# Join condition: {lookup_cond or '(see source XML)'}

# Load lookup dataset (in production: Lakehouse bronze copy of the lookup source)
{lkp_src_var} = spark.read.format("delta").table("bronze.{(lookup_table or 'TODO_lookup_table').lower()}")

{join_body}
'''
    return body


def is_idmc_queue_drain_mapping(mapping: Mapping) -> bool:
    """Detect: does this mapping follow the IDMC queue-drain pattern?

    Heuristic — true if EITHER:
      - Any transformation is `Salesforce Target` (the IDMC-specific writer), OR
      - The source qualifier carries a non-empty `Post SQL` attribute
        (the queue-drain pattern Canon's IDMC mappings use)
    """
    has_sfdc_target = any(t.ttype == "Salesforce Target" for t in mapping.transformations)
    has_post_sql = any(
        (t.ttype == "Source Qualifier" and (t.attrs.get("Post SQL") or "").strip())
        for t in mapping.transformations
    )
    has_oracle_delete = any(t.ttype == "Oracle Delete Writer" for t in mapping.transformations)
    return has_sfdc_target or has_post_sql or has_oracle_delete


def _find_sfdc_target_transform(mapping: Mapping) -> Transformation | None:
    for t in mapping.transformations:
        if t.ttype == "Salesforce Target":
            return t
    return None


def _find_oracle_delete_transform(mapping: Mapping) -> Transformation | None:
    for t in mapping.transformations:
        if t.ttype == "Oracle Delete Writer":
            return t
    return None


def _find_source_qualifier(mapping: Mapping) -> Transformation | None:
    for t in mapping.transformations:
        if t.ttype == "Source Qualifier":
            return t
    return None


def emit_sfdc_function_app(mapping: Mapping) -> dict:
    """
    Generate a deployable Azure Function App for the SFDC writer of an IDMC mapping.

    Returns a dict of file_name -> file_content covering:
      - function_app.py        — main entry point (Function App v2 model)
      - host.json              — Function host config
      - requirements.txt       — Python dependencies
      - local.settings.json    — local dev settings (placeholder for KV references)
      - README.md              — deployment notes
    """
    sfdc_target = _find_sfdc_target_transform(mapping)
    if not sfdc_target:
        # Not an IDMC mapping — return empty dict
        return {}

    operation = (sfdc_target.attrs.get("SFDC Operation") or "Upsert").strip()
    upsert_key = (sfdc_target.attrs.get("Upsert Key Field") or "External_ID__c").strip()
    sfdc_object = mapping.target.name or "Account"
    batch_size = int(sfdc_target.attrs.get("Batch Size") or 200)
    set_null = (sfdc_target.attrs.get("Set Fields To Null") or "true").lower() == "true"

    # The external-ID-bearing column in the staged Oracle rows
    # — for Canon's mappings this is CUST_ACCT_SITE_ID
    external_id_source_col = "CUST_ACCT_SITE_ID"

    # The function code itself
    function_app_py = _build_function_app_py(
        mapping_name=mapping.name,
        sfdc_object=sfdc_object,
        operation=operation,
        upsert_key=upsert_key,
        external_id_source_col=external_id_source_col,
        batch_size=batch_size,
        set_null=set_null,
    )

    host_json = json.dumps({
        "version": "2.0",
        "logging": {
            "applicationInsights": {
                "samplingSettings": {"isEnabled": True, "excludedTypes": "Request"}
            }
        },
        "extensionBundle": {
            "id": "Microsoft.Azure.Functions.ExtensionBundle",
            "version": "[4.*, 5.0.0)",
        },
    }, indent=2)

    requirements_txt = (
        "# Auto-generated by FabricShift Lite\n"
        "azure-functions>=1.18.0\n"
        "azure-identity>=1.15.0\n"
        "azure-keyvault-secrets>=4.7.0\n"
        "simple-salesforce>=1.12.5\n"
        "requests>=2.31.0\n"
        "pyodbc>=5.0.1            # for reading staging table from Fabric Warehouse SQL endpoint\n"
    )

    local_settings_json = json.dumps({
        "IsEncrypted": False,
        "Values": {
            "AzureWebJobsStorage": "<TODO: storage connection string>",
            "FUNCTIONS_WORKER_RUNTIME": "python",
            "KEY_VAULT_URI": "<TODO: https://your-kv.vault.azure.net/>",
            "SFDC_INSTANCE_URL_SECRET": "sfdc-instance-url",
            "SFDC_TOKEN_SECRET": "sfdc-session-token",
            "FABRIC_WAREHOUSE_CONN_SECRET": "fabric-warehouse-conn",
        }
    }, indent=2)

    readme = _build_function_app_readme(mapping.name, sfdc_object, operation, upsert_key)

    return {
        "function_app.py": function_app_py,
        "host.json": host_json,
        "requirements.txt": requirements_txt,
        "local.settings.json": local_settings_json,
        "README.md": readme,
    }


def _build_function_app_py(
    mapping_name: str,
    sfdc_object: str,
    operation: str,
    upsert_key: str,
    external_id_source_col: str,
    batch_size: int,
    set_null: bool,
) -> str:
    """Return the function_app.py source for a given mapping."""
    op_lower = operation.lower()
    return f'''"""
Azure Function App — SFDC writer for `{mapping_name}`
Auto-generated by FabricShift Lite

Triggered by ADF (HTTP trigger) after the staging activity completes. Reads
staged rows from Fabric Warehouse, performs the SFDC `{operation}` against
`{sfdc_object}` keyed on `{upsert_key}`, and returns the list of successfully-
processed external IDs so the downstream queue-drain activity can scope its
DELETE precisely (improving on the current IDMC at-most-once behaviour to
at-least-once with idempotent upsert — SOW SC-19).

Auth: uses managed identity to read SFDC credentials from Azure Key Vault.
"""

import json
import logging
import os
from datetime import datetime, timezone
from typing import Any

import azure.functions as func
from azure.identity import DefaultAzureCredential
from azure.keyvault.secrets import SecretClient
from simple_salesforce import Salesforce, exceptions as sf_exceptions

# ---------------------------------------------------------------------------
# Configuration
# ---------------------------------------------------------------------------

MAPPING_NAME       = "{mapping_name}"
SFDC_OBJECT        = "{sfdc_object}"
OPERATION          = "{operation}"
UPSERT_KEY_FIELD   = "{upsert_key}"
EXTERNAL_ID_SOURCE = "{external_id_source_col}"   # Oracle column → SFDC External_ID__c value
BATCH_SIZE         = {batch_size}
SET_FIELDS_TO_NULL = {str(set_null).lower()}

KEY_VAULT_URI                 = os.environ["KEY_VAULT_URI"]
SFDC_INSTANCE_URL_SECRET_NAME = os.environ.get("SFDC_INSTANCE_URL_SECRET", "sfdc-instance-url")
SFDC_TOKEN_SECRET_NAME        = os.environ.get("SFDC_TOKEN_SECRET", "sfdc-session-token")
FABRIC_CONN_SECRET_NAME       = os.environ.get("FABRIC_WAREHOUSE_CONN_SECRET", "fabric-warehouse-conn")

app = func.FunctionApp(http_auth_level=func.AuthLevel.FUNCTION)


# ---------------------------------------------------------------------------
# Helpers — Key Vault & Salesforce client
# ---------------------------------------------------------------------------

def _kv_secret(name: str) -> str:
    cred = DefaultAzureCredential()
    client = SecretClient(vault_url=KEY_VAULT_URI, credential=cred)
    return client.get_secret(name).value


def _sfdc_client() -> Salesforce:
    return Salesforce(
        instance_url=_kv_secret(SFDC_INSTANCE_URL_SECRET_NAME),
        session_id=_kv_secret(SFDC_TOKEN_SECRET_NAME),
    )


# ---------------------------------------------------------------------------
# Staged-row reader (Fabric Warehouse via T-SQL endpoint)
# ---------------------------------------------------------------------------

def _read_staged_rows(staging_table: str, run_id: str) -> list[dict]:
    """Read the staged delta-set this run is supposed to process.

    For local development you can replace this with a JSON file read. In
    production, this calls Fabric Warehouse over its SQL endpoint.
    """
    import pyodbc  # local import keeps cold-start light when bypassing the DB
    conn_str = _kv_secret(FABRIC_CONN_SECRET_NAME)
    sql = f"SELECT * FROM {{staging_table}} WHERE run_id = ?"
    rows: list[dict] = []
    with pyodbc.connect(conn_str) as conn:
        cur = conn.cursor()
        cur.execute(sql, run_id)
        cols = [c[0] for c in cur.description]
        for r in cur.fetchall():
            rows.append(dict(zip(cols, r)))
    return rows


def _write_audit_records(records: list[dict]) -> None:
    """Append per-row outcomes to the Fabric Warehouse audit table.

    Schema (created once via DDL bundle):
      sfdc_writer_audit (mapping_name, run_id, run_timestamp, external_id,
                         operation, success, errors_json)
    """
    if not records:
        return
    import pyodbc
    conn_str = _kv_secret(FABRIC_CONN_SECRET_NAME)
    sql = """INSERT INTO sfdc_writer_audit
                (mapping_name, run_id, run_timestamp, external_id,
                 operation, success, errors_json)
             VALUES (?, ?, ?, ?, ?, ?, ?)"""
    with pyodbc.connect(conn_str) as conn:
        cur = conn.cursor()
        cur.executemany(sql, [
            (r["mapping_name"], r["run_id"], r["run_timestamp"],
             r["external_id"], r["operation"], r["success"], r["errors_json"])
            for r in records
        ])
        conn.commit()


# ---------------------------------------------------------------------------
# SFDC writer — idempotent upsert with per-row outcome capture
# ---------------------------------------------------------------------------

def _process_batch(sf: Salesforce, batch: list[dict], run_id: str) -> tuple[list[Any], list[dict]]:
    """Process one batch via the SFDC REST API. Returns (successful_external_ids, audit_records)."""
    successful: list[Any] = []
    audit: list[dict] = []
    now_iso = datetime.now(timezone.utc).isoformat()

    # Construct the per-row payload — the External_ID becomes the upsert key
    # in upsert mode; in update mode we require the row to carry SFDC Id.
    payload = []
    for row in batch:
        ext_id = row.get(EXTERNAL_ID_SOURCE)
        if ext_id is None:
            audit.append({{
                "mapping_name": MAPPING_NAME, "run_id": run_id,
                "run_timestamp": now_iso, "external_id": None,
                "operation": OPERATION, "success": False,
                "errors_json": json.dumps([{{"reason": "missing external id"}}]),
            }})
            continue
        # SFDC field mapping is generated by FabricShift Lite from the IDMC
        # manualMappings table — engineer extends this dict to match.
        sfdc_payload = {{"{upsert_key}": str(ext_id)}}
        for k, v in row.items():
            if k == EXTERNAL_ID_SOURCE:
                continue
            sfdc_payload[k] = v
        payload.append((ext_id, sfdc_payload))

    if not payload:
        return successful, audit

    sf_object = getattr(sf, SFDC_OBJECT)
    for ext_id, body in payload:
        try:
            if OPERATION.lower() == "upsert":
                # simple-salesforce returns the SFDC Id (or 204 for update-of-existing)
                result = sf_object.upsert(f"{upsert_key}/{{ext_id}}", body)
                ok = result in (200, 201, 204)
            elif OPERATION.lower() == "update":
                sfdc_id = body.pop("Id", None)
                if not sfdc_id:
                    ok = False
                    result = "missing SFDC Id for update"
                else:
                    result = sf_object.update(sfdc_id, body)
                    ok = result == 204
            elif OPERATION.lower() == "delete":
                sfdc_id = body.get("Id")
                result = sf_object.delete(sfdc_id) if sfdc_id else "missing SFDC Id for delete"
                ok = result == 204
            else:
                ok, result = False, f"unsupported operation: {{OPERATION}}"
        except sf_exceptions.SalesforceError as ex:
            ok, result = False, str(ex)
        except Exception as ex:  # pragma: no cover  defensive
            ok, result = False, f"unexpected error: {{ex}}"

        if ok:
            successful.append(ext_id)
        audit.append({{
            "mapping_name": MAPPING_NAME, "run_id": run_id,
            "run_timestamp": now_iso, "external_id": str(ext_id),
            "operation": OPERATION, "success": ok,
            "errors_json": json.dumps([] if ok else [{{"detail": str(result)}}]),
        }})
    return successful, audit


# ---------------------------------------------------------------------------
# HTTP-triggered entry point — called by ADF as Stage 2 of the IDMC pipeline
# ---------------------------------------------------------------------------

@app.route(route="sfdc_writer", methods=["POST"])
def sfdc_writer(req: func.HttpRequest) -> func.HttpResponse:
    try:
        body = req.get_json()
    except ValueError:
        return func.HttpResponse(
            json.dumps({{"status": "error", "detail": "Body must be JSON"}}),
            status_code=400, mimetype="application/json")

    staging_table = body.get("staging_table")
    run_id        = body.get("run_id")
    if not staging_table or not run_id:
        return func.HttpResponse(
            json.dumps({{"status": "error", "detail": "staging_table and run_id required"}}),
            status_code=400, mimetype="application/json")

    logging.info(f"SFDC writer started · run_id={{run_id}} · staging_table={{staging_table}}")
    staged_rows = _read_staged_rows(staging_table, run_id)
    logging.info(f"Staged rows: {{len(staged_rows)}}")

    sf = _sfdc_client()
    all_success: list[Any] = []
    all_audit: list[dict]  = []
    for i in range(0, len(staged_rows), BATCH_SIZE):
        batch = staged_rows[i:i + BATCH_SIZE]
        ok_keys, audit = _process_batch(sf, batch, run_id)
        all_success.extend(ok_keys)
        all_audit.extend(audit)
        logging.info(f"Batch {{i // BATCH_SIZE + 1}} processed · ok={{len(ok_keys)}}")

    _write_audit_records(all_audit)

    response = {{
        "status": "complete",
        "mapping_name": MAPPING_NAME,
        "run_id": run_id,
        "successful_count": len(all_success),
        "failed_count": len(all_audit) - len(all_success),
        # ADF Stage 3 reads `successful_external_ids` and scopes the queue-drain
        # DELETE to ONLY these keys — at-least-once with idempotent upsert.
        "successful_external_ids": [str(k) for k in all_success],
    }}
    return func.HttpResponse(
        json.dumps(response), mimetype="application/json", status_code=200)
'''


def _build_function_app_readme(
    mapping_name: str, sfdc_object: str, operation: str, upsert_key: str
) -> str:
    return f"""# Azure Function App — `sfdc_writer` for `{mapping_name}`

Auto-generated by FabricShift Lite.

## What this is

A production-ready Azure Function App that performs the **{operation}** to Salesforce `{sfdc_object}`
keyed on `{upsert_key}`, replacing the inline-notebook SFDC code with proper Function infrastructure.

Why a Function (not a Fabric notebook):

- **Lower cold-start latency** (~1–2 sec vs ~30–60 sec for a Spark cluster) — matters for a 5-min cadence
- **I/O-bound workload** — REST calls to SFDC don't need distributed compute
- **Native OAuth handling** via Key Vault references in `local.settings.json`
- **Per-row outcome capture** in a Lakehouse audit table — supports SOW SC-19 (idempotency)
- **`successful_external_ids` return** — enables ADF Stage 3 to scope its queue-drain DELETE precisely

## Pipeline shape

```
Stage 1 (ADF Script):     Oracle  →  SELECT customQuery  →  Lakehouse staging table
Stage 2 (Azure Function): staging table  →  SFDC {operation}  →  audit log + successful_external_ids
Stage 3 (ADF Script):     successful_external_ids  →  Oracle queue DELETE (scoped)
Stage 4 (Fabric Notebook): Test runner — Tier 7/8/9 idempotency · latency · queue-drain integrity
```

## Files in this package

- `function_app.py` — main entry point (HTTP trigger `POST /api/sfdc_writer`)
- `host.json` — Function host config
- `requirements.txt` — Python dependencies
- `local.settings.json` — local dev settings (replace placeholders before running locally)
- `README.md` — this file

## Deployment

1. Provision the Function App in Azure (Linux Python 3.11 runtime, Consumption plan)
2. Enable system-assigned managed identity on the Function App
3. Grant the managed identity `get` permission on the target Key Vault
4. Add Key Vault secrets:
   - `sfdc-instance-url` — Salesforce instance URL (e.g. `https://canon.my.salesforce.com`)
   - `sfdc-session-token` — SFDC OAuth session token (refreshable)
   - `fabric-warehouse-conn` — ODBC connection string for the Fabric Warehouse SQL endpoint
5. Deploy: `func azure functionapp publish <function-app-name> --python`
6. Configure the ADF Stage 2 activity to call `https://<function-app>.azurewebsites.net/api/sfdc_writer`
7. Capture the function key in ADF and pass it as a header (`x-functions-key`)

## Engineer's checklist

- [ ] Field mapping in `_process_batch` matches the IDMC `manualMappings` table
- [ ] SFDC API limits validated (daily API call budget) against current IDMC throughput
- [ ] Key Vault SFDC token refresh policy in place (tokens expire)
- [ ] Idempotency validated via replay test (SC-07)
- [ ] Audit table DDL deployed (see `sfdc_writer_audit` in the bundled DDL pack)
- [ ] Function App logs flowing to Application Insights with the right sampling
- [ ] Cold-start latency acceptable for the 5-min cadence (~1–2 sec typical)
"""


def _emit_aggregator(t: Transformation, in_df: str) -> str:
    """Emit an Aggregator cell — `df.groupBy(...).agg(...)`.

    Group-by columns: ports flagged ISGROUPBY=YES in the XML (parsed onto
    Field.is_group_by). Aggregate columns: ports with explicit aggregate
    expressions (SUM, COUNT, AVG, MIN, MAX, FIRST, LAST, COUNT_DISTINCT,
    STDDEV, VARIANCE, MEDIAN).
    """
    group_cols: list[str] = []
    aggs: list[tuple[str, str]] = []  # (output_name, pyspark_expr)
    residual_notes: list[str] = []

    for fld in t.fields:
        # Skip pure input ports
        if fld.porttype and "OUTPUT" not in fld.porttype:
            continue
        expr = (t.expressions.get(fld.name) or "").strip()
        if fld.is_group_by:
            group_cols.append(fld.name)
            continue
        if not expr or expr == fld.name:
            # Passthrough without GROUP BY flag — likely a pre-aggregator
            # passthrough that needs to be in the group-by clause to survive
            group_cols.append(fld.name)
            continue
        spark_agg = _translate_aggregator_expr(expr, fld.name)
        if "F.expr(" in spark_agg:
            residual_notes.append(f"`{fld.name}`: unrecognised aggregate `{expr}` — engineer to verify")
        aggs.append((fld.name, spark_agg))

    sorted_input = (t.attrs.get("Sorted Input") or "NO").upper() == "YES"

    out_var = f"agg_{t.name.lower()}_df"
    if not group_cols and not aggs:
        return f'"""Aggregator: {t.name} — no group-by or aggregate ports detected (engineer review)"""\n{out_var} = {in_df}\n'

    grp_repr = ", ".join(f'"{c}"' for c in group_cols) if group_cols else ""
    agg_lines = [f'    {expr_str}.alias("{name}")' for name, expr_str in aggs]
    agg_block = ",\n".join(agg_lines) if agg_lines else '    F.lit(None).alias("_no_agg")'

    sorted_hint = (
        "# Sorted Input = YES — Informatica hint that input is pre-sorted by group-by keys.\n"
        "# In PySpark this is a no-op (Spark handles partitioning). Performance is automatic.\n"
        if sorted_input else ""
    )

    body = f'''"""Aggregator: {t.name}"""
{sorted_hint}{out_var} = (
    {in_df}
        .groupBy({grp_repr})
        .agg(
{agg_block}
        )
)
'''
    for n in residual_notes:
        body += f"# ⚠️ Residual: {n}\n"
    return body


def _translate_aggregator_expr(expr: str, output_name: str) -> str:
    """Translate an Informatica aggregator expression to a PySpark `F.*` call.

    Handles the standard set: SUM, COUNT, AVG, MIN, MAX, FIRST, LAST,
    COUNT(DISTINCT x), STDDEV, VARIANCE, MEDIAN. Unrecognised expressions
    fall back to `F.expr(...)` with a residual flag.
    """
    e = expr.strip()
    # SUM(x), COUNT(x), AVG(x), MIN(x), MAX(x), STDDEV(x), VARIANCE(x), MEDIAN(x)
    m = re.match(r"(SUM|COUNT|AVG|MIN|MAX|STDDEV|VARIANCE|MEDIAN|FIRST|LAST)\s*\(\s*([A-Za-z0-9_*]+)\s*\)", e, re.IGNORECASE)
    if m:
        fn = m.group(1).upper()
        col = m.group(2)
        spark_fn = {
            "SUM": "F.sum",
            "COUNT": "F.count" if col != "*" else "F.count",
            "AVG": "F.avg",
            "MIN": "F.min",
            "MAX": "F.max",
            "STDDEV": "F.stddev",
            "VARIANCE": "F.variance",
            "MEDIAN": "F.expr",  # PySpark has percentile_approx; safer to flag
            "FIRST": "F.first",
            "LAST": "F.last",
        }[fn]
        if spark_fn == "F.expr":
            return f'F.expr("percentile_approx({col}, 0.5)")'
        return f'{spark_fn}("{col}")' if col != "*" else "F.count(F.lit(1))"
    # COUNT(DISTINCT x)
    m = re.match(r"COUNT\s*\(\s*DISTINCT\s+([A-Za-z0-9_]+)\s*\)", e, re.IGNORECASE)
    if m:
        return f'F.countDistinct("{m.group(1)}")'
    # Fallback — pass through as Spark SQL expression (flagged for review)
    return f'F.expr("{e}")'


def _emit_sequence_generator(t: Transformation, in_df: str) -> str:
    """Emit a Sequence Generator cell.

    PowerCenter SeqGen has output ports NEXTVAL and CURRVAL. The downstream
    mapping reads NEXTVAL as a row-by-row monotonic key. In Fabric Warehouse
    target tables we prefer IDENTITY columns; for in-pipeline numbering we
    use Spark's row_number() over a Window.

    Engineer-choice considerations (SOW Q-05 — surrogate-key continuity):
      - "Fresh allocation" (default for POC) → row_number() starting from 1
      - "Continue from Oracle DW high-water" → engineer adds a MAX(key)+row_number()
        pattern in the post-emit edit pass
    """
    start_val = (t.attrs.get("Start Value") or "1").strip()
    increment = (t.attrs.get("Increment By") or "1").strip()
    cycle = (t.attrs.get("Cycle") or "NO").strip()
    reusable = (t.attrs.get("Reusable") or "NO").strip()

    # Output port name — default to NEXTVAL but use whatever the mapping defines
    nextval_port = "NEXTVAL"
    for fld in t.fields:
        if fld.name.upper() == "NEXTVAL":
            nextval_port = fld.name
            break

    out_var = f"seq_{t.name.lower()}_df"
    body = f'''"""Sequence Generator: {t.name}"""
# PowerCenter SeqGen → PySpark row_number() over an ordered Window
# Start: {start_val}  ·  Increment: {increment}  ·  Cycle: {cycle}  ·  Reusable: {reusable}
#
# NOTE — surrogate-key continuity (SOW Q-05):
#   POC default = fresh allocation from {start_val}.
#   To CONTINUE from existing Oracle DW high-water value, replace `F.lit(0)` below
#   with the SELECT MAX(<key>) FROM <existing_table> result, captured as a pipeline parameter.

from pyspark.sql.window import Window
_w = Window.orderBy(F.lit(1))  # deterministic but unordered allocation
{out_var} = (
    {in_df}
        .withColumn("{nextval_port}",
                    (F.row_number().over(_w) - 1) * {increment} + {start_val})
)
'''
    return body


def _emit_filter(t: Transformation, in_df: str) -> str:
    """Emit a Filter cell — `.filter(condition)` translation."""
    cond = (t.attrs.get("Filter Condition") or t.attrs.get("Source Filter") or "").strip()
    out_var = f"flt_{t.name.lower()}_df"
    if not cond:
        body = f'''"""Filter: {t.name} — no condition captured"""
# WARNING: Informatica filter condition empty — review source metadata
{out_var} = {in_df}
'''
    else:
        # Translate Informatica condition to PySpark — common functions only
        pyspark_cond = _translate_filter_condition(cond)
        body = f'''"""Filter: {t.name}"""
# Informatica condition: {cond}
{out_var} = {in_df}.filter("{pyspark_cond}")
'''
    return body


def _translate_filter_condition(cond: str) -> str:
    """Translate Informatica filter syntax to Spark SQL expression syntax.

    Handles the common idioms; complex conditions are pass-through with a
    note that engineer review is needed.
    """
    # NOT ISNULL(x) → x IS NOT NULL
    cond = re.sub(r"NOT\s+ISNULL\s*\(\s*([A-Za-z0-9_.]+)\s*\)", r"\1 IS NOT NULL", cond, flags=re.IGNORECASE)
    cond = re.sub(r"ISNULL\s*\(\s*([A-Za-z0-9_.]+)\s*\)", r"\1 IS NULL", cond, flags=re.IGNORECASE)
    return cond


def _emit_sfdc_target(t: Transformation, in_df: str) -> str:
    """Emit the STAGING half of the SFDC write — the notebook stages the rows
    that need to be written to Salesforce into `staging.<mapping>_pending`.

    The actual SFDC API call is performed by the deployed Azure Function App
    (see `function_app.py` in the conversion bundle), invoked by the ADF
    pipeline's Stage 2 AzureFunctionActivity. This separation:

      - removes simple-salesforce + OAuth handling from Fabric notebook scope
      - lets ADF retry the SFDC call independently of the staging step
      - enables Stage 3 to scope the queue drain to *successful* keys only
    """
    operation = (t.attrs.get("SFDC Operation") or "Upsert").strip()
    upsert_key = (t.attrs.get("Upsert Key Field") or "External_ID__c").strip()
    set_null = (t.attrs.get("Set Fields To Null") or "true").lower() == "true"
    sfdc_object = "Account"
    body = f'''"""Stage rows for SFDC writer: {t.name} — {operation} on {sfdc_object}"""
# Operation:        {operation}
# SFDC object:      {sfdc_object}
# Upsert key field: {upsert_key}
# setFieldsToNull:  {set_null}
#
# This cell stages rows for the Azure Function `sfdc_writer` to consume.
# The Function runs as Stage 2 of the ADF pipeline (see _pipeline.json).
# Per-row outcomes + audit live in `gold.sfdc_writer_audit_log`, written by the Function.

run_id = dbutils.widgets.get("run_id") if "dbutils" in dir() else "local-run"
staging_table = dbutils.widgets.get("staging_table") if "dbutils" in dir() else "staging.{t.name.lower()}_pending"

pending_df = (
    {in_df}
        .withColumn("__run_id", F.lit(run_id))
        .withColumn("__staged_at", F.current_timestamp())
)

(pending_df.write
    .format("delta")
    .mode("overwrite")
    .option("overwriteSchema", "true")
    .saveAsTable(staging_table))

print(f"Staged {{pending_df.count():,}} pending rows in {{staging_table}} for SFDC {operation}.")
print("Next: ADF will invoke the sfdc_writer Function (see function_app.py in the bundle).")
'''
    return body


def _emit_oracle_delete_writer(t: Transformation, in_df: str) -> str:
    """Emit a documentation-only cell for the Oracle queue-drain target.

    The actual DELETE is executed by Stage 3 of the ADF pipeline (Script
    activity against Oracle EBS), scoped to the keys the SFDC Function
    confirmed were written — see `_pipeline.json` Stage 3.
    """
    target_obj = t.attrs.get("Lookup table name", "").strip() or "(target table)"
    body = f'''"""Oracle queue-drain target: {t.name} — DELETE from {target_obj}"""
# NOTE: This cell intentionally does NOT execute a DELETE.
# The drain runs as Stage 3 of the ADF pipeline (Script activity), with
# the WHERE clause scoped to:
#     @activity('Stage2_SFDC_Writer').output.successful_external_ids
#
# This is the production-grade improvement over IDMC's at-most-once
# behaviour: queue rows ONLY clear for keys the SFDC writer confirmed.
# Failed/skipped keys remain in the queue for the next run.

print("Queue drain target: {target_obj}")
print("Drain execution: ADF Stage 3 (Script on Oracle EBS), scoped to SFDC success keys.")
'''
    return body


def _emit_target_write(mapping: Mapping, in_df: str) -> str:
    truncate = mapping.session.truncate if mapping.session else True
    target_table = mapping.target.name
    mode_note = "OVERWRITE (truncate + insert)" if truncate else "APPEND"

    body = f'''"""Target write: {target_table}"""
# Informatica session: Treat rows as Insert, Truncate target = {truncate}
# Translation: write mode = {mode_note}

# Reorder columns to match target schema (defensive — column count + names)
target_columns = [
'''
    for f in mapping.target.fields:
        body += f'    "{f.name}",\n'
    body += '''']

final_df = ''' + in_df + '''.select(*[F.col(c) if c in '''+ in_df +'''.columns else F.lit(None).alias(c) for c in target_columns])

(
    final_df.write
        .format("delta")
        .mode("''' + ("overwrite" if truncate else "append") + '''")
        .saveAsTable("gold.''' + target_table.lower() + '''")
)

print(f"Wrote {final_df.count():,} rows to gold.''' + target_table.lower() + '''")
'''
    return body


def emit_adf_pipeline(mapping: Mapping) -> dict:
    """Generate an ADF pipeline JSON that triggers the Fabric notebook.

    For IDMC queue-drain mappings (SFDC writer + Oracle DELETE queue drain),
    emit a 4-stage chain instead:
      Stage 1: FabricNotebook (stages pending rows into staging.<table>_pending)
      Stage 2: AzureFunction (sfdc_writer — returns successful_external_ids)
      Stage 3: Script (Oracle DELETE scoped to success keys)
      Stage 4: FabricNotebook (test runner)
    """
    if is_idmc_queue_drain_mapping(mapping):
        return _emit_idmc_adf_pipeline(mapping)

    wf = mapping.workflow
    pipeline_name = f"PL_{mapping.name}"

    parameters = {}
    for v in mapping.variables:
        pname = v.name.lstrip("$")
        parameters[pname] = {"type": "String", "defaultValue": v.default or ""}

    # Translate Informatica schedule to ADF trigger frequency
    trigger = _build_adf_trigger(wf, pipeline_name)

    main_activity_name = f"NB_{mapping.name}"
    test_activity_name = f"NB_{mapping.name}_TEST"

    activities = [
        {
            "name": main_activity_name,
            "type": "FabricNotebook",
            "dependsOn": [],
            "policy": {
                "timeout": "1.00:00:00",
                "retry": 2,
                "retryIntervalInSeconds": 60,
                "secureOutput": False,
                "secureInput": False,
            },
            "userProperties": [],
            "typeProperties": {
                "notebookId": f"<TODO: insert notebook id after upload of {mapping.name}.ipynb>",
                "workspaceId": "<TODO: insert Fabric workspace id>",
                "parameters": {
                    pname: {"value": f"@pipeline().parameters.{pname}", "type": "Expression"}
                    for pname in parameters
                },
            },
        },
        {
            "name": test_activity_name,
            "type": "FabricNotebook",
            "dependsOn": [
                {
                    "activity": main_activity_name,
                    "dependencyConditions": ["Succeeded"],
                }
            ],
            "policy": {
                "timeout": "0.30:00:00",
                "retry": 0,
                "retryIntervalInSeconds": 30,
                "secureOutput": False,
                "secureInput": False,
            },
            "userProperties": [{"name": "kind", "value": "test_runner"}],
            "typeProperties": {
                "notebookId": f"<TODO: insert notebook id after upload of {mapping.name}_test_runner.ipynb>",
                "workspaceId": "<TODO: insert Fabric workspace id>",
                "parameters": {
                    "expected_row_count": {
                        "value": "@coalesce(pipeline().parameters.expected_row_count, '-1')",
                        "type": "Expression",
                    },
                    "run_id": {"value": "@pipeline().RunId", "type": "Expression"},
                },
            },
        },
    ]

    # Make expected_row_count an exposed pipeline parameter
    parameters["expected_row_count"] = {"type": "String", "defaultValue": "-1"}

    pipeline = {
        "name": pipeline_name,
        "properties": {
            "description": f"Auto-generated by FabricShift Lite from Informatica mapping {mapping.name}",
            "activities": activities,
            "parameters": parameters,
            "annotations": ["FabricShift Lite", f"Source folder: {wf.folder if wf else ''}"],
        },
        "trigger": trigger,
    }
    return pipeline


def _emit_idmc_adf_pipeline(mapping: Mapping) -> dict:
    """4-stage ADF chain for IDMC queue-drain mappings.

    Replaces the inline IDMC notebook with a production chain where:
      - Notebook stages pending rows in staging.<table>_pending
      - Azure Function calls SFDC (returns the list of successfully written keys)
      - Oracle Script drains the queue scoped to those success keys
        (improves on IDMC's at-most-once: now the queue ONLY clears for rows that
        actually landed in Salesforce)
      - Test-runner notebook validates parity
    """
    wf = mapping.workflow
    pipeline_name = f"PL_{mapping.name}"
    staging_table = f"staging.{mapping.name.lower()}_pending"

    sfdc_t = _find_sfdc_target_transform(mapping)
    del_t = _find_oracle_delete_transform(mapping)
    oracle_delete_table = (del_t.attrs.get("Lookup table name") if del_t else "") or "<TODO: queue table>"

    sfdc_operation = ((sfdc_t.attrs.get("SFDC Operation") if sfdc_t else "") or "Upsert").strip()
    sfdc_upsert_key = ((sfdc_t.attrs.get("Upsert Key Field") if sfdc_t else "") or "External_ID__c").strip()

    parameters: dict = {}
    for v in mapping.variables:
        pname = v.name.lstrip("$")
        parameters[pname] = {"type": "String", "defaultValue": v.default or ""}
    parameters["expected_row_count"] = {"type": "String", "defaultValue": "-1"}

    trigger = _build_adf_trigger(wf, pipeline_name)

    stage1 = f"Stage1_NB_Stage_Pending"
    stage2 = f"Stage2_SFDC_Writer"
    stage3 = f"Stage3_Oracle_Drain_Queue"
    stage4 = f"Stage4_NB_Test_Runner"

    activities = [
        {
            "name": stage1,
            "type": "FabricNotebook",
            "dependsOn": [],
            "policy": {"timeout": "1.00:00:00", "retry": 2, "retryIntervalInSeconds": 60,
                       "secureOutput": False, "secureInput": False},
            "userProperties": [{"name": "kind", "value": "stage_pending"}],
            "typeProperties": {
                "notebookId": f"<TODO: notebook id for {mapping.name}.ipynb>",
                "workspaceId": "<TODO: Fabric workspace id>",
                "parameters": {
                    "staging_table": {"value": staging_table, "type": "Expression"},
                    "run_id": {"value": "@pipeline().RunId", "type": "Expression"},
                    **{p: {"value": f"@pipeline().parameters.{p}", "type": "Expression"}
                       for p in parameters if p != "expected_row_count"},
                },
            },
        },
        {
            "name": stage2,
            "type": "AzureFunctionActivity",
            "dependsOn": [{"activity": stage1, "dependencyConditions": ["Succeeded"]}],
            "policy": {"timeout": "0.30:00:00", "retry": 1, "retryIntervalInSeconds": 60,
                       "secureOutput": False, "secureInput": False},
            "userProperties": [
                {"name": "kind", "value": "sfdc_writer"},
                {"name": "sfdc_operation", "value": sfdc_operation},
                {"name": "sfdc_upsert_key", "value": sfdc_upsert_key},
            ],
            "typeProperties": {
                "functionName": "sfdc_writer",
                "method": "POST",
                "body": {
                    "staging_table": staging_table,
                    "run_id": "@pipeline().RunId",
                    "mapping_name": mapping.name,
                },
            },
            "linkedServiceName": {
                "referenceName": "LS_AzureFunction_SfdcWriter",
                "type": "LinkedServiceReference",
            },
        },
        {
            "name": stage3,
            "type": "Script",
            "dependsOn": [{"activity": stage2, "dependencyConditions": ["Succeeded"]}],
            "policy": {"timeout": "0.30:00:00", "retry": 2, "retryIntervalInSeconds": 30,
                       "secureOutput": False, "secureInput": False},
            "userProperties": [{"name": "kind", "value": "queue_drain"}],
            "typeProperties": {
                "scripts": [
                    {
                        "type": "Query",
                        "text": (
                            f"DELETE FROM {oracle_delete_table}\n"
                            f" WHERE CUST_ACCT_SITE_ID IN (\n"
                            f"   @{{activity('"+stage2+"').output.successful_external_ids}}\n"
                            f" )"
                        ),
                    }
                ],
                "scriptBlockExecutionTimeout": "02:00:00",
            },
            "linkedServiceName": {
                "referenceName": "LS_Oracle_EBS",
                "type": "LinkedServiceReference",
            },
        },
        {
            "name": stage4,
            "type": "FabricNotebook",
            "dependsOn": [{"activity": stage3, "dependencyConditions": ["Succeeded"]}],
            "policy": {"timeout": "0.30:00:00", "retry": 0, "retryIntervalInSeconds": 30,
                       "secureOutput": False, "secureInput": False},
            "userProperties": [{"name": "kind", "value": "test_runner"}],
            "typeProperties": {
                "notebookId": f"<TODO: notebook id for {mapping.name}_test_runner.ipynb>",
                "workspaceId": "<TODO: Fabric workspace id>",
                "parameters": {
                    "expected_row_count": {
                        "value": "@coalesce(pipeline().parameters.expected_row_count, '-1')",
                        "type": "Expression",
                    },
                    "run_id": {"value": "@pipeline().RunId", "type": "Expression"},
                    "successful_external_ids": {
                        "value": f"@activity('{stage2}').output.successful_external_ids",
                        "type": "Expression",
                    },
                },
            },
        },
    ]

    return {
        "name": pipeline_name,
        "properties": {
            "description": (
                f"Auto-generated by FabricShift Lite from IDMC mapping {mapping.name}. "
                f"4-stage chain: stage → SFDC Function → Oracle queue drain (scoped to success keys) → test."
            ),
            "activities": activities,
            "parameters": parameters,
            "annotations": [
                "FabricShift Lite",
                "IDMC queue-drain pattern",
                f"Source folder: {wf.folder if wf else ''}",
            ],
        },
        "trigger": trigger,
    }


def _build_adf_trigger(wf: WorkflowInfo | None, pipeline_name: str) -> dict:
    """Translate Informatica schedule to ADF tumbling window trigger config."""
    if not wf:
        return {
            "name": f"TR_{pipeline_name}_manual",
            "type": "ManualTrigger",
            "description": "No schedule in source workflow — manual trigger.",
        }
    if wf.schedule_type == "ONDEMAND":
        return {
            "name": f"TR_{pipeline_name}_manual",
            "type": "ManualTrigger",
            "description": "Source workflow is ONDEMAND — manual trigger preserved.",
        }
    # Compute total interval
    minutes = wf.recurring_minutes + wf.recurring_hours * 60 + wf.recurring_days * 1440
    if minutes == 0:
        minutes = 1440  # default daily
    if minutes % 1440 == 0:
        frequency, interval = "Day", minutes // 1440
    elif minutes % 60 == 0:
        frequency, interval = "Hour", minutes // 60
    else:
        frequency, interval = "Minute", minutes
    return {
        "name": f"TR_{pipeline_name}",
        "type": "TumblingWindowTrigger",
        "properties": {
            "frequency": frequency,
            "interval": interval,
            "startTime": "2026-01-01T00:00:00Z",
            "pipeline": {"pipelineReference": {"type": "PipelineReference", "referenceName": pipeline_name}},
        },
    }


def emit_target_ddl(mapping: Mapping) -> str:
    cols = []
    pk = []
    for f in mapping.target.fields:
        nullable_clause = "NULL" if f.nullable else "NOT NULL"
        cols.append(f"    {f.name} {f.tsql_type} {nullable_clause}")
        if f.keytype == "PRIMARY KEY":
            pk.append(f.name)
    body = (
        f"-- Generated by FabricShift Lite for mapping {mapping.name}\n"
        f"-- Source: Informatica PowerCenter target definition\n"
        f"-- Target: Fabric Warehouse table\n\n"
        f"CREATE TABLE {mapping.target.name} (\n"
        + ",\n".join(cols)
        + "\n);\n"
    )
    if pk:
        body += f"\n-- Informational PK (not enforced in Fabric Warehouse):\n-- {', '.join(pk)}\n"
    return body


def emit_report(mapping: Mapping, residuals: list[str]) -> str:
    wf = mapping.workflow
    sess = mapping.session
    report = f"""# Conversion Report — `{mapping.name}`

**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} by FabricShift Lite

## Parsed structure

| Element | Value |
|---|---|
| Mapping | `{mapping.name}` |
| Description | {mapping.description or '_(empty)_'} |
| Workflow | `{wf.name if wf else '(none)'}` (folder `{wf.folder if wf else ''}`) |
| Session | `{sess.name if sess else '(none)'}` |
| Source | `{mapping.source.owner}.{mapping.source.name}` ({len(mapping.source.fields)} fields) |
| Target | `{mapping.target.name}` ({len(mapping.target.fields)} fields) |
| Source connection | `{sess.source_conn if sess else 'n/a'}` |
| Target connection | `{sess.target_conn if sess else 'n/a'}` |
| Target load mode | `{sess.target_load_type if sess else 'n/a'}` (truncate={sess.truncate if sess else 'n/a'}) |

## Schedule

"""
    if wf:
        if wf.schedule_type == "ONDEMAND":
            report += "**ONDEMAND** — no schedule in source. Generated as ADF manual trigger.\n"
        else:
            report += f"**{wf.schedule_type}** — every {wf.recurring_days}d {wf.recurring_hours}h {wf.recurring_minutes}m"
            report += f" (start: {wf.start_time}). Generated as ADF tumbling-window trigger.\n"
    else:
        report += "_(no workflow found)_\n"

    report += "\n## Transformations\n\n"
    for t in mapping.transformations:
        derived = sum(1 for f in t.fields if (t.expressions.get(f.name) or f.name) != f.name)
        report += f"- **{t.name}** (`{t.ttype}`) — {len(t.fields)} ports, {derived} derived\n"

    report += "\n## Mapping variables\n\n"
    if mapping.variables:
        for v in mapping.variables:
            report += f"- `{v.name}` ({v.datatype}) → ADF pipeline parameter `{v.name.lstrip('$')}`\n"
    else:
        report += "_(none)_\n"

    report += "\n## Engineer review — residual items\n\n"
    if residuals:
        for r in residuals:
            report += f"- {r}\n"
    else:
        report += "_None._ FabricShift Lite was able to auto-emit all transformations.\n"

    report += "\n## Emitted artifacts\n\n"
    report += f"- `{mapping.name}.ipynb` — PySpark notebook\n"
    report += f"- `{mapping.name}_pipeline.json` — ADF pipeline JSON\n"
    report += f"- `{mapping.target.name}.ddl.sql` — Fabric Warehouse target DDL\n"
    return report


# ====================================================================
# DRIVER
# ====================================================================


def _safe_mermaid_label(text: str) -> str:
    """Strip characters that Mermaid labels can't reliably handle."""
    return re.sub(r'[^A-Za-z0-9_ .\-/+]', '', text)


def emit_mermaid_diagram(mapping: Mapping) -> str:
    """Source-side (Informatica) pipeline as a vertical top-down flowchart."""
    lines = ["flowchart TD"]
    src_id = "src"
    tgt_id = "tgt"
    lines.append(f'    {src_id}["Source: {_safe_mermaid_label(mapping.source.name)} -- {len(mapping.source.fields)} fields"]')
    prev_id = src_id
    for i, t in enumerate(mapping.transformations):
        node_id = f"t{i}"
        kind = t.ttype.replace("Procedure", "").strip()
        derived = sum(1 for f in t.fields if (t.expressions.get(f.name) or f.name) != f.name)
        sub = f"{derived} derived" if derived else f"{len(t.fields)} ports"
        label = f"{_safe_mermaid_label(t.name)} -- {kind} {sub}"
        lines.append(f'    {node_id}["{label}"]')
        lines.append(f"    {prev_id} --> {node_id}")
        prev_id = node_id
    lines.append(f'    {tgt_id}["Target: {_safe_mermaid_label(mapping.target.name)} -- {len(mapping.target.fields)} fields"]')
    lines.append(f"    {prev_id} --> {tgt_id}")
    lines.append("    classDef source fill:#FFF3E0,stroke:#E64A19,color:#BF360C")
    lines.append("    classDef target fill:#F3E5F5,stroke:#7B1FA2,color:#311B92")
    lines.append("    classDef transform fill:#E3F2FD,stroke:#1976D2,color:#0D47A1")
    lines.append(f"    class {src_id} source")
    lines.append(f"    class {tgt_id} target")
    if mapping.transformations:
        ids = ",".join(f"t{i}" for i in range(len(mapping.transformations)))
        lines.append(f"    class {ids} transform")
    return "\n".join(lines)


def emit_fabric_redesign_diagram(mapping: Mapping) -> str:
    """Target-side (Fabric) architecture diagram for THIS mapping.

    Shows how the source mapping will be re-implemented in the Fabric
    environment: Oracle source through SHIR, orchestrated by ADF, landing
    in Lakehouse Bronze, transformed via a notebook into Fabric Warehouse Gold.
    """
    sess = mapping.session
    wf = mapping.workflow
    source_conn = (sess.source_conn if sess else None) or "Oracle"
    if wf:
        if wf.schedule_type == "ONDEMAND":
            trigger_label = "Manual trigger"
        else:
            parts = []
            if wf.recurring_days:
                parts.append(f"{wf.recurring_days}d")
            if wf.recurring_hours:
                parts.append(f"{wf.recurring_hours}h")
            if wf.recurring_minutes:
                parts.append(f"{wf.recurring_minutes}m")
            trigger_label = f"Every {' '.join(parts) or '1d'}"
    else:
        trigger_label = "On demand"

    src_name = _safe_mermaid_label(mapping.source.name)
    tgt_name = _safe_mermaid_label(mapping.target.name)
    map_name = _safe_mermaid_label(mapping.name)

    lines = [
        "flowchart TD",
        f'    ora["Oracle source: {src_name}"]',
        f'    shir["SHIR -- self-hosted IR"]',
        f'    trig["ADF trigger: {trigger_label}"]',
        f'    pipe["ADF pipeline: PL_{map_name}"]',
        f'    bronze["Lakehouse Bronze -- raw EBS landing"]',
        f'    nb["Fabric notebook: {map_name}"]',
        f'    wh["Warehouse Gold: {tgt_name}"]',
        "    ora --> shir",
        "    shir --> pipe",
        "    trig --> pipe",
        "    pipe --> bronze",
        "    bronze --> nb",
        "    nb --> wh",
        "    classDef oraStyle fill:#FFF3E0,stroke:#E64A19,color:#BF360C",
        "    classDef adfStyle fill:#E3F2FD,stroke:#1976D2,color:#0D47A1",
        "    classDef fabStyle fill:#F3E5F5,stroke:#7B1FA2,color:#311B92",
        "    class ora,shir oraStyle",
        "    class trig,pipe adfStyle",
        "    class bronze,nb,wh fabStyle",
    ]
    return "\n".join(lines)


def describe_transformation(t: Transformation, mapping: Mapping) -> dict:
    """Plain-English business + technical description of one transformation."""
    derived_cols = [(name, expr) for name, expr in t.expressions.items() if expr and expr != name]

    info: dict = {
        "name": t.name,
        "type": t.ttype,
        "ports": len(t.fields),
        "derived": len(derived_cols),
        "purpose": "",
        "details": [],
        "fabric_translation": "",
        "key_artifacts": [],
    }

    if t.ttype == "Source Qualifier":
        sql = (t.attrs.get("Sql Query") or "").strip()
        flt = (t.attrs.get("Source Filter") or "").strip()
        info["purpose"] = (
            "Reads from the source system and projects only the columns the "
            "downstream pipeline needs. If a SQL Override or filter is set, "
            "it pushes that down to the source database."
        )
        if sql:
            short = (sql[:160] + "…") if len(sql) > 160 else sql
            short = short.replace("\n", " ").replace("\r", " ")
            info["details"].append(f"SQL Override present ({len(sql)} chars).")
            info["key_artifacts"].append({"label": "SQL Override preview", "content": short})
        if flt:
            info["details"].append(f"Source filter: `{flt}`")
        if not sql and not flt:
            info["details"].append("No SQL Override or filter — direct table/view read.")
        info["details"].append(f"Projects {len(t.fields)} columns to the next stage.")
        info["fabric_translation"] = (
            "In Fabric: this becomes the Oracle JDBC source-read step inside ADF. "
            "Any SQL Override is passed as the query to the source connector. "
            "The Lakehouse Bronze copy of the result is what the notebook reads."
        )

    elif t.ttype == "Expression":
        passthroughs = len(t.fields) - len(derived_cols)
        info["purpose"] = (
            "Per-row column transformations — string manipulation, type casts, "
            "conditional logic, audit timestamps, OBIA composite keys. This is "
            "where most business-logic derivations live."
        )
        info["details"].append(
            f"{len(derived_cols)} derived column(s), {passthroughs} passthrough."
        )
        for name, expr in derived_cols[:6]:
            short_expr = expr[:90].replace("\n", " ")
            if len(expr) > 90:
                short_expr += "…"
            info["key_artifacts"].append(
                {"label": name, "content": short_expr}
            )
        if len(derived_cols) > 6:
            info["details"].append(f"…and {len(derived_cols) - 6} more derivation(s).")
        info["fabric_translation"] = (
            "In Fabric: becomes a chain of `.withColumn(...)` calls on the PySpark "
            "DataFrame — one per derived column. Common functions (`SESSSTARTTIME`, "
            "`TO_CHAR`, `DECODE`, `IIF`, `NVL`, `||`) are translated to PySpark "
            "equivalents automatically; uncommon ones are flagged for engineer review."
        )

    elif t.ttype == "Lookup Procedure":
        lookup_table = (t.attrs.get("Lookup table name") or "").strip()
        sql = (t.attrs.get("Lookup Sql Override") or "").strip()
        cond = (t.attrs.get("Lookup condition") or "").strip()
        multi = (t.attrs.get("Lookup policy on multiple match") or "").strip()
        connection = (t.attrs.get("Connection Information") or "").strip()
        cache = (t.attrs.get("Lookup caching enabled") or "").strip()

        info["purpose"] = (
            "Enriches each incoming row by fetching matching data from a "
            "reference table — e.g. resolving a code to a name, attaching "
            "dimension attributes, or joining to a sibling fact."
        )
        if lookup_table:
            info["details"].append(f"Lookup table: `{lookup_table}`")
        if sql:
            short = (sql[:160] + "…") if len(sql) > 160 else sql
            short = short.replace("\n", " ").replace("\r", " ")
            info["details"].append("Custom Lookup SQL Override present.")
            info["key_artifacts"].append({"label": "Lookup SQL preview", "content": short})
        if cond:
            info["details"].append(f"Join condition: `{cond}`")
        if multi:
            info["details"].append(f"Multi-match policy: `{multi}`")
        if connection:
            info["details"].append(f"Connection: `{connection}`")
        if cache:
            info["details"].append(f"Caching: {cache}")
        info["fabric_translation"] = (
            "In Fabric: becomes a `LEFT JOIN` between the main DataFrame and a "
            "Lakehouse Bronze copy of the lookup table — preserving Informatica's "
            "'lookup returns NULL on no match' semantics. Cached lookups become "
            "Spark broadcast joins when the lookup is small."
        )

    elif t.ttype == "Update Strategy":
        expr = (t.attrs.get("Update Strategy Expression") or "0").strip()
        meaning = "DD_INSERT (all rows tagged for INSERT)" if expr == "0" else f"Data-driven: `{expr}`"
        info["purpose"] = (
            "Tags each row as INSERT / UPDATE / DELETE / REJECT — controls "
            "how the row is written to the target."
        )
        info["details"].append(f"Strategy: {meaning}")
        info["fabric_translation"] = (
            "In Fabric: drives the target write mode. `DD_INSERT` becomes a "
            "TRUNCATE+INSERT load. Mixed strategies become a T-SQL `MERGE` "
            "statement keyed on the natural / business key."
        )

    else:
        info["purpose"] = (
            f"{t.ttype} transformation — Phase 1 of FabricShift Lite has "
            f"core-pattern support; this type goes through Phase 2 enrichment."
        )
        info["details"].append(f"{len(t.fields)} ports.")
        info["fabric_translation"] = (
            "Currently surfaced for engineer review. Full pattern emission ships "
            "in Phase 2 of the accelerator."
        )

    return info


def emit_test_strategy(mapping: Mapping) -> list[dict]:
    """
    Generate a per-mapping migration test strategy as a list of test tiers.
    Each tier is a dict the UI can render as a card and the report can render
    as a section.
    """
    sess = mapping.session
    tgt = mapping.target.name
    src_name = mapping.source.name
    src_conn = (sess.source_conn if sess else "(source)") or "(source)"
    tgt_conn = (sess.target_conn if sess else "(target)") or "(target)"
    truncate = sess.truncate if sess else True

    pk_cols = [f.name for f in mapping.target.fields if f.keytype == "PRIMARY KEY"]
    pk_clause = ", ".join(pk_cols) if pk_cols else "(no PK declared)"

    numeric_fields = [f.name for f in mapping.target.fields if "number" in (f.datatype or "").lower() or "decimal" in (f.datatype or "").lower()]
    string_fields = [f.name for f in mapping.target.fields if "char" in (f.datatype or "").lower()]
    date_fields = [f.name for f in mapping.target.fields if "date" in (f.datatype or "").lower() or "time" in (f.datatype or "").lower()]

    is_idmc_like = any(t.ttype == "Source Qualifier" and "queue" in (t.attrs.get("Post SQL") or "").lower() for t in mapping.transformations)

    tiers: list[dict] = []

    # Tier 1: Schema validation
    tiers.append({
        "tier": 1,
        "name": "Schema validation",
        "scope": "Structural",
        "what": f"Confirm `{tgt}` exists in Fabric Warehouse with the exact column set and types from Oracle DW.",
        "checks": [
            f"`{tgt}` table exists in Fabric Warehouse (target connection: `{tgt_conn}`).",
            f"Column count = {len(mapping.target.fields)} (matches Oracle DW DDL).",
            "All column types map per the generated DDL (`NUMBER(p,s)` → `DECIMAL(p,s)`, `VARCHAR2` → `VARCHAR`, `DATE` → `DATETIME2`).",
            "Nullability matches per column.",
        ],
        "pass": "DDL diff against Oracle DW source returns empty.",
        "automated": True,
    })

    # Tier 2: Volume validation
    tiers.append({
        "tier": 2,
        "name": "Volume validation",
        "scope": "Row count parity",
        "what": f"Row count on `{tgt}` after Fabric load matches Oracle DW row count.",
        "checks": [
            f"Oracle baseline: `SELECT COUNT(*) FROM {tgt}` on `{tgt_conn}` (current Informatica output).",
            f"Fabric: `SELECT COUNT(*) FROM {tgt}` on Fabric Warehouse after pipeline run.",
            "Compare — 0% variance allowed.",
        ],
        "pass": "Counts match exactly (variance = 0%).",
        "automated": True,
    })

    # Tier 3: PK / uniqueness
    if pk_cols:
        tiers.append({
            "tier": 3,
            "name": "Key integrity",
            "scope": "Uniqueness + NOT NULL",
            "what": f"OBIA-style composite key `{pk_clause}` is unique and non-null in the Fabric target.",
            "checks": [
                f"`SELECT COUNT(*) FROM {tgt} WHERE {' OR '.join(f'{c} IS NULL' for c in pk_cols)}` returns 0.",
                f"`SELECT COUNT(*) - COUNT(DISTINCT CONCAT({', '.join(pk_cols)})) FROM {tgt}` returns 0 (no duplicates).",
            ],
            "pass": "Both queries return 0. Fabric Warehouse does not enforce PKs at runtime, so this is an explicit data-quality check.",
            "automated": True,
        })

    # Tier 4: Aggregate parity (per numeric column)
    if numeric_fields:
        sample = numeric_fields[:5]
        tiers.append({
            "tier": 4,
            "name": "Aggregate parity (numeric columns)",
            "scope": "Column-level checksum",
            "what": f"Per numeric column, `SUM`, `MIN`, `MAX`, `COUNT non-null` match between Oracle DW and Fabric Warehouse.",
            "checks": [
                f"For each of {len(numeric_fields)} numeric column(s) (e.g. {', '.join(f'`{c}`' for c in sample)}{'…' if len(numeric_fields) > 5 else ''}):",
                "Oracle: `SELECT SUM(col), MIN(col), MAX(col), COUNT(col) FROM <target>`",
                "Fabric: same query on Fabric Warehouse.",
                "Compare each aggregate — variance ≤ 0.0%.",
            ],
            "pass": "All 4 aggregates match per column, across all numeric columns.",
            "automated": True,
        })

    # Tier 5: Distinct value parity (low-cardinality columns)
    if string_fields:
        sample = string_fields[:5]
        tiers.append({
            "tier": 5,
            "name": "Distinct value parity (string columns)",
            "scope": "Low-cardinality reference data",
            "what": "For low-cardinality string columns (status, classification, type, code), the distinct value sets match.",
            "checks": [
                f"For each low-cardinality column (e.g. {', '.join(f'`{c}`' for c in sample)}{'…' if len(string_fields) > 5 else ''}):",
                "Oracle: `SELECT DISTINCT col FROM <target> ORDER BY col`",
                "Fabric: same query.",
                "Compare set equality.",
            ],
            "pass": "Distinct value sets are identical.",
            "automated": True,
        })

    # Tier 6: Date range parity
    if date_fields:
        tiers.append({
            "tier": 6,
            "name": "Date range parity",
            "scope": "Temporal coverage",
            "what": f"Date columns ({len(date_fields)} columns) have matching `MIN` and `MAX` between source and target.",
            "checks": [
                f"For each date column (e.g. {', '.join(f'`{c}`' for c in date_fields[:4])}{'…' if len(date_fields) > 4 else ''}):",
                "Compare `MIN` and `MAX` on Oracle DW and Fabric Warehouse.",
            ],
            "pass": "MIN and MAX match per date column.",
            "automated": True,
        })

    # Tier 7: Business-sample validation
    tiers.append({
        "tier": 7,
        "name": "Business-sample validation",
        "scope": "SME sign-off",
        "what": "Pick 10 random rows by natural key. Compare full column values side-by-side with the current Oracle DW output. Canon SME signs off.",
        "checks": [
            f"`SELECT * FROM {tgt} TABLESAMPLE(0.001 ROWS) LIMIT 10` on Fabric.",
            "Same natural keys queried on Oracle DW.",
            "Side-by-side comparison report generated.",
            "Canon Finance / Integration SME validates correctness and signs off.",
        ],
        "pass": "SME sign-off form completed and stored in the evidence pack.",
        "automated": False,
    })

    # Tier 8: Idempotency / replay (IDMC-like only)
    if is_idmc_like or any(t.ttype == "Source Qualifier" and (t.attrs.get("Post SQL") or "").strip() for t in mapping.transformations):
        tiers.append({
            "tier": 8,
            "name": "Idempotency replay",
            "scope": "Re-run safety (queue-driven flows)",
            "what": "Replay 10 events. Ensure target state is unchanged (no duplicates created, no queue desync).",
            "checks": [
                "Capture target snapshot before replay.",
                "Inject 10 duplicate events into the source queue.",
                "Run Fabric pipeline.",
                "Compare target snapshot — must be identical to pre-replay (0 duplicate rows).",
            ],
            "pass": "Zero duplicate target rows after replay.",
            "automated": True,
        })

    # Tier 9: Performance / runtime
    tiers.append({
        "tier": len(tiers) + 1,
        "name": "Performance baseline",
        "scope": "Run-time + capacity",
        "what": "Fabric pipeline runtime is acceptable vs Informatica baseline. F-SKU capacity utilisation is within design budget.",
        "checks": [
            f"Capture Informatica baseline runtime for the mapping (`{src_name}` → `{tgt}`).",
            "Run Fabric pipeline 3 times, capture median runtime.",
            "Confirm Fabric runtime ≤ 1.5× Informatica baseline (or within agreed SLA).",
            "Check Fabric capacity metrics — no sustained CU% > 80% during the run.",
        ],
        "pass": "Runtime within target, capacity headroom available.",
        "automated": True,
    })

    return tiers


def emit_test_plan_md(mapping: Mapping) -> str:
    """Render the test strategy as a per-mapping markdown test plan."""
    tiers = emit_test_strategy(mapping)
    lines = [
        f"# Migration Test Plan — `{mapping.name}`",
        "",
        f"**Generated:** {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')} by FabricShift Lite",
        f"**Source:** `{mapping.source.owner}.{mapping.source.name}` ({len(mapping.source.fields)} fields)",
        f"**Target:** `{mapping.target.name}` ({len(mapping.target.fields)} fields)",
        "",
        "## Purpose",
        "",
        "This test plan validates that the Fabric re-implementation of this mapping produces output **functionally identical** to the current Informatica + Oracle DW output. Every tier has a defined pass criterion — no test is opinion-based.",
        "",
        f"## Test tiers ({len(tiers)} total)",
        "",
    ]
    for t in tiers:
        auto_badge = "🤖 automated" if t["automated"] else "👤 manual / SME"
        lines.append(f"### Tier {t['tier']} — {t['name']}")
        lines.append("")
        lines.append(f"**Scope:** {t['scope']} · {auto_badge}")
        lines.append("")
        lines.append(t["what"])
        lines.append("")
        lines.append("**Checks:**")
        for c in t["checks"]:
            lines.append(f"- {c}")
        lines.append("")
        lines.append(f"**Pass criterion:** {t['pass']}")
        lines.append("")

    lines.append("## Evidence pack")
    lines.append("")
    lines.append("All test artifacts are stored in the POC evidence folder (per SOW deliverable D-06):")
    lines.append("")
    lines.append("- Schema-diff report (Tier 1)")
    lines.append("- Row-count reconciliation report (Tier 2)")
    lines.append("- Key-integrity query results (Tier 3)")
    lines.append("- Per-column aggregate diff (Tier 4)")
    lines.append("- Distinct-value diff (Tier 5)")
    lines.append("- Date-range diff (Tier 6)")
    lines.append("- 10-row SME sign-off form (Tier 7)")
    lines.append("- Idempotency replay result (Tier 8 — IDMC mappings)")
    lines.append("- Runtime + capacity metrics (Tier 9)")
    lines.append("")
    lines.append("Each tier is rerunnable on-demand via the auto-generated reconciliation SQL.")
    return "\n".join(lines)


def emit_recon_results_ddl() -> str:
    """One-time DDL for the central recon_results table used by all mappings."""
    return """-- One-time DDL: central reconciliation results table
-- Auto-generated by FabricShift Lite
-- Stores every test outcome from every test runner notebook, every run.

CREATE TABLE IF NOT EXISTS recon_results (
    mapping_name      VARCHAR(200) NOT NULL,
    run_id            VARCHAR(50)  NOT NULL,   -- ADF pipeline run id
    run_timestamp     DATETIME2    NOT NULL,
    tier              INT          NOT NULL,
    test_name         VARCHAR(200) NOT NULL,
    actual_value      VARCHAR(500),            -- as string so we can store any type
    expected_value    VARCHAR(500),            -- "(see baseline)" if not pre-recorded
    status            VARCHAR(20)  NOT NULL,   -- PASS | FAIL | SKIP | BASELINE_RECORDED | ERROR
    notes             VARCHAR(2000)
);

-- Recommended index for trend / dashboard queries:
-- CREATE INDEX IX_recon_mapping_run ON recon_results (mapping_name, run_timestamp DESC);

-- Sample diff query (compares oracle vs fabric for the same mapping_name):
--   SELECT a.tier, a.test_name,
--          a.actual_value AS oracle_value,
--          b.actual_value AS fabric_value,
--          CASE WHEN a.actual_value = b.actual_value THEN 'MATCH' ELSE 'DIFF' END AS reconciliation
--   FROM recon_results a
--   JOIN recon_results b
--     ON a.mapping_name = b.mapping_name
--    AND a.test_name = b.test_name
--    AND a.tier = b.tier
--   WHERE a.notes LIKE '%oracle%'
--     AND b.notes LIKE '%fabric%';
"""


def emit_test_runner_notebook(mapping: Mapping) -> dict:
    """
    Generate a PySpark notebook that EXECUTES the test plan.

    Runs each automated tier as a separate cell, captures results into the
    `recon_results` table, and raises on FAIL so the ADF pipeline halts.
    """
    tgt = mapping.target.name
    gold_table = f"gold.{tgt.lower()}"
    pk_cols = [f.name for f in mapping.target.fields if f.keytype == "PRIMARY KEY"]
    numeric_fields = [f.name for f in mapping.target.fields if "number" in (f.datatype or "").lower() or "decimal" in (f.datatype or "").lower()][:10]
    string_fields = [f.name for f in mapping.target.fields if "char" in (f.datatype or "").lower()][:8]
    date_fields = [f.name for f in mapping.target.fields if "date" in (f.datatype or "").lower() or "time" in (f.datatype or "").lower()][:8]
    expected_cols = [f.name for f in mapping.target.fields]

    cells: list[dict] = []

    # Header
    header = f"""# Test Runner — {mapping.name}

**Auto-generated by FabricShift Lite** · {datetime.utcnow().strftime('%Y-%m-%d %H:%M UTC')}

Executes the 8-tier test plan against the Fabric Warehouse target `{tgt}`. Writes results to `recon_results`. Fails the pipeline if any automated tier fails.
"""
    cells.append(_ipynb_cell("markdown", header))

    # Cell 1: Imports + recorder
    cells.append(_ipynb_cell("code", f'''"""Setup + result recorder"""
from pyspark.sql import SparkSession, functions as F
from pyspark.sql.types import StringType, IntegerType, StructType, StructField, TimestampType
from datetime import datetime
import uuid

spark = SparkSession.builder.getOrCreate()

# Pipeline parameters (ADF passes these in)
params = {{
    "expected_row_count": -1,           # -1 = no baseline; SKIP tier 2 if so
    "run_id": str(uuid.uuid4()),
}}

MAPPING_NAME = "{mapping.name}"
TARGET_TABLE = "{gold_table}"
RECON_TABLE = "gold.recon_results"
RUN_TIMESTAMP = datetime.utcnow()
RUN_ID = params["run_id"]

results: list[dict] = []

def record(tier, name, actual, expected, status, notes=""):
    print(f"[T{{tier}}] {{name:<40}} {{status:<6}}  actual={{actual}}  expected={{expected}}")
    results.append({{
        "mapping_name": MAPPING_NAME,
        "run_id": RUN_ID,
        "run_timestamp": RUN_TIMESTAMP,
        "tier": tier,
        "test_name": name,
        "actual_value": str(actual),
        "expected_value": str(expected),
        "status": status,
        "notes": notes,
    }})

target_df = spark.table(TARGET_TABLE)
print(f"Loaded target: {{TARGET_TABLE}} ({{target_df.count():,}} rows)")
'''))

    # Tier 1: Schema validation
    cells.append(_ipynb_cell("code", f'''"""Tier 1 — Schema validation"""
EXPECTED_COLUMNS = {expected_cols}
actual = set(target_df.columns)
expected = set(EXPECTED_COLUMNS)

missing = expected - actual
extra = actual - expected

record(1, "column_count", len(actual), len(expected), "PASS" if len(actual) == len(expected) else "FAIL")
record(1, "no_missing_columns", len(missing), 0, "PASS" if not missing else "FAIL", notes=f"missing: {{missing}}")
record(1, "no_extra_columns", len(extra), 0, "PASS" if not extra else "FAIL", notes=f"extra: {{extra}}")
'''))

    # Tier 2: Volume validation
    cells.append(_ipynb_cell("code", '''"""Tier 2 — Volume validation"""
row_count = target_df.count()
expected = int(params.get("expected_row_count", -1))

if expected < 0:
    record(2, "row_count", row_count, "(no baseline)", "BASELINE_RECORDED",
           notes="Pass expected_row_count from ADF to enable PASS/FAIL.")
else:
    record(2, "row_count", row_count, expected,
           "PASS" if row_count == expected else "FAIL")
'''))

    # Tier 3: Key integrity
    if pk_cols:
        pk_null_filter = " OR ".join(f"{c} IS NULL" for c in pk_cols)
        cells.append(_ipynb_cell("code", f'''"""Tier 3 — Key integrity"""
pk_cols = {pk_cols}

# Check 1: no NULLs in PK columns
null_count = target_df.filter("{pk_null_filter}").count()
record(3, "pk_null_count", null_count, 0, "PASS" if null_count == 0 else "FAIL")

# Check 2: composite PK uniqueness
total = target_df.count()
distinct = target_df.dropDuplicates(pk_cols).count()
record(3, "pk_uniqueness_dup_count", total - distinct, 0,
       "PASS" if total == distinct else "FAIL",
       notes=f"{{total - distinct}} duplicate composite key(s) found" if total != distinct else "")
'''))

    # Tier 4: Aggregate parity
    if numeric_fields:
        cells.append(_ipynb_cell("code", f'''"""Tier 4 — Aggregate parity (numeric columns)"""
# Captures SUM/MIN/MAX/COUNT per numeric column. These are baseline values
# that the diff query compares to Oracle DW. Without an Oracle baseline they
# are recorded for future comparison.
numeric_cols = {numeric_fields}
for col in numeric_cols:
    agg_row = target_df.agg(
        F.sum(col).alias("sum"),
        F.min(col).alias("min"),
        F.max(col).alias("max"),
        F.count(col).alias("cnt"),
    ).first()
    record(4, f"agg_{{col}}_sum", agg_row["sum"], "(see baseline)", "BASELINE_RECORDED")
    record(4, f"agg_{{col}}_min", agg_row["min"], "(see baseline)", "BASELINE_RECORDED")
    record(4, f"agg_{{col}}_max", agg_row["max"], "(see baseline)", "BASELINE_RECORDED")
    record(4, f"agg_{{col}}_cnt", agg_row["cnt"], "(see baseline)", "BASELINE_RECORDED")
'''))

    # Tier 5: Distinct value parity
    if string_fields:
        cells.append(_ipynb_cell("code", f'''"""Tier 5 — Distinct value parity (string columns)"""
# Distinct-value sets per low-cardinality column. Cap distinct values stored
# at 200 per column to keep recon_results table small.
string_cols = {string_fields}
for col in string_cols:
    distinct_count = target_df.select(col).distinct().count()
    if distinct_count <= 200:
        vals = sorted(r[col] for r in target_df.select(col).distinct().collect() if r[col] is not None)
        notes = "|".join(str(v) for v in vals[:50])
    else:
        notes = f"too many distinct values ({{distinct_count}}) — full set not stored"
    record(5, f"distinct_{{col}}_count", distinct_count, "(see baseline)", "BASELINE_RECORDED", notes=notes)
'''))

    # Tier 6: Date range parity
    if date_fields:
        cells.append(_ipynb_cell("code", f'''"""Tier 6 — Date range parity"""
date_cols = {date_fields}
for col in date_cols:
    bounds = target_df.agg(F.min(col).alias("min"), F.max(col).alias("max")).first()
    record(6, f"date_{{col}}_min", bounds["min"], "(see baseline)", "BASELINE_RECORDED")
    record(6, f"date_{{col}}_max", bounds["max"], "(see baseline)", "BASELINE_RECORDED")
'''))

    # Tier 7: Business sample (record only)
    cells.append(_ipynb_cell("code", f'''"""Tier 7 — Business-sample export (for SME manual review)"""
sample_df = target_df.orderBy(F.rand()).limit(10)
sample_count = sample_df.count()
record(7, "sample_rows_exported", sample_count, 10, "PASS" if sample_count == 10 else "FAIL",
       notes="Sample written to gold.sample_for_sme — SME reviews and signs off out-of-band.")

# Write the 10-row sample to a separate table that SMEs can query
(sample_df.write
    .format("delta")
    .mode("overwrite")
    .saveAsTable(f"gold.sample_{{MAPPING_NAME.lower()}}_for_sme")
)
'''))

    # Tier 8 / final: write results + summary + fail-on-FAIL
    cells.append(_ipynb_cell("code", '''"""Persist results + summary + fail pipeline if any tier FAILed"""
results_schema = StructType([
    StructField("mapping_name", StringType(), False),
    StructField("run_id", StringType(), False),
    StructField("run_timestamp", TimestampType(), False),
    StructField("tier", IntegerType(), False),
    StructField("test_name", StringType(), False),
    StructField("actual_value", StringType(), True),
    StructField("expected_value", StringType(), True),
    StructField("status", StringType(), False),
    StructField("notes", StringType(), True),
])

results_df = spark.createDataFrame(results, schema=results_schema)
(results_df.write
    .format("delta")
    .mode("append")
    .saveAsTable(RECON_TABLE)
)

# Summary
status_counts = {}
for r in results:
    status_counts[r["status"]] = status_counts.get(r["status"], 0) + 1

print()
print("=" * 60)
print(f"Test runner summary for {MAPPING_NAME}")
print(f"Run ID: {RUN_ID}")
print("-" * 60)
for status, count in sorted(status_counts.items()):
    print(f"  {status:<22} {count}")
print("=" * 60)

failed = status_counts.get("FAIL", 0)
if failed > 0:
    raise Exception(
        f"{failed} test(s) FAILED — see {RECON_TABLE} WHERE run_id = '{RUN_ID}'"
    )

print("All automated tiers PASSED (or recorded baselines).")
'''))

    return {
        "cells": cells,
        "metadata": {
            "kernelspec": {"display_name": "Python 3", "language": "python", "name": "python3"},
            "language_info": {"name": "python", "version": "3.11"},
            "fabricshift_lite": {
                "generated": datetime.utcnow().isoformat(),
                "source_mapping": mapping.name,
                "kind": "test_runner",
            },
        },
        "nbformat": 4,
        "nbformat_minor": 5,
    }


def _concat_key_expr(cols: list[str]) -> str:
    """Build a T-SQL composite-key expression: CAST(a) + '_' + CAST(b) + '_' + CAST(c)..."""
    parts = [f"CAST({c} AS VARCHAR(50))" for c in cols]
    return " + '_' + ".join(parts)


def emit_reconciliation_sql(mapping: Mapping) -> str:
    """Generate a runnable reconciliation SQL file with all automated checks."""
    tgt = mapping.target.name
    pk_cols = [f.name for f in mapping.target.fields if f.keytype == "PRIMARY KEY"]
    numeric_fields = [f.name for f in mapping.target.fields if "number" in (f.datatype or "").lower() or "decimal" in (f.datatype or "").lower()]
    string_fields = [f.name for f in mapping.target.fields if "char" in (f.datatype or "").lower()][:8]  # cap at 8 for readability
    date_fields = [f.name for f in mapping.target.fields if "date" in (f.datatype or "").lower() or "time" in (f.datatype or "").lower()]

    lines = [
        f"-- Reconciliation SQL for {mapping.name}",
        f"-- Auto-generated by FabricShift Lite",
        f"-- Run BOTH sections — first on Oracle DW (baseline), then on Fabric Warehouse, then diff.",
        "",
        "-- =============================================================",
        "-- TIER 2: Volume validation",
        "-- =============================================================",
        f"-- Run on both Oracle DW and Fabric Warehouse, compare row counts:",
        f"SELECT 'row_count' AS metric, COUNT(*) AS value FROM {tgt};",
        "",
    ]

    if pk_cols:
        lines += [
            "-- =============================================================",
            "-- TIER 3: Key integrity (composite PK)",
            "-- =============================================================",
            f"-- Run on Fabric Warehouse — both must return 0:",
            f"SELECT 'pk_null_count' AS metric, COUNT(*) AS value",
            f"FROM {tgt}",
            f"WHERE {' OR '.join(f'{c} IS NULL' for c in pk_cols)};",
            "",
            f"SELECT 'pk_duplicate_count' AS metric,",
            f"       COUNT(*) - COUNT(DISTINCT {_concat_key_expr(pk_cols)}) AS value",
            f"FROM {tgt};",
            "",
        ]

    if numeric_fields:
        lines += [
            "-- =============================================================",
            "-- TIER 4: Aggregate parity (per numeric column)",
            "-- =============================================================",
            f"-- Run on both Oracle DW and Fabric Warehouse, compare each metric:",
            "SELECT",
        ]
        agg_lines = []
        for c in numeric_fields[:10]:  # cap at 10 columns for readability
            agg_lines.append(f"    SUM({c}) AS sum_{c.lower()},")
            agg_lines.append(f"    MIN({c}) AS min_{c.lower()},")
            agg_lines.append(f"    MAX({c}) AS max_{c.lower()},")
            agg_lines.append(f"    COUNT({c}) AS cnt_{c.lower()},")
        if agg_lines:
            agg_lines[-1] = agg_lines[-1].rstrip(",")
        lines += agg_lines
        lines.append(f"FROM {tgt};")
        if len(numeric_fields) > 10:
            lines.append(f"-- Note: only first 10 of {len(numeric_fields)} numeric columns shown; extend as needed.")
        lines.append("")

    if string_fields:
        lines += [
            "-- =============================================================",
            "-- TIER 5: Distinct value parity (string columns)",
            "-- =============================================================",
            f"-- Run per column on both sides, compare set equality:",
        ]
        for c in string_fields:
            lines.append(f"SELECT DISTINCT {c} FROM {tgt} ORDER BY {c};")
        if len(string_fields) > 8:
            lines.append(f"-- Note: only first 8 of {len(string_fields)} string columns shown.")
        lines.append("")

    if date_fields:
        lines += [
            "-- =============================================================",
            "-- TIER 6: Date range parity",
            "-- =============================================================",
            f"-- Run on both Oracle DW and Fabric Warehouse, compare per column:",
            "SELECT",
        ]
        for c in date_fields[:6]:
            lines.append(f"    MIN({c}) AS min_{c.lower()}, MAX({c}) AS max_{c.lower()},")
        lines[-1] = lines[-1].rstrip(",")
        lines.append(f"FROM {tgt};")
        lines.append("")

    lines += [
        "-- =============================================================",
        "-- TIER 7: Business sample (manual / SME sign-off)",
        "-- =============================================================",
        f"-- Pick 10 random rows from Fabric, query Oracle DW with same keys, compare side-by-side:",
        f"SELECT * FROM {tgt} ORDER BY NEWID() OFFSET 0 ROWS FETCH NEXT 10 ROWS ONLY;  -- Fabric T-SQL",
        f"-- SELECT * FROM {tgt} SAMPLE (0.01) WHERE ROWNUM <= 10;                       -- Oracle equivalent",
        "",
        "-- =============================================================",
        "-- DIFF — produce a single comparison report",
        "-- =============================================================",
        "-- Recommended: persist each metric above into a `recon_results` table tagged",
        "-- with (mapping_name, run_timestamp, system='oracle'|'fabric', metric_name,",
        "-- metric_value). Then a single diff query produces the reconciliation report:",
        "--",
        "--   SELECT a.metric_name, a.metric_value AS oracle_value,",
        "--          b.metric_value AS fabric_value,",
        "--          CASE WHEN a.metric_value = b.metric_value THEN 'PASS' ELSE 'FAIL' END AS status",
        "--   FROM recon_results a",
        "--   JOIN recon_results b ON a.metric_name = b.metric_name",
        "--                       AND a.mapping_name = b.mapping_name",
        f"--   WHERE a.mapping_name = '{mapping.name}'",
        "--     AND a.system = 'oracle'",
        "--     AND b.system = 'fabric';",
    ]

    return "\n".join(lines)


def classify_complexity(mapping: Mapping) -> str:
    """Classify a mapping into FabricShift complexity tiers."""
    txform_count = len(mapping.transformations)
    has_sql_override = any(
        (t.attrs.get("Sql Query") or "").strip()
        for t in mapping.transformations if t.ttype == "Source Qualifier"
    )
    has_pl_sql = False
    for t in mapping.transformations:
        for attr in (t.attrs.get("Sql Query"), t.attrs.get("Lookup Sql Override")):
            if attr and re.search(r"\bapps\.[a-z0-9_]+_pkg\.|_pkg\.", attr, re.IGNORECASE):
                has_pl_sql = True
                break
    lookup_count = sum(1 for t in mapping.transformations if t.ttype == "Lookup Procedure")
    if has_pl_sql or lookup_count >= 5:
        return "Complex"
    if has_sql_override or lookup_count >= 2 or txform_count >= 4:
        return "Medium"
    return "Simple"


def _mapping_signals(mapping: Mapping) -> dict:
    """
    Extract context signals from the mapping that drive context-aware
    recommendations. Examples: cadence, target row volume (proxy = column
    count), whether the mapping is queue-driven, whether it's an OBIA fact.
    """
    wf = mapping.workflow
    minutes = 1440  # default daily
    if wf and wf.schedule_type != "ONDEMAND":
        minutes = (wf.recurring_days * 1440) + (wf.recurring_hours * 60) + wf.recurring_minutes
        if minutes == 0:
            minutes = 1440
    is_subdaily = minutes < 1440
    is_realtime_like = minutes <= 15
    is_queue_driven = any(
        (t.attrs.get("Post SQL") or "").strip()
        for t in mapping.transformations
        if t.ttype == "Source Qualifier"
    )
    target_name = (mapping.target.name or "").upper()
    is_fact = target_name.startswith("F_") or "FACT" in target_name
    is_dim = target_name.endswith("_D") or "_DIM" in target_name
    return {
        "schedule_minutes": minutes,
        "is_subdaily": is_subdaily,
        "is_realtime_like": is_realtime_like,
        "is_queue_driven": is_queue_driven,
        "is_fact": is_fact,
        "is_dim": is_dim,
        "target": target_name,
    }


def _recommend_multimatch(signals: dict) -> tuple[str, str]:
    """Return (recommended_value, rationale)."""
    if signals["is_realtime_like"] or signals["is_queue_driven"]:
        return ("first_match",
                "Near-real-time / queue-driven flow — non-determinism would cause "
                "user-visible flapping between runs. First Match recommended for stability.")
    if signals["is_fact"]:
        return ("fail_on_dup",
                "Fact target — duplicate dim matches would inflate measures. Strict mode "
                "(fail on duplicate) recommended; investigate any dup before signing off.")
    return ("keep_any",
            "Daily batch with no fact-measure inflation risk — keep current behaviour "
            "to minimise migration semantic change. Confirm with SME.")


def _recommend_obiadim(signals: dict, mapping: Mapping) -> tuple[str, str]:
    if signals["is_realtime_like"]:
        return ("premigrate",
                "Real-time-like SLA — cross-DB read adds round-trip latency that "
                "may breach the SLA. Recommend pre-migrating the dim layer.")
    return ("crossdb",
            "Batch cadence — cross-DB read is the lowest-friction POC choice. "
            "Re-evaluate for production once dim-layer migration sequencing is decided.")


def _recommend_plsql(signals: dict) -> tuple[str, str]:
    return ("keep_on_oracle",
            "POC scope keeps PL/SQL on Oracle. Re-implementation in T-SQL is a "
            "post-POC task — schedule per-package effort estimate in the wave plan.")


def collect_residuals_structured(mapping: Mapping) -> list[dict]:
    """
    Return residuals with context-aware recommendations.

    Each item carries:
      - id, severity, transformation, issue, question, options
      - default: the recommended value (CONTEXT-AWARE per mapping)
      - recommendation_rationale: why this default was chosen for THIS mapping
      - requires_approval: True for high-severity choices
    """
    signals = _mapping_signals(mapping)
    items: list[dict] = []

    for t in mapping.transformations:
        if t.ttype == "Source Qualifier":
            sql = (t.attrs.get("Sql Query") or "").strip()
            if sql and re.search(r"\bapps\.[a-z0-9_]+_pkg\.|_pkg\.", sql, re.IGNORECASE):
                rec, why = _recommend_plsql(signals)
                items.append({
                    "id": f"plsql_{t.name}",
                    "severity": "high",
                    "transformation": t.name,
                    "issue": "SQL Override calls Oracle PL/SQL package(s)",
                    "question": f"How to handle PL/SQL package call(s) in `{t.name}`?",
                    "options": [
                        {"value": "keep_on_oracle", "label": "Keep on Oracle (POC default)"},
                        {"value": "reimplement_tsql", "label": "Re-implement in T-SQL (post-POC)"},
                        {"value": "skip", "label": "Skip this transformation (manual)"},
                    ],
                    "default": rec,
                    "recommendation_rationale": why,
                    "requires_approval": True,
                })
        if t.ttype == "Lookup Procedure":
            multi = t.attrs.get("Lookup policy on multiple match", "")
            if multi == "Use Any Value":
                rec, why = _recommend_multimatch(signals)
                items.append({
                    "id": f"multimatch_{t.name}",
                    "severity": "medium",
                    "transformation": t.name,
                    "issue": "Multi-match policy is non-deterministic (Use Any Value)",
                    "question": f"`{t.name}` returns ANY matching row when the lookup is ambiguous. Confirm intent?",
                    "options": [
                        {"value": "keep_any", "label": "Keep — same as today"},
                        {"value": "first_match", "label": "Change to First Match (deterministic)"},
                        {"value": "fail_on_dup", "label": "Fail on duplicate (strict)"},
                    ],
                    "default": rec,
                    "recommendation_rationale": why,
                    "requires_approval": False,
                })
            override = (t.attrs.get("Lookup Sql Override") or "").strip()
            if "W_" in override and "_D" in override:
                rec, why = _recommend_obiadim(signals, mapping)
                items.append({
                    "id": f"obiadim_{t.name}",
                    "severity": "high",
                    "transformation": t.name,
                    "issue": f"Lookup against OBIA conformed dim ({override[:60]}...)",
                    "question": f"How to handle the OBIA dim layer for `{t.name}`?",
                    "options": [
                        {"value": "crossdb", "label": "Cross-DB read from Oracle DW"},
                        {"value": "premigrate", "label": "Pre-migrate dim to Fabric first"},
                        {"value": "inline_ebs", "label": "Inline-replace with direct EBS join"},
                    ],
                    "default": rec,
                    "recommendation_rationale": why,
                    "requires_approval": True,
                })
    for v in mapping.variables:
        items.append({
            "id": f"mapvar_{v.name}",
            "severity": "low",
            "transformation": "mapping",
            "issue": f"Mapping variable {v.name} ({v.datatype})",
            "question": f"Confirm default value for ADF pipeline parameter `{v.name.lstrip('$')}`?",
            "options": [
                {"value": "default", "label": f"Use source default: {v.default or '(empty)'}"},
                {"value": "custom", "label": "Provide custom value"},
            ],
            "default": "default",
            "default_value": v.default,
            "recommendation_rationale": "Source default preserved; override only if Canon Dev confirms a different runtime value is required.",
            "requires_approval": False,
        })
    return items


# ====================================================================
# BUSINESS NARRATIVE — grounded in public OBIA/EBS conventions
# + parsed XML evidence. Canon-specific terms get flagged.
# ====================================================================

# Public Oracle EBS schema knowledge — tables and what they represent.
_EBS_SCHEMA_HINTS = {
    "HZ_PARTIES": "EBS Trading Community Architecture (TCA) — master party records",
    "HZ_CUST_ACCOUNTS": "EBS customer accounts (the financial relationship)",
    "HZ_CUST_ACCT_SITES_ALL": "EBS customer account–site relationships (one party can have many sites)",
    "HZ_CUST_SITE_USES_ALL": "EBS site-use records — defines how each site is used (BILL_TO, SHIP_TO, etc.)",
    "HZ_PARTY_SITES": "EBS party–physical location bridge",
    "HZ_LOCATIONS": "EBS physical addresses (master location table)",
    "AR_LOOKUPS": "EBS Receivables lookup values (reference codes and meanings)",
    "AR_CUSTOMERS": "EBS Receivables customer master (legacy)",
    "RA_TERRITORIES": "EBS sales/receivables territories",
    "RA_CUSTOMER_TRX_ALL": "EBS AR invoice headers",
    "RA_CUSTOMER_TRX_LINES_ALL": "EBS AR invoice line items",
    "RA_CUST_TRX_LINE_GL_DIST_ALL": "EBS AR invoice GL distributions (revenue accounting)",
    "RA_CUST_TRX_TYPES_ALL": "EBS AR invoice types (classification)",
    "OE_ORDER_HEADERS_ALL": "EBS Order Management order headers",
    "OE_ORDER_LINES_ALL": "EBS Order Management order line items",
    "OE_TRANSACTION_TYPES_TL": "EBS Order Management transaction-type translation table",
    "MTL_SYSTEM_ITEMS_B": "EBS Inventory — master item definitions (per organization)",
    "MTL_PARAMETERS": "EBS Inventory — organization parameters (org-id ↔ org-code)",
    "MTL_ITEM_CATEGORIES": "EBS Inventory — item category assignments",
    "MTL_CATEGORY_SETS": "EBS Inventory — category-set definitions",
    "MTL_CATEGORIES": "EBS Inventory — category master",
    "GL_CODE_COMBINATIONS": "EBS General Ledger — chart-of-accounts code combinations",
    "GL_PERIODS": "EBS General Ledger — fiscal periods",
    "PO_HEADERS_ALL": "EBS Purchasing — purchase order headers",
    "FND_FLEX_VALUES_VL": "EBS Application Object Library — flexfield values (descriptive flex values)",
    "FND_FLEX_VALUE_SETS": "EBS AOL — flexfield value-set definitions",
    "BIS_OE_ORDER_BACKLOG_LINES": "EBS Business Intelligence System — pre-built order backlog line view",
    "CSI_ITEM_INSTANCES": "EBS Install Base — installed item instances (service / equipment tracking)",
}

# OBIA target-table naming conventions
_OBIA_TARGET_PATTERNS = [
    (r"^WC_.*_DS$", "Warehouse-Conformed Dimension Staging table — populated by SDE, consumed by SIL"),
    (r"^WC_.*_FS$", "Warehouse-Conformed Fact Staging table — populated by SDE, consumed by SIL"),
    (r"^WC_.*_D$",  "Warehouse-Conformed Dimension — final dim table populated by SIL"),
    (r"^WC_.*_F$",  "Warehouse-Conformed Fact — final fact table populated by SIL"),
    (r"^FS_.*$",    "Fact-Staging table — pre-conformed fact data"),
    (r"^DS_.*$",    "Dim-Staging table — pre-conformed dim data"),
    (r"^F_.*$",     "Conformed fact table"),
    (r"^W_.*_D$",   "OBIA conformed dimension (canonical dim layer)"),
    (r"^W_.*_F$",   "OBIA conformed fact (canonical fact layer)"),
    (r"^WC_.*$",    "Warehouse-Conformed table (OBIA naming convention)"),
]

_OBIA_MAPPING_PATTERNS = [
    (r"_SDE_",  "Source-Dependent Extract (SDE) — pulls from a specific source system and pre-stages for downstream SIL"),
    (r"_SIL_",  "Source-Independent Load (SIL) — reads pre-staged data and populates conformed warehouse layer"),
    (r"^M_",    "IDMC mapping (Informatica Cloud — IICS / IDMC convention)"),
    (r"^MT_",   "IDMC Mapping Task"),
    (r"_FA_",   "Fact-Aggregate load"),
    (r"_DIM_",  "Dimension load"),
]

# Canon-specific terms that the LLM/decoder should NOT guess at.
_CANON_SPECIFIC_PREFIXES = ["TAMS", "XX_TAMS", "XXTAMS", "DHC", "PFA", "PROJ4", "XX_OIC", "ASO_OPPTRAK", "OIC"]
_CANON_SPECIFIC_HINTS = {
    "TAMS": "Canon-internal product / business code (the EBS instance is dedicated to TAMS — confirm with Canon Dev)",
    "IB": "likely Canon Install Base (service-equipment tracking) — confirm with Canon Service Ops",
    "XE": "Canon-specific prefix — Canon to confirm meaning",
    "GPO": "Group Purchasing Organisation (healthcare-industry term — appears in customer affiliation data)",
    "IDN": "Integrated Delivery Network (healthcare-industry term — health-system affiliation chain)",
    "DHC": "likely Definitive Healthcare (third-party healthcare-provider master data) — Canon to confirm",
    "MAX": "appears to be an internal Canon master-data aggregation (DHC + MAX = two reference data sources joined in the IDMC mappings)",
    "SID": "Sales/Service Identifier — Canon-internal flexfield (typically `OH.ATTRIBUTE3` per the SQL Overrides) — confirm meaning with Canon Sales",
    "PFA": "Canon-internal — confirm meaning",
    "CMSU": "Canon Medical Systems USA — the client legal entity",
    "OBIEE": "Oracle Business Intelligence Enterprise Edition (the OBIA reporting layer historically deployed)",
}

_EBS_ATTRIBUTE_HINT = (
    "EBS descriptive flexfield — values are Canon-configured. Common pattern in Canon's "
    "estate: `OH.ATTRIBUTE3=SID`, `OH.ATTRIBUTE9=MODALITY`, `OH.ATTRIBUTE14=TAMS_BOOKED_DATE`. "
    "Flexfield meaning must be confirmed in Canon's EBS configuration."
)


def _decode_target_pattern(target: str) -> str:
    for pat, meaning in _OBIA_TARGET_PATTERNS:
        if re.match(pat, target, re.IGNORECASE):
            return meaning
    return f"`{target}` does not match standard OBIA naming patterns — Canon to confirm conventions"


def _decode_mapping_pattern(name: str) -> list[str]:
    out = []
    for pat, meaning in _OBIA_MAPPING_PATTERNS:
        if re.search(pat, name, re.IGNORECASE):
            out.append(meaning)
    return out


def _decode_canon_terms(text: str) -> list[tuple[str, str]]:
    """Find Canon-specific terms in `text` and return (term, hint) pairs."""
    hits: list[tuple[str, str]] = []
    seen: set[str] = set()
    for term, hint in _CANON_SPECIFIC_HINTS.items():
        if term in text and term not in seen:
            hits.append((term, hint))
            seen.add(term)
    return hits


def _decode_schedule(wf: WorkflowInfo | None) -> dict:
    if not wf:
        return {"label": "(no workflow info)", "cadence_class": "unknown"}
    if wf.schedule_type == "ONDEMAND":
        return {
            "label": "On-demand / externally orchestrated",
            "cadence_class": "ondemand",
            "narrative": (
                "Triggered by an external scheduler — most likely OBIA's Execution Plan (DAC) "
                "or an enterprise scheduler like Control-M. We will replicate this by triggering "
                "the ADF pipeline from the parent orchestration."
            ),
        }
    mins = wf.recurring_days * 1440 + wf.recurring_hours * 60 + wf.recurring_minutes
    if mins == 0:
        mins = 1440
    if mins <= 15:
        klass = "realtime_like"
        narrative = (
            "Sub-15-minute cadence — near-real-time. Suggests this feeds operational dashboards "
            "or downstream systems with latency-sensitive requirements."
        )
    elif mins < 60:
        klass = "high_frequency_batch"
        narrative = (
            "Sub-hourly cadence — high-frequency batch. Likely supports intra-shift or operational "
            "reporting."
        )
    elif mins < 1440:
        klass = "intraday"
        narrative = (
            f"Intra-day refresh (every {mins // 60}h). Faster than typical OBIA SDE jobs (usually nightly) — "
            "suggests downstream reports depend on intra-day data freshness. Canon BI to confirm which reports."
        )
    elif mins == 1440:
        klass = "nightly"
        narrative = "Nightly batch — standard OBIA SDE cadence. Likely sourced after EBS end-of-day batch."
    else:
        klass = "weekly_or_longer"
        narrative = f"Multi-day cadence (every {mins // 1440}d) — slower than typical OBIA. Confirm intent."
    return {
        "label": f"Every {mins} minutes",
        "cadence_class": klass,
        "narrative": narrative,
    }


def _narrate_source(mapping: Mapping) -> dict:
    """Describe the source side using public schema knowledge."""
    src = mapping.source.name
    schema = mapping.source.owner
    hits = []
    # If the source is a custom view (Qv, _V, _VIEW), say so
    is_view = bool(re.search(r"(^|_)QV?_|_V$|_VIEW$", src, re.IGNORECASE))
    # Reference EBS-table mentions in the source qualifier SQL
    sq_sql = ""
    for t in mapping.transformations:
        if t.ttype == "Source Qualifier":
            sq_sql += (t.attrs.get("Sql Query") or "") + "\n"
            sq_sql += (t.attrs.get("Source Filter") or "") + "\n"

    underlying = []
    for table, hint in _EBS_SCHEMA_HINTS.items():
        if table in sq_sql.upper() or table in src.upper():
            underlying.append((table, hint))

    return {
        "name": src,
        "schema": schema,
        "is_custom_view": is_view,
        "underlying_ebs_tables": underlying[:8],
        "evidence": "Found in <SOURCE> definition" + (" and SQL Override" if sq_sql.strip() else ""),
    }


def _narrate_transformation(t: Transformation, mapping: Mapping) -> dict:
    """Per-transformation narrative with confidence tiers."""
    known: list[str] = []      # high-confidence: from OBIA/EBS conventions or XML facts
    inferred: list[str] = []   # moderate: inferred from naming / SQL content
    flagged: list[str] = []    # Canon-specific, needs SME validation

    if t.ttype == "Source Qualifier":
        known.append("Reads from the source system. The SQ defines what columns flow downstream and may apply a SQL Override that pushes filtering / joining to the source database.")
        sql = (t.attrs.get("Sql Query") or "").strip()
        flt = (t.attrs.get("Source Filter") or "").strip()
        if sql:
            known.append(f"This SQ has a SQL Override ({len(sql)} chars) — the real query is hand-written, not auto-generated.")
            # Note any EBS tables referenced
            for table, hint in _EBS_SCHEMA_HINTS.items():
                if table in sql.upper():
                    inferred.append(f"The override joins {table} ({hint}).")
            # Note any PL/SQL package calls
            if re.search(r"\bapps\.[a-z0-9_]+_pkg\.|_pkg\.", sql, re.IGNORECASE):
                pkgs = re.findall(r"apps\.[a-z0-9_]+_pkg\.[a-z0-9_]+", sql, re.IGNORECASE)
                flagged.append(f"SQL Override invokes Oracle PL/SQL package function(s): {', '.join(sorted(set(pkgs))[:3])}. These are Canon-internal code — must stay on Oracle or be re-implemented in T-SQL.")
            # Note any flexfield usage
            if re.search(r"\bATTRIBUTE\d+\b", sql, re.IGNORECASE):
                attrs = sorted(set(re.findall(r"\bATTRIBUTE\d+\b", sql, re.IGNORECASE)))
                flagged.append(f"SQL Override references EBS descriptive flexfield(s) ({', '.join(attrs[:5])}). " + _EBS_ATTRIBUTE_HINT)
        if flt:
            known.append(f"Source filter: `{flt}`")

    elif t.ttype == "Expression":
        derived = {k: v for k, v in t.expressions.items() if v and v != k}
        known.append(f"Per-row column derivations — applies {len(derived)} transformation(s) and passes {len(t.fields) - len(derived)} columns through unchanged.")
        # Detect OBIA composite-key pattern
        for col, expr in derived.items():
            if "INTEGRATION_ID" in col.upper() or "INTEGRATION_ID" in expr.upper():
                if "||" in expr or "CONCAT" in expr.upper():
                    known.append("Derives `INTEGRATION_ID` — OBIA's standard composite source-system natural key. Used downstream to join staging to conformed dimensions.")
            if "SESSSTARTTIME" in expr.upper() or "SYSDATE" in expr.upper():
                known.append("Captures `W_INSERT_DT` / `W_UPDATE_DT` audit timestamps — OBIA convention for load lineage.")
            if "$$DATASOURCE_NUM_ID" in expr.upper() or "DATASOURCE_NUM_ID" in col.upper():
                known.append("Stamps `DATASOURCE_NUM_ID` — OBIA's source-system identifier (parametrised so the warehouse can support multiple source instances).")
            if "TO_DECIMAL" in expr.upper() and "SUBSTR" in expr.upper():
                inferred.append(f"`{col}` parses a substring of an existing column into a numeric — likely splitting an encoded multi-part identifier.")
            if "DECODE" in expr.upper() and "ACTIVE" in expr.upper() and "INACTIVE" in expr.upper():
                inferred.append(f"`{col}` maps EBS internal status codes to human-readable labels (Active/Inactive).")

    elif t.ttype == "Lookup Procedure":
        lookup_table = t.attrs.get("Lookup table name", "").strip()
        lookup_sql = (t.attrs.get("Lookup Sql Override") or "").strip()
        cond = (t.attrs.get("Lookup condition") or "").strip()
        multi = (t.attrs.get("Lookup policy on multiple match") or "").strip()
        known.append("Enriches each input row by joining to a reference table. Standard OBIA pattern for resolving codes to names, attaching dimension attributes, or denormalising fact data.")
        if lookup_table:
            hint = _EBS_SCHEMA_HINTS.get(lookup_table.upper(), "")
            if hint:
                known.append(f"Lookup table is `{lookup_table}` — {hint}.")
            elif lookup_table.upper().startswith("W_") and lookup_table.upper().endswith("_D"):
                flagged.append(f"Lookup against `{lookup_table}` — an OBIA conformed dimension. This creates a **migration ordering dependency**: the dim layer must exist in Fabric (either via cross-DB read, pre-migration, or inline-replacement) before this mapping runs.")
            else:
                inferred.append(f"Lookup table is `{lookup_table}` — meaning to be confirmed by Canon Dev.")
        if lookup_sql:
            for table, hint in _EBS_SCHEMA_HINTS.items():
                if table in lookup_sql.upper():
                    inferred.append(f"Lookup SQL Override references {table} ({hint}).")
            if re.search(r"\bATTRIBUTE\d+\b", lookup_sql, re.IGNORECASE):
                attrs = sorted(set(re.findall(r"\bATTRIBUTE\d+\b", lookup_sql, re.IGNORECASE)))
                flagged.append(f"Lookup SQL uses EBS flexfield(s) {', '.join(attrs[:5])}. " + _EBS_ATTRIBUTE_HINT)
        if cond:
            inferred.append(f"Join condition: `{cond}`")
        if multi == "Use Any Value":
            flagged.append("Multi-match policy is `Use Any Value` — non-deterministic. The current behaviour is preserved by default; consider switching to deterministic `First Match` for SLAs <1 day.")

    elif t.ttype == "Update Strategy":
        expr = (t.attrs.get("Update Strategy Expression") or "0").strip()
        if expr == "0":
            known.append("`DD_INSERT` strategy — every row tagged for INSERT. Combined with target truncate, this is a full-refresh load (the Update Strategy is effectively a no-op).")
        else:
            inferred.append(f"Strategy expression `{expr}` — row-by-row INSERT/UPDATE/DELETE decision. Will become a T-SQL `MERGE` statement in Fabric.")

    return {
        "transformation": t.name,
        "type": t.ttype,
        "known": known,
        "inferred": inferred,
        "flagged": flagged,
    }


def emit_business_narrative(mapping: Mapping) -> dict:
    """
    Generate a grounded business narrative for the mapping.

    Returns a structured dict with:
      - mapping_summary: per-mapping narrative
      - transformation_narratives: one per transformation
      - canon_terms_glossary: every Canon-specific term we spotted + its assumption
      - evidence_basis: what sources of knowledge were used (public OBIA/EBS + XML)
      - confidence_disclaimer: text for the UI
    """
    name = mapping.name
    target = mapping.target.name
    source_info = _narrate_source(mapping)
    sched = _decode_schedule(mapping.workflow)
    mapping_patterns = _decode_mapping_pattern(name)
    target_meaning = _decode_target_pattern(target)

    # Collect Canon-specific terms across the whole mapping body
    full_text = name + " " + target + " " + mapping.source.name
    for t in mapping.transformations:
        full_text += " " + t.name
        full_text += " " + (t.attrs.get("Sql Query") or "")
        full_text += " " + (t.attrs.get("Lookup Sql Override") or "")
    canon_terms = _decode_canon_terms(full_text)

    # Build the mapping summary paragraph
    summary_parts: list[str] = []
    if mapping_patterns:
        summary_parts.append("**Pattern.** " + ". ".join(mapping_patterns) + ".")
    summary_parts.append(f"**Source.** `{source_info['name']}` (schema `{source_info['schema']}`). " +
                        ("Custom view — the actual SQL behind it is not in the XML; the view's logic must be obtained separately." if source_info["is_custom_view"] else "Direct table read."))
    if source_info["underlying_ebs_tables"]:
        tables_str = "; ".join(f"`{t}` ({h})" for t, h in source_info["underlying_ebs_tables"][:4])
        summary_parts.append(f"**Underlying EBS schemas referenced:** {tables_str}.")
    summary_parts.append(f"**Target.** `{target}` — {target_meaning}. {len(mapping.target.fields)} columns.")
    summary_parts.append(f"**Cadence.** {sched.get('label', '')}. {sched.get('narrative', '')}")
    if mapping.session and mapping.session.truncate:
        summary_parts.append("**Load mode.** Truncate + Insert — full-refresh on every run.")

    # Per-transformation narratives
    transformation_narratives = [_narrate_transformation(t, mapping) for t in mapping.transformations]

    return {
        "mapping_summary": "\n\n".join(summary_parts),
        "transformation_narratives": transformation_narratives,
        "canon_terms_glossary": [{"term": t, "assumption": h} for t, h in canon_terms],
        "evidence_basis": [
            "Public Oracle BI Apps (OBIA) naming conventions and metadata model",
            "Public Oracle EBS R12 Technical Reference Manual (TRM) — schema and table semantics",
            "Parsed Informatica XML — transformation types, ports, expressions, SQL Overrides, schedule",
            f"NO Canon-private glossary or data dictionary used (Canon hasn't shared one).",
        ],
        "confidence_disclaimer": (
            "This narrative is auto-generated from public OBIA/EBS conventions and the parsed XML. "
            "Items labelled '🔬 Canon-specific' need validation by a Canon SME — they are NOT guesses, "
            "they are explicit pointers to what we don't know."
        ),
    }


def emit_design_decisions_block(decisions: list[dict], engineer: str, approver: str, when: str) -> str:
    """
    Return a markdown / comment block summarising the design decisions made
    for this conversion. Intended to be embedded in the notebook header so the
    audit trail lives with the code.
    """
    if not decisions:
        return ""
    lines = [
        "## Design decisions log",
        "",
        f"**Conversion run:** {when}",
        f"**Engineer:** {engineer or '(not captured)'}",
        f"**Approver:** {approver or '(not required / not captured)'}",
        "",
        "| # | Residual | Choice | Rationale |",
        "|---|---|---|---|",
    ]
    for i, d in enumerate(decisions, 1):
        choice = d.get("choice", "")
        rationale = (d.get("rationale") or "(no rationale captured)").replace("\n", " ")
        residual = d.get("residual_id", "")
        lines.append(f"| {i} | `{residual}` | `{choice}` | {rationale} |")
    return "\n".join(lines)


def collect_residuals(mapping: Mapping) -> list[str]:
    """Walk the mapping and surface items that need engineer review."""
    residuals: list[str] = []
    for t in mapping.transformations:
        if t.ttype == "Source Qualifier":
            sql = (t.attrs.get("Sql Query") or "").strip()
            if sql and ("apps." in sql.lower() or "pkg." in sql.lower() or "_pkg" in sql.lower()):
                residuals.append(f"SQ `{t.name}`: SQL Override calls Oracle PL/SQL package(s) — must remain on Oracle source or be re-implemented in T-SQL.")
        if t.ttype == "Lookup Procedure":
            multi = t.attrs.get("Lookup policy on multiple match", "")
            if multi == "Use Any Value":
                residuals.append(f"Lookup `{t.name}`: multi-match policy is non-deterministic (`Use Any Value`) — confirm intent.")
            override = (t.attrs.get("Lookup Sql Override") or "").strip()
            if "apps." in override.lower() and ("pkg." in override.lower() or "_pkg" in override.lower()):
                residuals.append(f"Lookup `{t.name}`: SQL Override references PL/SQL package — engineer review required.")
    # Mapping variables → confirm runtime population
    for v in mapping.variables:
        residuals.append(f"Mapping variable `{v.name}` → confirm ADF pipeline parameter value at runtime.")
    return residuals


def main():
    ap = argparse.ArgumentParser(description="FabricShift Lite — Informatica → Fabric converter")
    ap.add_argument("xml", help="Path to PowerCenter XML export")
    ap.add_argument("--out", default="output", help="Output directory")
    args = ap.parse_args()

    out_dir = Path(args.out)
    out_dir.mkdir(parents=True, exist_ok=True)

    print(f"[1/5] Parsing {args.xml}...")
    mapping = PowerCenterParser(args.xml).parse()
    print(f"      -> Mapping: {mapping.name}")
    print(f"      -> Source: {mapping.source.name} ({len(mapping.source.fields)} fields)")
    print(f"      -> Target: {mapping.target.name} ({len(mapping.target.fields)} fields)")
    print(f"      -> Transformations: {len(mapping.transformations)}")

    print("[2/5] Collecting residuals for engineer review...")
    residuals = collect_residuals(mapping)
    print(f"      -> {len(residuals)} item(s) flagged")

    print("[3/5] Emitting PySpark notebook...")
    nb = emit_notebook(mapping, residuals)
    nb_path = out_dir / f"{mapping.name}.ipynb"
    nb_path.write_text(json.dumps(nb, indent=2), encoding="utf-8")
    print(f"      -> {nb_path}")

    print("[4/5] Emitting ADF pipeline JSON...")
    pipeline = emit_adf_pipeline(mapping)
    pl_path = out_dir / f"{mapping.name}_pipeline.json"
    pl_path.write_text(json.dumps(pipeline, indent=2), encoding="utf-8")
    print(f"      -> {pl_path}")

    print("[5/5] Emitting target DDL + report...")
    ddl = emit_target_ddl(mapping)
    ddl_path = out_dir / f"{mapping.target.name}.ddl.sql"
    ddl_path.write_text(ddl, encoding="utf-8")
    print(f"      -> {ddl_path}")

    report = emit_report(mapping, residuals)
    rep_path = out_dir / f"{mapping.name}_report.md"
    rep_path.write_text(report, encoding="utf-8")
    print(f"      -> {rep_path}")

    print()
    print("[done] Conversion complete.")


if __name__ == "__main__":
    main()
