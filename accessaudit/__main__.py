"""Run all controls against a database and write a findings report (Markdown + JSON).
Usage: python -m accessaudit [config.json] [label]"""
import json, sys, datetime, pathlib
from .controls import build_controls
from .db import query

RISK_ORDER = {"High": 0, "Medium": 1, "Low": 2}

def run(cfg: dict) -> list[dict]:
    results = []
    for c in build_controls(cfg):
        rows = query(cfg["database"], c.sql)
        results.append({"id": c.id, "domain": c.domain, "title": c.title, "risk": c.risk,
                        "status": "FAIL" if rows else "PASS", "evidence": rows, "recommendation": c.recommendation})
    return results

def to_markdown(results: list[dict], cfg: dict, label: str) -> str:
    fails = [r for r in results if r["status"] == "FAIL"]
    count = lambda risk: sum(1 for r in fails if r["risk"] == risk)
    lines = [f"# Database access review and ITGC report: {cfg['database']} ({label})",
             f"Generated {datetime.datetime.now():%Y-%m-%d %H:%M}. Controls tested: {len(results)}. "
             f"Findings: {len(fails)} (High {count('High')}, Medium {count('Medium')}, Low {count('Low')}).", "",
             "## Summary", "", "| ID | Domain | Control | Risk | Result |", "|---|---|---|---|---|"]
    for r in sorted(results, key=lambda r: (r["status"] == "PASS", RISK_ORDER[r["risk"]], r["id"])):
        lines.append(f"| {r['id']} | {r['domain']} | {r['title']} | {r['risk']} | {r['status']} |")
    lines += ["", "## Findings", ""]
    for r in sorted(fails, key=lambda r: (RISK_ORDER[r["risk"]], r["id"])):
        lines += [f"### {r['id']} ({r['risk']}): {r['title']}", f"**Domain:** {r['domain']}", "", "**Evidence:**", ""]
        keys = list(r["evidence"][0].keys())
        lines += ["| " + " | ".join(keys) + " |", "|" + "---|" * len(keys)]
        lines += ["| " + " | ".join(str(e[k]) for k in keys) + " |" for e in r["evidence"]]
        lines += ["", f"**Recommendation:** {r['recommendation']}", ""]
    if not fails:
        lines.append("No findings. All controls passed.")
    return "\n".join(lines) + "\n"

def main():
    cfg_path = pathlib.Path(sys.argv[1] if len(sys.argv) > 1 else "config.json")
    label = sys.argv[2] if len(sys.argv) > 2 else "audit"
    cfg = json.loads(cfg_path.read_text())
    results = run(cfg)
    out = cfg_path.parent / "reports"; out.mkdir(exist_ok=True)
    (out / f"report_{label}.md").write_text(to_markdown(results, cfg, label))
    (out / f"results_{label}.json").write_text(json.dumps(results, indent=2, default=str))
    fails = [r for r in results if r["status"] == "FAIL"]
    print(f"{label}: {len(results)} controls tested, {len(fails)} findings "
          f"(High {sum(r['risk']=='High' for r in fails)}, Medium {sum(r['risk']=='Medium' for r in fails)}, Low {sum(r['risk']=='Low' for r in fails)})")
    for r in sorted(fails, key=lambda r: (RISK_ORDER[r['risk']], r['id'])):
        print(f"  {r['id']:6s} {r['risk']:6s} {r['title']}  -> {len(r['evidence'])} item(s)")

if __name__ == "__main__":
    main()
