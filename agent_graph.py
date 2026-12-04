from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from planner import make_plan
from searcher import run_searches
from writer import remove_duplicates, write_report
from memory import save_research


class ResearchState(TypedDict):
    goal: str
    queries: list
    sources: list
    report: str


def plan_node(state):
    return {"queries": make_plan(state["goal"])}


def search_node(state):
    return {"sources": remove_duplicates(run_searches(state["queries"]))}


def write_node(state):
    return {"report": write_report(state["goal"], state["sources"])}


def save_node(state):
    save_research(state["goal"], state["report"])
    print("Saved to AMOUR's memory.")
    return {}


builder = StateGraph(ResearchState)
builder.add_node("plan", plan_node)
builder.add_node("search", search_node)
builder.add_node("write", write_node)
builder.add_node("save", save_node)
builder.add_edge(START, "plan")
builder.add_edge("plan", "search")
builder.add_edge("search", "write")
builder.add_edge("write", "save")
builder.add_edge("save", END)
amour = builder.compile()

if __name__ == "__main__":
    goal = input("What do you want to research? ")
    result = amour.invoke({"goal": goal})
    print("\n" + result["report"])