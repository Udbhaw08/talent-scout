from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph
from langgraph.store.memory import InMemoryStore

from . import nodes as n
from .state import ScoutState


def build_graph(checkpointer=None, store=None):
    g = StateGraph(ScoutState)
    for name in ("intake", "clarify", "plan", "approve_plan", "fetch", "broaden", "analyse_batch", "write_brief"):
        g.add_node(name, getattr(n, name))
    g.add_edge(START, "intake")
    g.add_conditional_edges("intake", n.needs_clarification, ["clarify", "plan"])
    g.add_edge("clarify", "intake")
    g.add_edge("plan", "approve_plan")
    g.add_edge("approve_plan", "fetch")
    g.add_conditional_edges("fetch", n.after_fetch, ["broaden", "analyse_batch", "write_brief"])
    g.add_edge("broaden", "fetch")
    g.add_edge("analyse_batch", "write_brief")
    g.add_edge("write_brief", END)
    return g.compile(
        checkpointer=checkpointer or InMemorySaver(),
        store=store or InMemoryStore(),
    )
