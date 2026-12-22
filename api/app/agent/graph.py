import sqlite3
from typing import TypedDict

from langgraph.checkpoint.sqlite import SqliteSaver
from langgraph.graph import END, StateGraph


class TriageState(TypedDict, total=False):
    claim_id: str
    result: dict
    stop_reason: str


def build_graph(store):
    def load_claim(state: TriageState):
        if state["claim_id"] not in store.claims:
            return {"stop_reason": "Claim not found"}
        return {"result": {"status": "loaded"}}

    def screen_and_triage(state: TriageState):
        if state.get("stop_reason"):
            return state
        return {"result": store.triage(state["claim_id"]).model_dump()}

    graph = StateGraph(TriageState)
    graph.add_node("load_claim", load_claim)
    graph.add_node("screen_and_triage", screen_and_triage)
    graph.set_entry_point("load_claim")
    graph.add_edge("load_claim", "screen_and_triage")
    graph.add_edge("screen_and_triage", END)

    connection = sqlite3.connect("checkpoints.sqlite", check_same_thread=False)
    checkpointer = SqliteSaver(connection)
    return graph.compile(checkpointer=checkpointer)
