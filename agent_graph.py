from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from planner import make_plan
from searcher import run_searches
from writer import remove_duplicates, write_report
from memory import save_research
from checker import filter_sources, MIN_GOOD_SOURCES

MAX_ROUNDS = 2


class ResearchState(TypedDict):
    goal: str
    queries: list
    sources: list
    report: str
    rounds: int


def plan_node(state):
    return {"queries": make_plan(state["goal"]), "sources": [], "rounds": 0}


def search_node(state):
    new = run_searches(state["queries"])
    return {"sources": remove_duplicates(state["sources"] + new),
            "rounds": state["rounds"] + 1}


def check_node(state):
    return {"sources": filter_sources(state["sources"])}


def decide_next(state):
    if len(state["sources"]) >= MIN_GOOD_SOURCES or state["rounds"] >= MAX_ROUNDS:
        return "write"
    print("Not enough good sources. Searching again...")
    return "replan"


def replan_node(state):
    better_goal = (state["goal"] + " (use official websites, business directories "
                   "and trade reports, not social media)")
    return {"queries": make_plan(better_goal)}


def write_node(state):
    return {"report": write_report(state["goal"], state["sources"])}


def save_node(state):
    save_research(state["goal"], state["report"])
    print("\n(Saved to AMOUR's memory)")
    return {}


builder = StateGraph(ResearchState)
builder.add_node("plan", plan_node)
builder.add_node("search", search_node)
builder.add_node("check", check_node)
builder.add_node("replan", replan_node)
builder.add_node("write", write_node)
builder.add_node("save", save_node)
builder.add_edge(START, "plan")
builder.add_edge("plan", "search")
builder.add_edge("search", "check")
builder.add_conditional_edges("check", decide_next, {"write": "write", "replan": "replan"})
builder.add_edge("replan", "search")
builder.add_edge("write", "save")
builder.add_edge("save", END)
amour = builder.compile()

if __name__ == "__main__":
    goal = input("What do you want to research? ")
    result = amour.invoke({"goal": goal})
    print("\n" + result["report"])