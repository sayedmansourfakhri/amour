import streamlit as st
from agent_graph import amour
from memory import list_research, get_report

st.set_page_config(page_title="AMOUR", page_icon="🔎")
st.title("🔎 AMOUR")
st.caption("Autonomous business and market research agent")

goal = st.text_input("What do you want to research?",
                     placeholder="e.g. wholesale suppliers for phone cases in Pakistan")

if st.button("Run research") and goal.strip():
    with st.spinner("AMOUR is planning, searching and writing..."):
        result = amour.invoke({"goal": goal})
    st.session_state["report"] = result["report"]
    st.success("Done! Saved to memory.")

with st.sidebar:
    st.header("Past research")
    for rid, past_goal, when in list_research():
        if st.button(f"{past_goal} ({when})", key=f"r{rid}"):
            st.session_state["report"] = get_report(rid)

if "report" in st.session_state:
    st.markdown(st.session_state["report"].replace("\n", "  \n"))