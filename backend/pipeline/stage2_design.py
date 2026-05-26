import logging
from pydantic import ValidationError
from backend.schemas import IntentSchema, SystemDesignSchema
from backend.pipeline.llm import call_llm

logger = logging.getLogger(__name__)

SYSTEM = """You are a software architect. Convert structured intent into app architecture.
Every role must appear in role_permissions. Every page must list which roles can access it."""

USER = """Design the system for:
{intent}

Return JSON:
{{
  "pages": [
    {{"name":"Login","route":"/login","components":["LoginForm"],"roles":["guest"]}},
    {{"name":"Dashboard","route":"/dashboard","components":["StatsCards","Table"],"roles":["admin","user"]}}
  ],
  "data_flows": [
    {{"from":"LoginForm","to":"AuthAPI","action":"POST /api/auth/login"}}
  ],
  "role_permissions": {{
    "admin": ["read:all","write:all","analytics"],
    "user":  ["read:own","write:own"],
    "guest": ["read:public"]
  }},
  "integrations": ["stripe","jwt"],
  "navigation": [
    {{"label":"Dashboard","route":"/dashboard","roles":["admin","user"]}}
  ]
}}
Generate ALL pages the app needs."""

def generate_system_design(intent: IntentSchema) -> SystemDesignSchema:
    logger.info("[Stage 2] Generating system design...")
    raw = call_llm(SYSTEM, USER.format(intent=intent.model_dump_json(indent=2)), temperature=0.2)
    if not isinstance(raw, dict):
        raise ValueError(f"Expected Design response to be a dictionary, got {type(raw).__name__}")
    try:
        return SystemDesignSchema(**raw)
    except ValidationError:
        raw.setdefault("role_permissions", {r: ["read:own"] for r in intent.roles})
        raw.setdefault("pages", [{"name":"Home","route":"/","components":[],"roles":intent.roles}])
        raw.setdefault("data_flows", [])
        return SystemDesignSchema(**raw)
