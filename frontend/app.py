# frontend/app.py
import streamlit as st
import httpx
import json
import os
import time
from dotenv import load_dotenv

load_dotenv()

BACKEND_URL = os.getenv("BACKEND_URL", "http://localhost:8000")

st.set_page_config(
    page_title="App Compiler",
    page_icon="🤖",
    layout="wide",
    initial_sidebar_state="expanded",
)

st.markdown("""
<style>
.main-title { font-size: 2.2rem; font-weight: 800; color: #ffffff; margin-bottom: 4px; }
.sub-title { font-size: 1rem; color: #888; margin-bottom: 24px; }
</style>
""", unsafe_allow_html=True)

with st.sidebar:
    st.markdown("## ⚙️ Settings")
    model = st.selectbox(
        "Model",
        options=["llama-3.1-8b-instant", "llama-3.3-70b-versatile", "gpt-4o-mini"],
        index=0,
    )
    custom_api_key = st.text_input(
        "🔑 Groq / OpenAI API Key (Optional)",
        type="password",
        placeholder="gsk_... or sk-...",
        help="Leave blank to use default backend key. Enter your own key to prevent rate limits. We do not save your key."
    )
    st.markdown("---")
    st.markdown("### 📋 Example Prompts")
    examples = {
        "CRM with payments": "Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins can see analytics.",
        "E-commerce store": "E-commerce store with product catalog, shopping cart, Stripe checkout, order history, inventory management, and admin panel.",
        "Project management": "Build a project management tool like Trello with workspaces, boards, lists, cards, due dates, labels, and team members.",
        "Job board": "Job board where companies post jobs and candidates apply. Candidates upload resumes, track application status.",
        "LMS": "Learning management system with courses, video lessons, quizzes, progress tracking, certificates, and Stripe payments.",
    }
    for label, prompt_text in examples.items():
        if st.button(f"📌 {label}", use_container_width=True):
            st.session_state["prompt_text"] = prompt_text

    st.markdown("---")
    st.markdown("### ⚡ Edge Cases")
    edge_cases = {
        "Too vague": "Build an app.",
        "Conflicting auth": "App with login but also no login required.",
        "Very complex": "HIPAA-compliant medical records with AI diagnosis and blockchain.",
    }
    for label, prompt_text in edge_cases.items():
        if st.button(f"⚡ {label}", use_container_width=True):
            st.session_state["prompt_text"] = prompt_text

st.markdown('<div class="main-title">🤖 App Compiler</div>', unsafe_allow_html=True)
st.markdown('<div class="sub-title">Natural language → full app schema (UI + API + DB + Auth + Code)</div>', unsafe_allow_html=True)

prompt = st.text_area(
    "Describe your app",
    value=st.session_state.get("prompt_text", ""),
    height=100,
    placeholder='e.g. "Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments."',
    label_visibility="collapsed",
)

col1, col2 = st.columns([2, 1])
with col1:
    run_btn = st.button("🚀 Generate App Schema", type="primary", use_container_width=True)
with col2:
    st.caption(f"Model: `{model}`")

STAGES = ["Intent", "Design", "Schemas", "Refine", "Validate"]

def render_results(data: dict):
    metrics   = data.get("metrics", {})
    intent    = data.get("intent", {})
    design    = data.get("design", {})
    schemas   = data.get("schemas", {})
    execution = data.get("execution", {})
    repair_log= data.get("repair_log", [])
    val_errors= data.get("validation_errors", [])

    st.markdown("---")
    m1, m2, m3, m4, m5, m6 = st.columns(6)
    m1.metric("⏱ Total Time",   f"{metrics.get('total_ms', 0)}ms")
    m2.metric("🔄 Retries",      metrics.get("retries", 0))
    m3.metric("🐛 Errors Found", metrics.get("validation_errors_found", 0))
    m4.metric("🔧 Errors Fixed", metrics.get("validation_errors_fixed", 0))
    m5.metric("💰 Cost",         f"${metrics.get('cost_estimate_usd', 0):.4f}")
    m6.metric("🚀 Executable",   "✅ Yes" if execution.get("is_executable") else "❌ No")

    timings = metrics.get("stage_timings", {})
    if timings:
        with st.expander("📊 Stage Timings"):
            keys   = ["stage1_intent_ms","stage2_design_ms","stage3_schema_ms","stage4_refine_ms","stage5_validate_repair_ms"]
            labels = ["Intent","Design","Schemas","Refine","Validate+Repair"]
            tc = st.columns(len(keys))
            for i, (k, l) in enumerate(zip(keys, labels)):
                with tc[i]:
                    st.metric(l, f"{timings.get(k, 0)}ms")

    tab1, tab2, tab3, tab4, tab5, tab6, tab7 = st.tabs([
        "🎯 Intent", "🏗 Design", "📱 UI", "🔌 API", "🗄 DB", "🔐 Auth", "⚡ Code"
    ])

    with tab1:
        st.markdown(f"### {intent.get('app_name','')} — `{intent.get('app_type','')}`")
        c1, c2 = st.columns(2)
        with c1:
            st.markdown("**Entities**")
            for e in intent.get("entities", []): st.markdown(f"- `{e}`")
            st.markdown("**Roles**")
            for r in intent.get("roles", []):    st.markdown(f"- `{r}`")
        with c2:
            st.markdown("**Features**")
            for f in intent.get("features", []): st.markdown(f"- {f}")
        if intent.get("business_rules"):
            st.markdown("**Business Rules**")
            for r in intent["business_rules"]: st.info(r)
        if intent.get("assumptions"):
            st.markdown("**Assumptions**")
            for a in intent["assumptions"]: st.warning(f"💡 {a}")

    with tab2:
        pages = design.get("pages", [])
        st.markdown(f"**{len(pages)} pages**")
        for page in pages:
            with st.expander(f"📄 {page.get('name')} — `{page.get('route')}`"):
                st.markdown(f"**Roles:** {', '.join(page.get('roles', []))}")
                st.markdown(f"**Components:** {', '.join(page.get('components', []))}")
        if design.get("role_permissions"):
            st.markdown("**Role Permissions**")
            st.json(design["role_permissions"])

    with tab3:
        ui    = schemas.get("ui", {})
        pages = ui.get("pages", [])
        st.markdown(f"**{len(pages)} pages**")
        for page in pages:
            with st.expander(f"📄 {page.get('name')} — `{page.get('route')}`"):
                for comp in page.get("components", []):
                    st.markdown(f"**{comp.get('type')}** `{comp.get('id')}`")
                    if comp.get("data_source"): st.code(comp["data_source"])
        with st.expander("Raw JSON"): st.json(ui)

    with tab4:
        api       = schemas.get("api", {})
        endpoints = api.get("endpoints", [])
        st.markdown(f"**{len(endpoints)} endpoints**")
        COLORS = {"GET":"🟢","POST":"🔵","PUT":"🟡","PATCH":"🟠","DELETE":"🔴"}
        for ep in endpoints:
            method = ep.get("method","GET")
            with st.expander(f"{COLORS.get(method,'⚪')} `{method}` {ep.get('path')} — {ep.get('description','')}"):
                st.markdown(f"**Roles:** {', '.join(ep.get('roles', []))}")
                if ep.get("body"):     st.json(ep["body"])
                if ep.get("response"): st.json(ep["response"])
        with st.expander("Raw JSON"): st.json(api)

    with tab5:
        db     = schemas.get("db", {})
        tables = db.get("tables", [])
        st.markdown(f"**{len(tables)} tables**")
        for table in tables:
            with st.expander(f"🗃 `{table.get('name')}`"):
                cols_data = []
                for col in table.get("columns", []):
                    flags = []
                    if col.get("primary"):            flags.append("PK")
                    if col.get("unique"):             flags.append("UNIQUE")
                    if not col.get("nullable", True): flags.append("NOT NULL")
                    cols_data.append({
                        "Column": col.get("name"), "Type": col.get("type"),
                        "Flags": " ".join(flags),  "Default": col.get("default",""),
                    })
                st.table(cols_data)
        with st.expander("Raw JSON"): st.json(db)

    with tab6:
        auth = schemas.get("auth", {})
        st.markdown(f"**Strategy:** `{auth.get('strategy','JWT')}` | **Expiry:** `{auth.get('token_expiry','7d')}`")
        st.markdown(f"**Roles:** {', '.join(auth.get('roles', []))}")
        rules_data = [
            {"Method": r.get("method"), "Resource": r.get("resource"), "Roles": ", ".join(r.get("roles",[]))}
            for r in auth.get("rules", [])
        ]
        if rules_data: st.table(rules_data)
        if auth.get("premium_gating"):
            for gate in auth["premium_gating"]:
                st.info(f"🔒 `{gate.get('feature')}` requires plan: `{gate.get('required_plan')}`")
        if repair_log:
            st.markdown("**Repair Log**")
            for entry in repair_log: st.success(f"🔧 {entry}")
        if val_errors:
            st.markdown("**Remaining Issues**")
            for err in val_errors: st.error(f"[{err.get('error_type')}] {err.get('message')}")

    with tab7:
        s1, s2, s3 = st.tabs(["🐍 FastAPI Routes", "🗄 SQL Migration", "⚛️ React Pages"])
        with s1: st.code(execution.get("express_routes","No code generated"), language="python")
        with s2: st.code(execution.get("sql_migration","No SQL generated"),   language="sql")
        with s3: st.code(execution.get("react_pages","No React generated"),   language="javascript")
        if execution.get("execution_notes"):
            for note in execution["execution_notes"]: st.info(note)

    st.download_button(
        "⬇️ Download Full JSON Schema",
        data=json.dumps(data, indent=2),
        file_name="app_schema.json",
        mime="application/json",
    )


if run_btn:
    if not prompt.strip():
        st.error("Please enter a prompt first.")
    else:
        stage_cols   = st.columns(5)
        status_texts = [col.empty() for col in stage_cols]

        for i, label in enumerate(STAGES):
            status_texts[i].info(f"○ {label}")

        with st.spinner("Running pipeline..."):
            try:
                for i, label in enumerate(STAGES):
                    status_texts[i].info(f"⟳ {label}")

                resp = httpx.post(
                    f"{BACKEND_URL}/generate",
                    json={
                        "prompt": prompt.strip(),
                        "model_override": model,
                        "api_key_override": custom_api_key.strip() if custom_api_key else None
                    },
                    timeout=600,
                )

                for i, label in enumerate(STAGES):
                    status_texts[i].success(f"✓ {label}")

                if resp.status_code == 200:
                    data = resp.json()
                    st.success(f"✅ Pipeline complete!")
                    render_results(data)
                else:
                    st.error(f"Pipeline failed: {resp.json().get('detail', resp.text)}")

            except httpx.ConnectError:
                st.error(
                    f"❌ Cannot connect to backend at {BACKEND_URL}\n\n"
                    "Make sure you ran: `uvicorn backend.main:app --reload --port 8000`"
                )
            except Exception as e:
                st.error(f"Error: {e}")
