# tool_graph.py - AMOUR as a TOOL-USING agent.
# Instead of us fixing the steps (plan -> search -> write), Gemini decides by itself
# which tool to use next: search the web, read a full page, or calculate.
import re
from typing import Annotated, TypedDict

from langchain_core.messages import HumanMessage, SystemMessage
from langgraph.checkpoint.memory import InMemorySaver
from langgraph.graph import StateGraph, START, END
from langgraph.graph.message import add_messages
from langgraph.prebuilt import ToolNode
from langgraph.types import interrupt

from llm import get_llm
from tools import TOOLS
from checker import is_weak
from memory import save_research
from prices import record_prices
from semantic import remember, past_knowledge

MAX_STEPS = 6          # at most 6 Gemini calls, to protect the free quota

llm_with_tools = get_llm(TOOLS)
llm_plain = get_llm()

SYSTEM = (
    "You are AMOUR, a business research agent with tools: web_search, fetch_page and "
    "calculator. Decide yourself which tool to use. Search first, read a full page only "
    "when you need details, use the calculator for any maths. Avoid social media sources. "
    "When you have enough, write a report (300 to 450 words) with 3 recommendations. "
    "After every fact, cite the page URL in square brackets, like [https://example.com/page]."
)


class ToolState(TypedDict):
    goal: str
    messages: Annotated[list, add_messages]
    steps: int
    approved: bool
    report: str
    sources: list


def approve_node(state):
    try:
        known = past_knowledge(state["goal"])
    except Exception:
        known = ""
    answer = interrupt({"queries": [], "tools": [t.name for t in TOOLS], "max_steps": MAX_STEPS,
                        "memory_used": bool(known)})
    task = f"Research goal: {state['goal']}"
    if known:
        task += f"\n\nAlready known from past research:\n{known}\nFocus on what is NEW."
    return {"approved": answer.strip().lower() in ["yes", "y"],
            "messages": [SystemMessage(SYSTEM), HumanMessage(task)],
            "steps": 0}


def after_approval(state):
    return "agent" if state["approved"] else END


def agent_node(state):
    if state["steps"] >= MAX_STEPS - 1:   # last step: no more tools, write now
        reply = llm_plain.invoke(state["messages"] + [HumanMessage("Write the final report now.")])
    else:
        reply = llm_with_tools.invoke(state["messages"])
    return {"messages": [reply], "steps": state["steps"] + 1}


def use_tool_or_finish(state):
    last = state["messages"][-1]
    return "tools" if getattr(last, "tool_calls", None) else "finalize"


def finalize_node(state):
    """Turn [URL] citations into [1], [2] ... and build the Sources list."""
    text = state["messages"][-1].text
    titles, texts = {}, {}
    for m in state["messages"]:
        if m.type == "tool":
            for url, title, body in re.findall(r"URL: (\S+)\nTITLE: (.*)\nTEXT: ([\s\S]*?)(?=\n\nURL: |\Z)", m.text):
                titles.setdefault(url, title)
                texts[url] = texts.get(url, "") + " " + body   # kept for the fact-checker
    order = []

    def to_number(match):
        url = match.group(1).rstrip(".,)")
        if is_weak(url):
            return ""
        if url not in order:
            order.append(url)
        return f"[{order.index(url) + 1}]"

    body = re.sub(r"\[(https?://[^\]\s]+)\]", to_number, text)
    sources = [{"title": titles.get(u, u), "url": u, "content": texts.get(u, "").strip()} for u in order]
    report = body + "\n\nSources:\n" + "".join(
        f"[{i}] {s['title']} - {s['url']}\n" for i, s in enumerate(sources, start=1))
    return {"report": report, "sources": sources}


def save_node(state):
    research_id = save_research(state["goal"], state["report"])
    record_prices(research_id, state["goal"], state["report"])   # for the price tracker
    try:
        remember(research_id, state["goal"], state["report"])
    except Exception as e:
        print(f"(Smart memory skipped: {e})")
    return {}


builder = StateGraph(ToolState)
builder.add_node("approve", approve_node)
builder.add_node("agent", agent_node)
builder.add_node("tools", ToolNode(TOOLS))
builder.add_node("finalize", finalize_node)
builder.add_node("save", save_node)
builder.add_edge(START, "approve")
builder.add_conditional_edges("approve", after_approval, ["agent", END])
builder.add_conditional_edges("agent", use_tool_or_finish, ["tools", "finalize"])
builder.add_edge("tools", "agent")
builder.add_edge("finalize", "save")
builder.add_edge("save", END)
tool_agent = builder.compile(checkpointer=InMemorySaver())
