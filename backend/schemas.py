from __future__ import annotations
from typing import Any, Optional
from pydantic import BaseModel, Field, field_validator


class IntentSchema(BaseModel):
    app_name: str = Field(..., min_length=1)
    app_type: str
    entities: list[str] = Field(..., min_length=1)
    features: list[str] = Field(..., min_length=1)
    roles: list[str] = Field(..., min_length=1)
    business_rules: list[str] = Field(default_factory=list)
    ambiguities: list[str] = Field(default_factory=list)
    assumptions: list[str] = Field(default_factory=list)


class PageDesign(BaseModel):
    name: str
    route: str
    components: list[str]
    roles: list[str]

class DataFlow(BaseModel):
    from_component: str = Field(..., alias="from")
    to_component: str = Field(..., alias="to")
    action: str
    model_config = {"populate_by_name": True}

class SystemDesignSchema(BaseModel):
    pages: list[PageDesign]
    data_flows: list[DataFlow] = Field(default_factory=list)
    role_permissions: dict[str, list[str]]
    integrations: list[str] = Field(default_factory=list)
    navigation: list[dict[str, Any]] = Field(default_factory=list)


class UIComponent(BaseModel):
    type: str
    id: str
    data_source: Optional[str] = None
    fields: list[str] = Field(default_factory=list)
    roles: list[str] = Field(default_factory=list)
    props: dict[str, Any] = Field(default_factory=dict)

class UIPage(BaseModel):
    name: str
    route: str
    layout: str = "default"
    components: list[UIComponent]
    roles: list[str] = Field(default_factory=list)

class UISchema(BaseModel):
    pages: list[UIPage]


class APIEndpoint(BaseModel):
    path: str
    method: str
    roles: list[str]
    body: Optional[dict[str, str]] = None
    query_params: list[str] = Field(default_factory=list)
    response: dict[str, Any] = Field(default_factory=dict)
    description: str = ""

class APISchema(BaseModel):
    endpoints: list[APIEndpoint]


class DBColumn(BaseModel):
    name: str
    type: str
    primary: bool = False
    unique: bool = False
    nullable: bool = True
    default: Optional[str] = None
    foreign_key: Optional[str] = None

class DBTable(BaseModel):
    name: str
    columns: list[DBColumn]
    indexes: list[str] = Field(default_factory=list)
    relations: list[Any] = Field(default_factory=list)

class DBSchema(BaseModel):
    tables: list[DBTable]


class AuthRule(BaseModel):
    resource: str
    method: str
    roles: list[str]

class PremiumGate(BaseModel):
    feature: str
    required_plan: str

class AuthSchema(BaseModel):
    strategy: str = "JWT"
    token_expiry: str = "7d"
    roles: list[str]
    rules: list[AuthRule]
    premium_gating: list[PremiumGate] = Field(default_factory=list)


class AllSchemas(BaseModel):
    ui: UISchema
    api: APISchema
    db: DBSchema
    auth: AuthSchema

class RefinedSchemas(BaseModel):
    ui: UISchema
    api: APISchema
    db: DBSchema
    auth: AuthSchema
    changes_made: list[str] = Field(default_factory=list)

class ValidationError(BaseModel):
    error_type: str
    layer: str
    message: str
    context: dict[str, Any] = Field(default_factory=dict)

class RuntimeOutput(BaseModel):
    is_executable: bool
    express_routes: Optional[str] = None
    sql_migration: Optional[str] = None
    react_pages: Optional[str] = None
    package_requirements: list[str] = Field(default_factory=list)
    execution_notes: list[str] = Field(default_factory=list)
    error: Optional[str] = None

class PipelineMetrics(BaseModel):
    total_ms: int
    retries: int
    stage_timings: dict[str, int] = Field(default_factory=dict)
    validation_errors_found: int = 0
    validation_errors_fixed: int = 0
    cost_estimate_usd: float = 0.0

class PipelineResult(BaseModel):
    intent: IntentSchema
    design: SystemDesignSchema
    schemas: RefinedSchemas
    validation_errors: list[ValidationError] = Field(default_factory=list)
    execution: RuntimeOutput
    metrics: PipelineMetrics
    repair_log: list[str] = Field(default_factory=list)
