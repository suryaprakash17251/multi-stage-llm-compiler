import logging
from collections import defaultdict
from backend.schemas import RefinedSchemas, ValidationError as VError
from backend.pipeline.llm import call_llm

logger = logging.getLogger(__name__)

SYSTEM = """You are a schema repair engine.
Fix ONLY the listed errors. Do not change anything else.
Return the full corrected schema."""

USER = """Fix ONLY these errors:
{errors}

CURRENT SCHEMA:
{schema}

Return COMPLETE corrected schema:
{{
  "ui": {{...}}, "api": {{...}}, "db": {{...}}, "auth": {{...}},
  "changes_made": [...],
  "repair_log": ["Fixed: what you changed"]
}}"""

def repair_schemas(schemas: RefinedSchemas, errors: list[VError]) -> tuple[RefinedSchemas, list[str]]:
    if not errors: return schemas, []
    repair_log = []
    by_layer = defaultdict(list)
    for err in errors: by_layer[err.layer].append(err)
    current = schemas

    for layer, layer_errors in by_layer.items():
        # Try Python repair first (free + instant)
        result = _python_repair(current, layer, layer_errors)
        if result:
            current = result
            repair_log.append(f"Python repair: fixed {len(layer_errors)} {layer} error(s)")
            continue
        # Fall back to LLM repair
        for attempt in range(3):
            try:
                errors_text = "\n".join(f"- [{e.error_type}] {e.message}" for e in layer_errors)
                raw = call_llm(SYSTEM, USER.format(
                    errors=errors_text, schema=current.model_dump_json(indent=2)
                ), temperature=0.1)
                current = RefinedSchemas(**raw)
                repair_log.extend(raw.get("repair_log", [f"LLM fixed {layer}"]))
                break
            except Exception as e:
                logger.warning(f"LLM repair attempt {attempt+1} failed: {e}")
    return current, repair_log

def _python_repair(schemas, layer, errors):
    try:
        data = schemas.model_dump()
        if layer == "AUTH":
            for e in errors:
                if e.error_type == "UNDECLARED_ROLE":
                    role = e.context.get("role")
                    if role and role not in data["auth"]["roles"]:
                        data["auth"]["roles"].append(role)
            return RefinedSchemas(**data)
        if layer == "API→AUTH":
            for e in errors:
                if e.error_type == "MISSING_AUTH_RULE":
                    key = e.context.get("endpoint","")
                    roles = e.context.get("endpoint_roles",["user"])
                    if " " in key:
                        method, resource = key.split(" ",1)
                        data["auth"]["rules"].append({"resource":resource,"method":method,"roles":roles})
            return RefinedSchemas(**data)
        if layer == "DB":
            for e in errors:
                if e.error_type == "MISSING_PRIMARY_KEY":
                    for t in data["db"]["tables"]:
                        if t["name"] == e.context.get("table") and t["columns"]:
                            t["columns"][0]["primary"] = True
                elif e.error_type == "INVALID_FOREIGN_KEY":
                    for t in data["db"]["tables"]:
                        if t["name"] == e.context.get("table"):
                            for c in t["columns"]:
                                if c["name"] == e.context.get("column"):
                                    c["foreign_key"] = None
            return RefinedSchemas(**data)
        return None
    except Exception as e:
        logger.warning(f"Python repair failed: {e}")
        return None
