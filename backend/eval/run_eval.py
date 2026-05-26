import sys, os, json, time
sys.path.insert(0, os.path.dirname(os.path.dirname(os.path.dirname(__file__))))
from dotenv import load_dotenv; load_dotenv()
from backend.pipeline.runner import run_pipeline

REAL = [
    {"id":"r01","label":"CRM","prompt":"Build a CRM with login, contacts, dashboard, role-based access, and premium plan with payments. Admins can see analytics."},
    {"id":"r02","label":"Blog","prompt":"Blog platform with authors, posts, comments, categories, and admin panel."},
    {"id":"r03","label":"Trello","prompt":"Project management like Trello with boards, lists, cards, due dates, team members."},
    {"id":"r04","label":"Ecommerce","prompt":"E-commerce with products, cart, Stripe checkout, order history, admin panel with analytics."},
    {"id":"r05","label":"SaaS","prompt":"SaaS analytics dashboard with auth, charts, CSV export, team workspaces, billing with free and pro tiers."},
    {"id":"r06","label":"Booking","prompt":"Appointment booking for clinics. Patients book, doctors manage schedules. SMS reminders and payments."},
    {"id":"r07","label":"LMS","prompt":"LMS with courses, video lessons, quizzes, progress tracking, certificates, Stripe payments."},
    {"id":"r08","label":"Jobs","prompt":"Job board where companies post jobs, candidates apply, upload resumes, track status."},
    {"id":"r09","label":"Inventory","prompt":"Inventory system for warehouses: products, stock, suppliers, purchase orders, low-stock alerts."},
    {"id":"r10","label":"Real Estate","prompt":"Real estate listings with search, map view, agent profiles, inquiry forms, admin approval."},
]
EDGE = [
    {"id":"e01","label":"Too vague","prompt":"Build an app."},
    {"id":"e02","label":"Conflicting auth","prompt":"App with login but also no login — users access without signing in but also have accounts with roles."},
    {"id":"e03","label":"Single word","prompt":"Dashboard."},
    {"id":"e04","label":"Vague ref","prompt":"Build something like Facebook but for companies."},
    {"id":"e05","label":"Conflicting payments","prompt":"Platform completely free but also has premium Stripe tier and free trial that auto-converts."},
    {"id":"e06","label":"Impossible ref","prompt":"Build the same app I described last time."},
    {"id":"e07","label":"Ambiguous roles","prompt":"Marketplace where sellers are also buyers and admins can also be sellers but not buyers."},
    {"id":"e08","label":"Very complex","prompt":"HIPAA-compliant medical records system with AI diagnosis, video consultations, pharmacy integration, blockchain audit."},
    {"id":"e09","label":"Missing entities","prompt":"Platform with login and payments."},
    {"id":"e10","label":"All caps","prompt":"BUILD ME A TODO APP WITH USERS AND TASKS AND ADMIN CAN DELETE EVERYTHING!!!"},
]

def run_eval(max_prompts=None):
    all_prompts = [(p,"real") for p in REAL] + [(p,"edge") for p in EDGE]
    if max_prompts: all_prompts = all_prompts[:max_prompts]
    results = []
    for i, (p, cat) in enumerate(all_prompts):
        print(f"[{i+1}/{len(all_prompts)}] {p['label']} ({cat})")
        r = {"id":p["id"],"label":p["label"],"category":cat,"prompt":p["prompt"],
             "success":False,"retries":0,"latency_ms":0,"cost_usd":0.0,
             "failure_type":None,"error":None,"endpoints":0,"tables":0,"pages":0}
        try:
            res = run_pipeline(p["prompt"])
            r.update({"success":res.execution.is_executable,"retries":res.metrics.retries,
                      "latency_ms":res.metrics.total_ms,"cost_usd":res.metrics.cost_estimate_usd,
                      "endpoints":len(res.schemas.api.endpoints),"tables":len(res.schemas.db.tables),
                      "pages":len(res.schemas.ui.pages)})
            print(f"  {'[OK]' if r['success'] else '[WARN]'} {r['latency_ms']}ms | ${r['cost_usd']:.4f} | {r['endpoints']} endpoints | {r['tables']} tables")
        except Exception as e:
            r["failure_type"] = "llm_error" if "api" in str(e).lower() else "pipeline_error"
            r["error"] = str(e)[:200]
            print(f"  [ERR] {r['failure_type']}: {str(e)[:60]}")
        results.append(r)

    total = len(results)
    success_count = sum(1 for r in results if r["success"])
    summary = {
        "total": total,
        "success_rate": f"{success_count/total*100:.1f}%",
        "avg_latency_ms": int(sum(r["latency_ms"] for r in results)/total),
        "avg_retries": round(sum(r["retries"] for r in results)/total, 2),
        "total_cost_usd": round(sum(r["cost_usd"] for r in results), 4),
        "results": results,
    }
    print(f"\n=== SUMMARY ===\nSuccess: {summary['success_rate']} | Avg latency: {summary['avg_latency_ms']}ms | Total cost: ${summary['total_cost_usd']}")
    with open("eval_results.json","w") as f: json.dump(summary,f,indent=2)
    print("Saved: eval_results.json")
    return summary

if __name__ == "__main__":
    import argparse
    p = argparse.ArgumentParser()
    p.add_argument("--max", type=int, default=None)
    args = p.parse_args()
    run_eval(args.max)