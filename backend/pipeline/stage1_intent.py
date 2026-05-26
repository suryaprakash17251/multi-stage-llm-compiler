import logging
from pydantic import ValidationError
from backend.schemas import IntentSchema
from backend.pipeline.llm import call_llm

logger = logging.getLogger(__name__)

SYSTEM = """You are a software requirements analyst.
Parse a natural language app description into structured intent.
If something is ambiguous, list it in ambiguities and add assumption."""

USER = """Parse this app:
"{prompt}"

Return JSON:
{{
  "app_name": "string",
  "app_type": "crm|ecommerce|saas|blog|dashboard|other",
  "entities": ["User","Contact"],
  "features": ["login","dashboard","payments"],
  "roles": ["admin","user","guest"],
  "business_rules": ["admins can see analytics","premium users can pay"],
  "ambiguities": ["unclear items"],
  "assumptions": ["assumptions made"]
}}"""

def extract_intent(prompt: str) -> IntentSchema:
    logger.info(f"[Stage 1] Extracting intent...")
    if len(prompt.strip()) < 10:
        return IntentSchema(
            app_name="GenericApp", app_type="other",
            entities=["User"], features=["login","dashboard"],
            roles=["admin","user"],
            assumptions=["Prompt was vague — applied defaults"]
        )
    raw = call_llm(SYSTEM, USER.format(prompt=prompt), temperature=0.1)
    if not isinstance(raw, dict):
        raise ValueError(f"Expected Intent response to be a dictionary, got {type(raw).__name__}")
    try:
        intent = IntentSchema(**raw)
        logger.info(f"[Stage 1] Done: {intent.app_name}")
        return intent
    except ValidationError:
        for f in ("entities","features","roles","business_rules","ambiguities","assumptions"):
            if isinstance(raw.get(f), str): raw[f] = [raw[f]]
            elif raw.get(f) is None:        raw[f] = []
        raw.setdefault("app_type", "other")
        return IntentSchema(**raw)