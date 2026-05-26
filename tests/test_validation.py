# tests/test_validation.py
import pytest
from backend.schemas import (RefinedSchemas, UISchema, APISchema, DBSchema,
                             AuthSchema, UIPage, UIComponent, APIEndpoint, DBTable, DBColumn, AuthRule)
from backend.pipeline.stage5_validate import validate_schemas

def test_validation_clean():
    # A completely clean and valid schema
    schemas = RefinedSchemas(
        ui=UISchema(pages=[
            UIPage(name="Dashboard", route="/dashboard", components=[
                UIComponent(type="Table", id="contacts_table", data_source="GET /api/contacts", roles=["admin", "user"])
            ], roles=["admin", "user"])
        ]),
        api=APISchema(endpoints=[
            APIEndpoint(path="/api/contacts", method="GET", roles=["admin", "user"], description="Get all contacts")
        ]),
        db=DBSchema(tables=[
            DBTable(name="contacts", columns=[
                DBColumn(name="id", type="UUID", primary=True),
                DBColumn(name="name", type="VARCHAR(255)")
            ])
        ]),
        auth=AuthSchema(roles=["admin", "user", "guest"], rules=[
            AuthRule(resource="/api/contacts", method="GET", roles=["admin", "user"])
        ]),
        changes_made=[]
    )
    errors = validate_schemas(schemas)
    assert len(errors) == 0, f"Expected no validation errors, got: {errors}"

def test_validation_missing_primary_key():
    # Table has no primary key
    schemas = RefinedSchemas(
        ui=UISchema(pages=[]),
        api=APISchema(endpoints=[]),
        db=DBSchema(tables=[
            DBTable(name="users", columns=[
                DBColumn(name="email", type="VARCHAR(255)", primary=False)
            ])
        ]),
        auth=AuthSchema(roles=["user"], rules=[]),
        changes_made=[]
    )
    errors = validate_schemas(schemas)
    assert any(e.error_type == "MISSING_PRIMARY_KEY" for e in errors)

def test_validation_undeclared_role():
    # Page uses "superadmin" but "superadmin" is not declared in auth.roles
    schemas = RefinedSchemas(
        ui=UISchema(pages=[
            UIPage(name="AdminPanel", route="/admin", components=[], roles=["superadmin"])
        ]),
        api=APISchema(endpoints=[]),
        db=DBSchema(tables=[]),
        auth=AuthSchema(roles=["admin", "user"], rules=[]),
        changes_made=[]
    )
    errors = validate_schemas(schemas)
    assert any(e.error_type == "UNDECLARED_ROLE" for e in errors)
