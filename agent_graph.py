from typing import TypedDict
from langgraph.graph import StateGraph, START, END
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import interrupt, Command
from uuid import uuid4
from planner import make_plan
from searcher import run_searches
from writer import remove_duplicates, write_report
from memory import save_research
from prices import record_prices
from semantic import remember, past_knowledge
from critic import critique_and_improve
from checker import filter_sources, MIN_GOOD_SOURCES

MAX_ROUNDS = 2


class ResearchState(TypedDict):
    goal: str
    queries: list
    sources: list
    report: str
    rounds: int
    approved: bool
    critic_notes: list
    memory_used: bool


def plan_node(state):
    try:
        known = past_knowledge(state["goal"])   # what we learned before (ChromaDB)
    except Exception:
        known = ""
    return {"queries": make_plan(state["goal"], known), "sources": [], "rounds": 0,
            "memory_used": bool(known)}


def approve_node(state):
    answer = interrupt({"queries": state["queries"], "memory_used": state.get("memory_used", False)})
    return {"approved": answer.strip().lower() in ["yes", "y"]}


def after_approval(state):
    return "search" if state["approved"] else END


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


def critic_node(state):
    report, notes = critique_and_improve(state["goal"], state["report"])
    return {"report": report, "critic_notes": notes}


def save_node(state):
    research_id = save_research(state["goal"], state["report"])
    record_prices(research_id, state["goal"], state["report"])   # for the price tracker
    try:
        remember(research_id, state["goal"], state["report"])
    except Exception as e:
        print(f"(Smart memory skipped: {e})")
    print("\n(Saved to AMOUR's memory)")
    return {}


builder = StateGraph(ResearchState)
builder.add_node("plan", plan_node)
builder.add_node("approve", approve_node)
builder.add_node("search", search_node)
builder.add_node("check", check_node)
builder.add_node("replan", replan_node)
builder.add_node("write", write_node)
builder.add_node("critic", critic_node)
builder.add_node("save", save_node)
builder.add_edge(START, "plan")
builder.add_edge("plan", "approve")
builder.add_conditional_edges("approve", after_approval, ["search", END])
builder.add_edge("search", "check")
builder.add_conditional_edges("check", decide_next, {"write": "write", "replan": "replan"})
builder.add_edge("replan", "search")
builder.add_edge("write", "critic")
builder.add_edge("critic", "save")
builder.add_edge("save", END)
amour = builder.compile(checkpointer=InMemorySaver())

if __name__ == "__main__":
    goal = input("What do you want to research? ")
    config = {"configurable": {"thread_id": str(uuid4())}}
    result = amour.invoke({"goal": goal}, config)

    print("\nAMOUR wants to run these searches:")
    for i, q in enumerate(result["__interrupt__"][0].value["queries"], start=1):
        print(f"{i}. {q}")
    answer = input("\nApprove? (yes/no) ")

    result = amour.invoke(Command(resume=answer), config)
    print("\n" + result.get("report", "Research cancelled. No searches were used."))
