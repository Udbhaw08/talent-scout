"""Offline tests of the graph, interrupts, API resilience, and Store memory."""
import time
import requests
from langchain_core.messages import AIMessage
from langchain_core.runnables import RunnableLambda
from langgraph.store.memory import InMemoryStore
from langgraph.types import Command

from scout import llm, tools
from scout.graph import build_graph
from scout.state import BatchFacts, Intake, Narrative, SearchPlan
from scout.store import SqliteStore


def fake_structured(schema, clear=False, fail_narrative=False, currency=""):
    def run(prompt):
        if schema is Intake:
            qs = [] if (clear or "Answer:" in prompt) else ["Which discipline?"]
            return Intake(role="Engineer", location="Texas", country="us", currency=currency, questions=qs)
        if schema is SearchPlan:
            return SearchPlan(titles=["engineer"])
        if schema is BatchFacts:
            return BatchFacts(postings=[{"id": "1", "relevant": True, "skills": ["Python", "PySpark"]}])
        if fail_narrative:
            raise RuntimeError("LLM malformed output")
        return Narrative(summary="s", recommended_title="t", outlook="Competitive", outlook_reason="r")
    return RunnableLambda(run)


def test_pause_resume_and_two_retries(monkeypatch):
    monkeypatch.setenv("ADZUNA_APP_ID", "id")
    monkeypatch.setenv("ADZUNA_APP_KEY", "key")
    monkeypatch.setattr(llm, "structured", fake_structured)
    monkeypatch.setattr(llm, "with_tools", lambda t: RunnableLambda(lambda _: AIMessage(content="")))
    job = {"id": 1, "title": "Engineer", "company": {"display_name": "A"}}
    monkeypatch.setattr(tools, "_get", lambda u, p: ({"count": 1, "results": [job]}, None))
    graph, cfg = build_graph(), {"configurable": {"thread_id": "t1"}}

    r1 = graph.invoke({"request": "Engineer, Texas"}, cfg)
    assert r1["__interrupt__"][0].value["type"] == "clarify"

    r2 = graph.invoke(Command(resume="software"), cfg)
    assert r2["__interrupt__"][0].value["type"] == "plan_approval"

    out = graph.invoke(Command(resume="ok"), cfg)
    assert out["retries"] == 2
    assert set(out["brief"].top_skills) == {"python", "spark"}


def test_clear_request_skips_clarify_and_edits_plan(monkeypatch):
    monkeypatch.setattr(llm, "structured", lambda s: fake_structured(s, clear=True))
    monkeypatch.setattr(llm, "with_tools", lambda t: RunnableLambda(lambda _: AIMessage(content="")))
    monkeypatch.setattr(tools, "_get", lambda u, p: ({"count": 0, "results": []}, None))
    graph, cfg = build_graph(), {"configurable": {"thread_id": "t2"}}

    r1 = graph.invoke({"request": "Data Analyst, Bangalore"}, cfg)
    assert r1["__interrupt__"][0].value["type"] == "plan_approval"

    out = graph.invoke(Command(resume="Data Analyst, BI Analyst"), cfg)
    assert out["plan"].titles == ["Data Analyst", "BI Analyst"]
    assert out["retries"] == 2
    assert out["brief"].insights == []


def test_api_429_timeout_and_missing_keys(monkeypatch):
    monkeypatch.setattr(time, "sleep", lambda _: None)
    monkeypatch.delenv("ADZUNA_APP_ID", raising=False)
    monkeypatch.delenv("ADZUNA_APP_KEY", raising=False)
    res_missing = tools.search_jobs.invoke({"title": "Engineer", "country": "us"})
    assert "Missing ADZUNA_APP_ID" in res_missing

    monkeypatch.setenv("ADZUNA_APP_ID", "id")
    monkeypatch.setenv("ADZUNA_APP_KEY", "key")

    class Resp429:
        status_code = 429
        ok = False

    monkeypatch.setattr(requests, "get", lambda *a, **kw: Resp429())
    data, err = tools._get("http://example.com", {})
    assert data is None and err == "Adzuna API: HTTP 429"

    def raise_timeout(*a, **kw):
        raise requests.Timeout("timed out")

    monkeypatch.setattr(requests, "get", raise_timeout)
    data, err = tools._get("http://example.com", {})
    assert data is None and err == "Adzuna API: Timeout"


def test_narrative_fallback_and_empty_employers(monkeypatch):
    monkeypatch.setenv("ADZUNA_APP_ID", "id")
    monkeypatch.setenv("ADZUNA_APP_KEY", "key")
    monkeypatch.setattr(llm, "structured", lambda s: fake_structured(s, clear=True, fail_narrative=True))
    monkeypatch.setattr(llm, "with_tools", lambda t: RunnableLambda(lambda _: AIMessage(content="")))
    job = {"id": 1, "title": "Engineer", "company": {}}
    monkeypatch.setattr(tools, "_get", lambda u, p: ({"count": 1, "results": [job]}, None))
    graph, cfg = build_graph(), {"configurable": {"thread_id": "t3"}}

    graph.invoke({"request": "Data Analyst, Bangalore"}, cfg)
    out = graph.invoke(Command(resume="ok"), cfg)
    assert "Analysed 1 relevant" in out["brief"].summary
    assert any("not disclosed in postings" in x.finding for x in out["brief"].insights)


def test_store_remembers_currency(monkeypatch):
    store = InMemoryStore()
    monkeypatch.setattr(llm, "structured", lambda s: fake_structured(s, clear=True, currency="EUR"))
    monkeypatch.setattr(llm, "with_tools", lambda t: RunnableLambda(lambda _: AIMessage(content="")))
    monkeypatch.setattr(tools, "_get", lambda u, p: ({"count": 0, "results": []}, None))
    graph = build_graph(store=store)

    graph.invoke({"request": "Data Analyst, Berlin, EUR"}, {"configurable": {"thread_id": "r1", "user_id": "u1"}})
    saved = store.get(("preferences", "u1"), "currency")
    assert saved is not None and saved.value["currency"] == "EUR"

    monkeypatch.setattr(llm, "structured", lambda s: fake_structured(s, clear=True, currency=""))
    r2 = graph.invoke({"request": "Data Analyst, Berlin"}, {"configurable": {"thread_id": "r2", "user_id": "u1"}})
    assert r2["intake"].currency == "EUR"


def test_sqlite_store_persists_across_restarts(tmp_path):
    db = tmp_path / "mem.db"
    s1 = SqliteStore(db)
    s1.put(("preferences", "u1"), "currency", {"currency": "INR"})
    s1.save_run("Data Analyst, Bangalore", "t1", "u1", {"summary": "ok"})

    s2 = SqliteStore(db)
    got = s2.get(("preferences", "u1"), "currency")
    assert got is not None and got.value["currency"] == "INR"
    runs = s2.list_runs()
    assert len(runs) == 1 and runs[0]["request"] == "Data Analyst, Bangalore"
