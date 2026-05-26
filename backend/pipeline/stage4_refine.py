import logging
from backend.schemas import AllSchemas, RefinedSchemas
from backend.pipeline.llm import call_llm

logger = logging.getLogger(__name__)

SYSTEM = """You are a cross-layer schema consistency enforcer.
Fix: UI components referencing missing API endpoints, API fields not in DB tables,
roles used but not declared, API endpoints without auth rules."""

USER = """Review and fix these schemas:
{schemas}

Return SAME structure with all issues fixed:
{{
  "ui": {{...fixed...}},
  "api": {{...fixed...}},
  "db": {{...fixed...}},
  "auth": {{...fixed...}},
  "changes_made": ["list every fix you made"]
}}"""

def refine_schemas(schemas: AllSchemas) -> RefinedSchemas:
    logger.info("[Stage 4] Running cross-layer refinement...")
    raw = call_llm(SYSTEM, USER.format(schemas=schemas.model_dump_json(indent=2)), temperature=0.1)
    try:
        refined = RefinedSchemas(**raw)
        logger.info(f"[Stage 4] Done — {len(refined.changes_made)} changes made")
        return refined
    except Exception as e:
        logger.warning(f"[Stage 4] Refinement failed, using originals: {e}")
        return RefinedSchemas(
            ui=schemas.ui,
            api=schemas.api,
            db=schemas.db,
            auth=schemas.auth,
            changes_made=["Refinement failed — using original schemas"]
        )