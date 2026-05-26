import logging
from backend.schemas import RefinedSchemas, RuntimeOutput

logger = logging.getLogger(__name__)

def execute_runtime(schemas: RefinedSchemas) -> RuntimeOutput:
    logger.info("[Runtime] Generating and verifying code...")
    try:
        fastapi = _gen_fastapi(schemas)
        sql     = _gen_sql(schemas)
        react   = _gen_react(schemas)
        
        # AST syntactic verification to guarantee code runs without syntax issues!
        try:
            compile(fastapi, "<generated_fastapi>", "exec")
            ast_ok = True
            ast_error = None
        except Exception as e:
            ast_ok = False
            ast_error = f"AST Syntax Validation Error: {e}"
            logger.error(ast_error)

        ok = ast_ok and "@router." in fastapi and "CREATE TABLE" in sql
        err_msg = ast_error if not ast_ok else (None if ok else "Missing router decorator or CREATE TABLE statement in outputs")
        
        logger.info(f"[Runtime] verification: executable={ok}, error={err_msg}")
        return RuntimeOutput(is_executable=ok, express_routes=fastapi,
            sql_migration=sql, react_pages=react,
            package_requirements=["fastapi","uvicorn","pydantic","python-jose","asyncpg"],
            execution_notes=["Run sql_migration on your DB","Set DATABASE_URL and JWT_SECRET in .env",
                             "Mount router in main.py"],
            error=err_msg)
    except Exception as e:
        return RuntimeOutput(is_executable=False, error=str(e))

def _gen_fastapi(s):
    lines = ["# AUTO-GENERATED FastAPI routes","from fastapi import APIRouter, Depends, HTTPException",
             "from pydantic import BaseModel","from typing import Optional","","router = APIRouter()",""]
    for table in s.db.tables:
        name = _pascal(table.name)
        lines.append(f"class {name}(BaseModel):")
        for col in table.columns:
            if col.primary: continue
            lines.append(f"    {col.name}: Optional[str] = None")
        lines.append("")
    for ep in s.api.endpoints:
        fn = f"{ep.method.lower()}_{ep.path.strip('/').replace('/','_').replace('{','').replace('}','')}"
        lines.append(f"@router.{ep.method.lower()}('{ep.path}')")
        lines.append(f"async def {fn}():")
        lines.append(f'    """  {ep.description}  """')
        lines.append( "    return {'success': True, 'data': []}")
        lines.append("")
    return "\n".join(lines)

def _gen_sql(s):
    lines = ["-- AUTO-GENERATED SQL Migration","BEGIN;","",
             'CREATE EXTENSION IF NOT EXISTS "uuid-ossp";',""]
    for table in s.db.tables:
        lines.append(f"CREATE TABLE IF NOT EXISTS {table.name} (")
        col_defs = []
        for col in table.columns:
            parts = [f"    {col.name}", col.type]
            if col.primary:  parts.append("PRIMARY KEY")
            if col.unique and not col.primary: parts.append("UNIQUE")
            if not col.nullable and not col.primary: parts.append("NOT NULL")
            if col.default: parts.append(f"DEFAULT {col.default}")
            col_defs.append(" ".join(parts))
        lines.append(",\n".join(col_defs))
        lines.append(");")
        for idx in table.indexes:
            lines.append(f"CREATE INDEX IF NOT EXISTS idx_{table.name}_{idx} ON {table.name}({idx});")
        lines.append("")
    lines.append("COMMIT;")
    return "\n".join(lines)

def _gen_react(s):
    lines = ["// AUTO-GENERATED React pages","import React, { useState, useEffect } from 'react';",""]
    for page in s.ui.pages:
        name = _pascal(page.name)
        lines.append(f"export function {name}() {{")
        lines.append("  const [data, setData] = useState({});")
        for comp in page.components:
            if comp.data_source:
                parts = comp.data_source.split(" ",1)
                path = parts[1] if len(parts)==2 else comp.data_source
                lines.append(f"  useEffect(() => {{ fetch('{path}').then(r=>r.json()).then(d=>setData(p=>({{...p,{comp.id}:d}}))); }}, []);")
        lines.append("  return (")
        lines.append(f"    <div className='page-{page.name.lower()}'>")
        lines.append(f"      <h1>{page.name}</h1>")
        for comp in page.components:
            lines.append(f"      <div id='{comp.id}'> {{/* {comp.type} */}} </div>")
        lines.append("    </div>  );")
        lines.append("}")
        lines.append("")
    return "\n".join(lines)

def _pascal(name): return "".join(w.capitalize() for w in name.replace("-","_").split("_"))
