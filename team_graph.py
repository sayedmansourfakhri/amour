# team_graph.py - AMOUR as a TEAM of agents.
# A Supervisor picks which specialists are needed, they research IN PARALLEL,
# then their sections are combined and the Critic reviews the whole report.
import json
import operator
import re
from typing import Annotated, TypedDict

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END
from langgraph.types import interrupt, Send

from llm import get_llm
from searcher import run_searches
from writer import remove_duplicates
from checker import filter_sources
from critic import critique_and_improve
from memory import save_research
from prices import record_prices
from semantic import remember, past_knowledge

llm = get_llm()

SPECIALISTS = {
    "market": "Market Analyst: demand, trends, market size, competition",
    "suppliers": "Supplier Scout: suppliers, manufacturers, wholesalers, locations, contacts",
    "pricing": "Pricing Analyst: prices, costs, margins, minimum order quantities",
    "content": "Content Strategist: social media content ideas, formats, audience, trends",
}


class TeamState(TypedDict):
    goal: str
    team: list            # [{"agent": "market", "queries": [...]}, ...]
    approved: bool
    sections: Annotated[list, operator.add]   # each specialist ADDS its section
    sources: list
    report: str
    critic_notes: list
    rounds: int
    memory_used: bool


class SpecialistTask(TypedDict):
    goal: str
    agent: str
    queries: list


def clean_json(text):
    text = text.strip()
    text = re.sub(r"^```(json)?|```$", "", text, flags=re.MULTILINE).strip()
    return json.loads(text)


def supervisor_node(state):
    options = "\n".join(f"- {k}: {v}" for k, v in SPECIALISTS.items())
    try:
        known = past_knowledge(state["goal"])
    except Exception:
        known = ""
    memory_part = (f"Already known from past research:\n{known}\nFocus searches on what is NEW.\n\n"
                   if known else "")
    prompt = (
        "You are the Supervisor of a business research team.\n"
        f"Goal: {state['goal']}\n\n{memory_part}Specialists you can use:\n{options}\n\n"
        "Pick the 2 or 3 specialists that matter most for this goal. For each, write "
        "2 short web search queries.\n"
        'Reply with JSON only, like: [{"agent": "market", "queries": ["...", "..."]}]'
    )
    try:
        team = clean_json(llm.invoke(prompt).text)
        team = [t for t in team if t.get("agent") in SPECIALISTS and t.get("queries")][:3]
    except Exception:
        team = []
    if not team:   # safe fallback if the reply was not valid JSON
        team = [{"agent": a, "queries": [f"{state['goal']} {a}"]} for a in ["market", "suppliers", "pricing"]]
    for t in team:
        t["queries"] = t["queries"][:2]
    return {"team": team, "sources": [], "rounds": 1, "memory_used": bool(known)}


def approve_node(state):
    queries = [q for t in state["team"] for q in t["queries"]]
    answer = interrupt({"queries": queries, "team": state["team"],
                        "memory_used": state.get("memory_used", False)})
    return {"approved": answer.strip().lower() in ["yes", "y"]}


def send_to_specialists(state):
    if not state["approved"]:
        return END
    # Send = start one specialist per task, all running at the same time
    return [Send("specialist", {"goal": state["goal"], "agent": t["agent"], "queries": t["queries"]})
            for t in state["team"]]


def specialist_node(task: SpecialistTask):
    sources = filter_sources(remove_duplicates(run_searches(task["queries"])))[:5]
    if not sources:
        text = "No reliable sources were found for this part."
    else:
        numbered = "".join(f"[{i}] {s['title']}\n{s['content'][:700]}\n\n"
                           for i, s in enumerate(sources, start=1))
        prompt = (
            f"You are the {SPECIALISTS[task['agent']]}.\n"
            f"Overall goal: {task['goal']}\n\nSources:\n{numbered}"
            "Write your section (120 to 200 words) using ONLY these sources. "
            "Put [n] after every fact. Use bullet points where helpful. No heading."
        )
        text = llm.invoke(prompt).text
    return {"sections": [{"agent": task["agent"], "text": text, "sources": sources}]}


def renumber(text, offset):
    return re.sub(r"\[([\d,\s]+)\]",
                  lambda m: "[" + ", ".join(str(int(n) + offset) for n in m.group(1).split(",") if n.strip()) + "]",
                  text)


def combine_node(state):
    order = list(SPECIALISTS)
    sections = sorted(state["sections"], key=lambda s: order.index(s["agent"]))
    all_sources, parts = [], []
    for s in sections:
        title = SPECIALISTS[s["agent"]].split(":")[0]
        parts.append(f"### {title}\n{renumber(s['text'], len(all_sources))}")
        all_sources.extend(s["sources"])
    report = "\n\n".join(parts) + "\n\nSources:\n" + "".join(
        f"[{i}] {s['title']} - {s['url']}\n" for i, s in enumerate(all_sources, start=1))
    return {"report": report, "sources": all_sources}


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
    return {}


builder = StateGraph(TeamState)
builder.add_node("supervisor", supervisor_node)
builder.add_node("approve", approve_node)
builder.add_node("specialist", specialist_node)
builder.add_node("combine", combine_node)
builder.add_node("critic", critic_node)
builder.add_node("save", save_node)
builder.add_edge(START, "supervisor")
builder.add_edge("supervisor", "approve")
builder.add_conditional_edges("approve", send_to_specialists, ["specialist", END])
builder.add_edge("specialist", "combine")
builder.add_edge("combine", "critic")
builder.add_edge("critic", "save")
builder.add_edge("save", END)
team = builder.compile(checkpointer=InMemorySaver())
