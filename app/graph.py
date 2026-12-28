"""LangGraph: connect the agents. This file is the flow diagram in code."""
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import END, START, StateGraph

from app import agents as a


def build_graph():
    g = StateGraph(a.CallState)
    for node in (a.calling_agent, a.detail_agent, a.faq_agent, a.decision_agent, a.human_handoff):
        g.add_node(node.__name__, node)

    g.add_edge(START, "calling_agent")
    g.add_conditional_edges("calling_agent", a.after_calling, ["calling_agent", "detail_agent", "decision_agent"])
    g.add_conditional_edges("detail_agent", a.after_details, ["detail_agent", "faq_agent", "decision_agent"])
    g.add_conditional_edges("faq_agent", a.after_faq, ["detail_agent", "decision_agent"])
    g.add_conditional_edges("decision_agent", a.after_decision, {"human_handoff": "human_handoff", "end": END})
    g.add_edge("human_handoff", END)
    # The checkpointer remembers a paused call while we wait for the customer.
    return g.compile(checkpointer=InMemorySaver())


graph = build_graph()
