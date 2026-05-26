import logging
from backend.schemas import RefinedSchemas, ValidationError as VError

logger = logging.getLogger(__name__)

def validate_schemas(schemas: RefinedSchemas) -> list[VError]:
    errors = []
    errors += _check_ui_api(schemas)
    errors += _check_api_db(schemas)
    errors += _check_roles(schemas)
    errors += _check_auth_coverage(schemas)
    errors += _check_db_integrity(schemas)
    if errors:
        for e in errors: logger.warning(f"  [{e.error_type}] {e.message}")
    else:
        logger.info("[Stage 5] All checks passed")
    return errors

def _check_ui_api(s):
    errors, api_keys = [], set()
    for ep in s.api.endpoints:
        api_keys.add(f"{ep.method} {ep.path}")
    for page in s.ui.pages:
        for comp in page.components:
            if comp.data_source:
                parts = comp.data_source.strip().split(" ", 1)
                if len(parts) == 2:
                    key = f"{parts[0].upper()} {parts[1]}"
                    if key not in api_keys:
                        errors.append(VError(
                            error_type="MISSING_ENDPOINT", layer="UI→API",
                            message=f'Component "{comp.id}" uses "{comp.data_source}" — no matching API endpoint',
                            context={"component_id": comp.id, "data_source": comp.data_source}
                        ))
    return errors

def _check_api_db(s):
    errors, all_cols = [], set()
    for table in s.db.tables:
        for col in table.columns: all_cols.add(col.name)
    for ep in s.api.endpoints:
        for field in (ep.body or {}).keys():
            if field not in ("id","created_at","updated_at","token","password") and field not in all_cols:
                errors.append(VError(
                    error_type="FIELD_MISMATCH", layer="API→DB",
                    message=f'API "{ep.method} {ep.path}" uses field "{field}" not in any DB table',
                    context={"endpoint": f"{ep.method} {ep.path}", "field": field}
                ))
    return errors

def _check_roles(s):
    errors, declared, seen = [], set(s.auth.roles), set()
    refs = []
    for page in s.ui.pages:
        for r in page.roles: refs.append(("UI page", page.name, r))
        for comp in page.components:
            for r in comp.roles: refs.append(("UI component", comp.id, r))
    for ep in s.api.endpoints:
        for r in ep.roles: refs.append(("API", f"{ep.method} {ep.path}", r))
    for src_type, src_name, role in refs:
        if role not in declared and role not in seen:
            seen.add(role)
            errors.append(VError(
                error_type="UNDECLARED_ROLE", layer="AUTH",
                message=f'Role "{role}" used in {src_type} "{src_name}" but not in auth.roles',
                context={"role": role}
            ))
    return errors

def _check_auth_coverage(s):
    errors, covered = [], set()
    for rule in s.auth.rules: covered.add(f"{rule.method} {rule.resource}")
    for ep in s.api.endpoints:
        key = f"{ep.method} {ep.path}"
        if key not in covered:
            errors.append(VError(
                error_type="MISSING_AUTH_RULE", layer="API→AUTH",
                message=f'Endpoint "{key}" has no auth rule',
                context={"endpoint": key, "endpoint_roles": ep.roles}
            ))
    return errors

def _check_db_integrity(s):
    errors, table_names = [], {t.name for t in s.db.tables}
    for table in s.db.tables:
        if not any(c.primary for c in table.columns):
            errors.append(VError(
                error_type="MISSING_PRIMARY_KEY", layer="DB",
                message=f'Table "{table.name}" has no primary key',
                context={"table": table.name}
            ))
        for col in table.columns:
            if col.foreign_key:
                ref = col.foreign_key.split(".")[0]
                if ref not in table_names:
                    errors.append(VError(
                        error_type="INVALID_FOREIGN_KEY", layer="DB",
                        message=f'"{table.name}.{col.name}" FK "{col.foreign_key}" references missing table',
                        context={"table": table.name, "column": col.name}
                    ))
    return errors