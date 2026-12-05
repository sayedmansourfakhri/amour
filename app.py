import streamlit as st
from uuid import uuid4
from langgraph.types import Command
from langgraph.checkpoint.memory import InMemorySaver
from agent_graph import builder
from memory import list_research, get_report, add_watch, list_watches
from watcher import run_due_watches, is_due
from logger import log
from llm import is_limit_error, LIMIT_MESSAGE
from semantic import find_related

FRIENDLY_ERROR = ("AMOUR hit a problem. Check your internet, or wait a minute "
                  "if you've used the free limit. Details are saved in amour.log.")

st.set_page_config(page_title="AMOUR", page_icon="🔎")


@st.cache_resource
def get_agent():
    # Built once and kept while the app runs, so a paused plan isn't lost on reruns
    return builder.compile(checkpointer=InMemorySaver())


amour = get_agent()
st.title("🔎 AMOUR")
st.caption("Autonomous business and market research agent")

goal = st.text_input("What do you want to research?",
                     placeholder="e.g. wholesale suppliers for phone cases in Pakistan")

# Phase 1: make a plan, then pause for approval
if st.button("Make a plan") and goal.strip():
    st.session_state["config"] = {"configurable": {"thread_id": str(uuid4())}}
    try:
        with st.spinner("AMOUR is planning..."):
            result = amour.invoke({"goal": goal}, st.session_state["config"])
        st.session_state["pending"] = result["__interrupt__"][0].value["queries"]
        st.session_state.pop("report", None)
        log.info(f"Plan made for: {goal}")
    except Exception as e:
        log.error(f"Planning failed for '{goal}': {e}")
        st.error(LIMIT_MESSAGE if is_limit_error(e) else FRIENDLY_ERROR)

# Phase 2: you approve or cancel
if "pending" in st.session_state:
    try:
        related = find_related(goal)
    except Exception:
        related = []
    if related:
        st.info("🧠 You researched something similar before:")
        for rid, old_goal, distance in related:
            if st.button(f"Open: {old_goal}", key=f"rel{rid}"):
                st.session_state["report"] = get_report(rid)
                del st.session_state["pending"]
                st.rerun()
    st.subheader("AMOUR wants to run these searches:")
    for i, q in enumerate(st.session_state["pending"], start=1):
        st.write(f"{i}. {q}")
    col1, col2 = st.columns(2)
    answer = None
    if col1.button("✅ Approve"):
        answer = "yes"
    if col2.button("❌ Cancel"):
        answer = "no"
    if answer and not amour.get_state(st.session_state["config"]).next:
        # The app restarted, so the paused plan is gone
        del st.session_state["pending"]
        st.warning("That plan expired because the app restarted. Click Make a plan again.")
        answer = None
    if answer:
        try:
            with st.spinner("AMOUR is searching, checking and writing..."):
                result = amour.invoke(Command(resume=answer), st.session_state["config"])
        except Exception as e:
            log.error(f"Research failed for '{goal}': {e}")
            del st.session_state["pending"]
            st.error(LIMIT_MESSAGE if is_limit_error(e) else FRIENDLY_ERROR)
            st.stop()
        del st.session_state["pending"]
        st.session_state["report"] = result.get(
            "report", "Research cancelled. No searches were used.")
        if answer == "yes":
            st.session_state["last_goal"] = goal
        st.rerun()

with st.sidebar:
    st.header("Watched topics")
    watches = list_watches()
    if not watches:
        st.caption("Nothing watched yet.")
    for wid, w_goal, last in watches:
        status = "due" if is_due(last) else f"checked {last}"
        st.write(f"👀 {w_goal} ({status})")
    if watches and st.button("Run due checks now"):
        try:
            with st.spinner("Re-checking watched topics..."):
                checked = run_due_watches()
            st.success(f"Re-checked {len(checked)} topic(s).")
        except Exception as e:
            log.error(f"Watch check failed: {e}")
            st.error(LIMIT_MESSAGE if is_limit_error(e) else FRIENDLY_ERROR)

    st.header("Past research")
    for rid, past_goal, when in list_research():
        if st.button(f"{past_goal} ({when})", key=f"r{rid}"):
            st.session_state["report"] = get_report(rid)
            st.session_state.pop("last_goal", None)

if "report" in st.session_state:
    st.markdown(st.session_state["report"].replace("\n", "  \n"))
    if "last_goal" in st.session_state:
        if st.button("👀 Watch this topic weekly"):
            add_watch(st.session_state["last_goal"])
            st.success("Added. AMOUR will re-check it every 7 days.")
