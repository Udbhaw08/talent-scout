import json
import re
import sys
import uuid
from pathlib import Path

from dotenv import load_dotenv
from langgraph.types import Command

sys.path.insert(0, str(Path(__file__).parent / "src"))
from scout.graph import build_graph  # noqa: E402


def to_markdown(request, b):
    lines = [f"# Market brief: {request}", "", b.summary, "",
             f"**Outlook:** {b.outlook}. {b.outlook_reason}", "", "## Insights"]
    for x in b.insights:
        lines.append(f"- [{x.confidence}, n={x.postings}] {x.finding}")
        if getattr(x, "evidence", None):
            ev = ", ".join(f"[{e['title']}]({e['url']})" for e in x.evidence[:3] if e.get("url"))
            if ev:
                lines.append(f"  - Evidence: {ev}")
    lines += ["", "## Recommendations", f"- Title: {b.recommended_title}",
              f"- Salary band: {b.salary_band}", f"- Lead skills: {', '.join(b.top_skills) or 'n/a'}",
              "", "## Run notes"] + [f"- {x}" for x in b.run_notes]
    return "\n".join(lines + ["", "Data: The Adzuna API"])


def main():
    load_dotenv()
    request = " ".join(sys.argv[1:]) or input("Hiring request: ")
    graph = build_graph()
    config = {"configurable": {"thread_id": str(uuid.uuid4()), "user_id": "cli"}}
    result = graph.invoke({"request": request}, config)
    while "__interrupt__" in result:
        payload = result["__interrupt__"][0].value
        if payload.get("type") == "plan_approval":
            print(
                f"\nSearch plan: titles={payload['titles']}, max_days_old={payload['max_days_old']}, "
                f"location={payload['location'] or 'whole country'} ({payload['country']})"
            )
            ans = input("Press Enter to approve, or type comma-separated titles: ")
        else:
            for q in payload["questions"]:
                print("?", q)
            ans = input("> ")
        result = graph.invoke(Command(resume=ans), config)
    brief = result["brief"]
    name = re.sub(r"[^a-z0-9]+", "-", request.lower()).strip("-")[:50] or "run"
    out = Path("samples")
    out.mkdir(exist_ok=True)
    (out / f"{name}.json").write_text(json.dumps(brief.model_dump(), indent=2), encoding="utf-8")
    md = to_markdown(request, brief)
    (out / f"{name}.md").write_text(md, encoding="utf-8")
    print(md)


if __name__ == "__main__":
    main()
