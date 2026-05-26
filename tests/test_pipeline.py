# tests/test_pipeline.py
import pytest
from backend.schemas import (RefinedSchemas, UISchema, APISchema, DBSchema, AuthSchema,
                             UIPage, APIEndpoint, DBTable, DBColumn, ValidationError as VError)
from backend.pipeline.repair import repair_schemas
from backend.runtime.executor import execute_runtime

def test_python_auto_repair_missing_primary_key():
    # Schema has a missing primary key error
    schemas = RefinedSchemas(
        ui=UISchema(pages=[]),
        api=APISchema(endpoints=[]),
        db=DBSchema(tables=[
            DBTable(name="contacts", columns=[
                DBColumn(name="email", type="VARCHAR(255)", primary=False)
            ])
        ]),
        auth=AuthSchema(roles=["user"], rules=[]),
        changes_made=[]
    )
    
    errors = [
        VError(error_type="MISSING_PRIMARY_KEY", layer="DB", message="Table 'contacts' has no PK", context={"table": "contacts"})
    ]
    
    repaired, logs = repair_schemas(schemas, errors)
    assert repaired.db.tables[0].columns[0].primary is True
    assert len(logs) > 0

def test_executor_compilation_check():
    # Verify that the executor successfully generates code and passes Python compiler checks
    schemas = RefinedSchemas(
        ui=UISchema(pages=[
            UIPage(name="Home", route="/", components=[], roles=["user"])
        ]),
        api=APISchema(endpoints=[
            APIEndpoint(path="/api/hello", method="GET", roles=["user"], description="Hello API")
        ]),
        db=DBSchema(tables=[
            DBTable(name="users", columns=[
                DBColumn(name="id", type="UUID", primary=True),
                DBColumn(name="email", type="VARCHAR(255)")
            ])
        ]),
        auth=AuthSchema(roles=["user"], rules=[]),
        changes_made=[]
    )
    
    output = execute_runtime(schemas)
    assert output.is_executable is True
    assert output.error is None
    assert "@router.get('/api/hello')" in output.express_routes
    assert "CREATE TABLE IF NOT EXISTS users" in output.sql_migration
