import concurrent.futures, logging
from pydantic import ValidationError
from backend.schemas import (IntentSchema, SystemDesignSchema,
    UISchema, APISchema, DBSchema, AuthSchema, AllSchemas)
from backend.pipeline.llm import call_llm

logger = logging.getLogger(__name__)

UI_SYS = "You generate UI schemas for web apps. Every component needs type, id, roles."
API_SYS = "You generate REST API schemas. No duplicate method+path. All roles must be listed."
DB_SYS = "You generate relational DB schemas. Every table MUST have a primary key column."
AUTH_SYS = "You generate auth/permission configs. All roles used in rules must be in roles list."

UI_USER = """Generate UI schema for:
INTENT: {intent}
DESIGN: {design}
Return: {{"pages":[{{"name":"Dashboard","route":"/dashboard","layout":"sidebar","roles":["admin","user"],"components":[{{"type":"DataTable","id":"contacts_table","data_source":"GET /api/contacts","fields":["name","email","status"],"roles":["admin","user"],"props":{{}}}}]}}]}}
Generate ALL pages."""

API_USER = """Generate REST API for:
INTENT: {intent}
DESIGN: {design}
Return: {{"endpoints":[{{"path":"/api/auth/login","method":"POST","roles":["guest"],"body":{{"email":"string","password":"string"}},"query_params":[],"response":{{"token":"string"}},"description":"Login user"}},{{"path":"/api/contacts","method":"GET","roles":["admin","user"],"body":null,"query_params":["page","limit"],"response":{{"data":"Contact[]","total":"number"}},"description":"List contacts"}}]}}
Generate CRUD endpoints for ALL entities."""

DB_USER = """Generate DB schema for:
INTENT: {intent}
DESIGN: {design}
Return: {{"tables":[{{"name":"users","columns":[{{"name":"id","type":"UUID","primary":true,"unique":true,"nullable":false}},{{"name":"email","type":"VARCHAR(255)","primary":false,"unique":true,"nullable":false}},{{"name":"role","type":"VARCHAR(50)","primary":false,"unique":false,"nullable":false,"default":"user"}},{{"name":"created_at","type":"TIMESTAMP","primary":false,"unique":false,"nullable":false,"default":"NOW()"}}],"indexes":["email"],"relations":[]}}]}}
Generate ALL tables needed."""

AUTH_USER = """Generate auth config for:
INTENT: {intent}
DESIGN: {design}
Return: {{"strategy":"JWT","token_expiry":"7d","roles":["admin","user","guest"],"rules":[{{"resource":"/api/contacts","method":"GET","roles":["admin","user"]}},{{"resource":"/api/analytics","method":"GET","roles":["admin"]}}],"premium_gating":[{{"feature":"payments","required_plan":"premium"}}]}}
Cover ALL endpoints."""

def generate_schemas(intent: IntentSchema, design: SystemDesignSchema) -> AllSchemas:
    logger.info("[Stage 3] Generating schemas in parallel...")
    i = intent.model_dump_json(indent=2)
    d = design.model_dump_json(indent=2)

    with concurrent.futures.ThreadPoolExecutor(max_workers=4) as executor:
        ui_future   = executor.submit(_gen_ui,   i, d)
        api_future  = executor.submit(_gen_api,  i, d)
        db_future   = executor.submit(_gen_db,   i, d)
        auth_future = executor.submit(_gen_auth, i, d)

        ui   = ui_future.result()
        api  = api_future.result()
        db   = db_future.result()
        auth = auth_future.result()

    logger.info(f"[Stage 3] Done: {len(ui.pages)} pages | {len(api.endpoints)} endpoints | {len(db.tables)} tables")
    return AllSchemas(ui=ui, api=api, db=db, auth=auth)

def _gen_ui(i, d):
    raw = call_llm(UI_SYS, UI_USER.format(intent=i, design=d))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected UI response to be a dictionary, got {type(raw).__name__}")
    try: return UISchema(**raw)
    except:
        for page in raw.get("pages",[]):
            page.setdefault("components",[])
            for c in page["components"]:
                c.setdefault("id", c.get("type","comp")+"_1")
                c.setdefault("roles",["user"])
        return UISchema(**raw)

def _gen_api(i, d):
    raw = call_llm(API_SYS, API_USER.format(intent=i, design=d))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected API response to be a dictionary, got {type(raw).__name__}")
    try: return APISchema(**raw)
    except:
        seen, cleaned = set(), []
        for ep in raw.get("endpoints",[]):
            key = f"{ep.get('method')} {ep.get('path')}"
            if key not in seen:
                seen.add(key)
                ep.setdefault("roles",["user"])
                ep.setdefault("response",{})
                cleaned.append(ep)
        raw["endpoints"] = cleaned
        return APISchema(**raw)

def _gen_db(i, d):
    raw = call_llm(DB_SYS, DB_USER.format(intent=i, design=d))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected DB response to be a dictionary, got {type(raw).__name__}")
    try: return DBSchema(**raw)
    except:
        for t in raw.get("tables",[]):
            if not any(c.get("primary") for c in t.get("columns",[])):
                if t["columns"]: t["columns"][0]["primary"] = True
            t.setdefault("indexes",[])
            t.setdefault("relations",[])
        return DBSchema(**raw)

def _gen_auth(i, d):
    raw = call_llm(AUTH_SYS, AUTH_USER.format(intent=i, design=d))
    if not isinstance(raw, dict):
        raise ValueError(f"Expected Auth response to be a dictionary, got {type(raw).__name__}")
    try: return AuthSchema(**raw)
    except:
        raw.setdefault("roles",["admin","user","guest"])
        raw.setdefault("rules",[])
        raw.setdefault("premium_gating",[])
        return AuthSchema(**raw)
