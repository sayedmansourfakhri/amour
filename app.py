import os
import time
from urllib.parse import urlparse
from uuid import uuid4

import streamlit as st

# On Streamlit Cloud the keys live in "Secrets"; copy them to environment variables
# BEFORE importing the agent files (they read the keys when they load).
try:
    for key in ["GOOGLE_API_KEY", "TAVILY_API_KEY", "APP_PASSWORD"]:
        if key in st.secrets:
            os.environ[key] = st.secrets[key]
except Exception:
    pass   # running on your PC with .env, no secrets file

from dotenv import load_dotenv
load_dotenv()
missing = [k for k in ["GOOGLE_API_KEY", "TAVILY_API_KEY"] if not os.getenv(k)]
if missing:
    st.error(f"Missing API key(s): {', '.join(missing)}. On your PC, check the .env file. "
             "Online, add them in Manage app → Settings → Secrets.")
    st.stop()

from langgraph.types import Command
from langgraph.checkpoint.memory import InMemorySaver

import agent_graph
import team_graph
import tool_graph
from memory import list_research, get_report, add_watch, list_watches, list_changes
from watcher import run_due_watches, is_due
from logger import log
from llm import is_limit_error, LIMIT_MESSAGE
from semantic import find_related
from evaluate import cited_numbers
from chat import ask
from export import make_docx, make_pdf, make_chart
from factcheck import check_report, confidence_label
from translate import to_urdu
from prices import goals_with_prices, price_history, latest_prices
import pandas as pd

FRIENDLY_ERROR = ("AMOUR hit a problem. Check your internet, or wait a minute "
                  "if you've used the free limit. Details are saved in amour.log.")

STEP_LABELS = {
    "search": "🔎 Searching the web",
    "check": "🛡️ Checking source quality",
    "replan": "🔁 Not enough good sources, planning new searches",
    "write": "✍️ Writing the report",
    "specialist": "👤 Specialist finished",
    "combine": "🧩 Combining the team's sections",
    "critic": "🧐 Critic reviewing and improving the report",
    "save": "💾 Saving to memory",
    "agent": "🤖 Agent thinking",
    "tools": "🛠️ Tool finished",
    "finalize": "📝 Formatting citations",
}
AGENT_NAMES = {k: v.split(":")[0] for k, v in team_graph.SPECIALISTS.items()}

st.set_page_config(page_title="AMOUR", page_icon="🔎", layout="wide")

# ---------------- Password (only if APP_PASSWORD is set, e.g. online) ----------------
if os.getenv("APP_PASSWORD") and not st.session_state.get("unlocked"):
    st.title("🔎 AMOUR")
    pw = st.text_input("Password", type="password")
    if pw == os.getenv("APP_PASSWORD"):
        st.session_state["unlocked"] = True
        st.rerun()
    st.stop()


@st.cache_resource
def get_agents():
    return {
        "single": agent_graph.builder.compile(checkpointer=InMemorySaver()),
        "team": team_graph.builder.compile(checkpointer=InMemorySaver()),
        "tools": tool_graph.builder.compile(checkpointer=InMemorySaver()),
    }


AGENTS = get_agents()


def show_error(e, what):
    log.error(f"{what} failed: {e}")
    st.error(LIMIT_MESSAGE if is_limit_error(e) else FRIENDLY_ERROR)


def run_with_live_progress(agent, answer, config):
    trace = []
    start = time.time()
    with st.status("AMOUR is working...", expanded=True) as status:
        for update in agent.stream(Command(resume=answer), config, stream_mode="updates"):
            for step, data in update.items():
                if step not in STEP_LABELS:
                    continue
                label = STEP_LABELS[step]
                if step == "specialist" and data:
                    label = f"👤 {AGENT_NAMES[data['sections'][0]['agent']]} finished"
                elif step == "agent" and data:
                    calls = data["messages"][0].tool_calls
                    label = ("🤖 Agent chose: " + ", ".join(
                        f"{c['name']}({list(c['args'].values())[0]!s:.50})" for c in calls)
                        if calls else "🤖 Agent decided it has enough and wrote the report")
                elif data and "sources" in data:
                    label += f" ({len(data['sources'])} sources)"
                seconds = round(time.time() - start, 1)
                st.write(f"{label} · {seconds}s")
                trace.append((label, seconds))
        status.update(label=f"Done in {round(time.time() - start)}s", state="complete",
                      expanded=False)
    final = agent.get_state(config).values
    if final.get("report"):
        with st.spinner("✅ Fact-checking every claim (runs on your PC, no Gemini calls)..."):
            final["factcheck"] = check_report(final["report"], final["sources"])
        final["display"] = final["report"]
        if st.session_state.get("language") == "اردو Urdu":
            with st.spinner("Translating to Urdu (1 Gemini call)..."):
                final["display"] = to_urdu(final["report"])
    final["seconds"] = round(time.time() - start)
    final["trace"] = trace
    return final


# ---------------- Header ----------------
st.title("🔎 AMOUR")
st.caption("Autonomous multi-agent business research · plans, searches in parallel, checks "
           "sources, writes, self-reviews and remembers")

research_tab, chat_tab, price_tab = st.tabs(["🔎 Research", "💬 Chat with your reports",
                                             "📈 Price tracker"])

with research_tab:
    goal = st.text_input("What do you want to research?",
                         placeholder="e.g. wholesale suppliers for phone cases in Pakistan")
    mode = st.radio(
        "Mode",
        ["⚡ Single agent (about 3 Gemini calls)", "👥 Agent team (about 5 Gemini calls, deeper)",
         "🛠️ Tool agent (AI picks its own tools, up to 6 calls)"],
        horizontal=True,
    )
    mode_key = {"⚡": "single", "👥": "team", "🛠": "tools"}[mode[0]]
    st.radio("Report language", ["English", "اردو Urdu"], horizontal=True, key="language",
             help="AMOUR researches and fact-checks in English, then translates (1 extra Gemini call).")

    # ----- Phase 1: plan -----
    if st.button("🧭 Make a plan", type="primary") and goal.strip():
        st.session_state["config"] = {"configurable": {"thread_id": str(uuid4())}}
        st.session_state["mode"] = mode_key
        try:
            with st.spinner("AMOUR is planning..." if mode_key == "single"
                            else "The Supervisor is choosing specialists..."):
                result = AGENTS[mode_key].invoke({"goal": goal}, st.session_state["config"])
            st.session_state["pending"] = result["__interrupt__"][0].value
            st.session_state.pop("result", None)
            st.session_state.pop("report", None)
        except Exception as e:
            show_error(e, f"Planning for '{goal}'")

    # ----- Phase 2: approve -----
    if "pending" in st.session_state:
        agent = AGENTS[st.session_state["mode"]]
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

        with st.container(border=True):
            pending = st.session_state["pending"]
            if pending.get("memory_used"):
                st.caption("🧠 The plan builds on what AMOUR learned in your past research.")
            if "tools" in pending:
                st.subheader("The Tool agent will decide its own steps")
                st.write("Tools it may use: " + ", ".join(f"`{t}`" for t in pending["tools"]))
                st.caption(f"At most {pending['max_steps']} Gemini calls. You'll see every choice live.")
            elif "team" in pending:
                st.subheader("The Supervisor picked this team")
                cols = st.columns(len(pending["team"]))
                for col, member in zip(cols, pending["team"]):
                    with col.container(border=True):
                        st.markdown(f"**👤 {AGENT_NAMES[member['agent']]}**")
                        for q in member["queries"]:
                            st.caption(f"🔎 {q}")
            else:
                st.subheader("AMOUR wants to run these searches")
                for i, q in enumerate(pending["queries"], start=1):
                    st.write(f"**{i}.** {q}")
            c1, c2, _ = st.columns([1, 1, 4])
            answer = None
            if c1.button("✅ Approve", type="primary"):
                answer = "yes"
            if c2.button("❌ Cancel"):
                answer = "no"

        if answer and not agent.get_state(st.session_state["config"]).next:
            del st.session_state["pending"]
            st.warning("That plan expired because the app restarted. Click Make a plan again.")
            answer = None
        if answer:
            try:
                final = run_with_live_progress(agent, answer, st.session_state["config"])
            except Exception as e:
                del st.session_state["pending"]
                show_error(e, f"Research for '{goal}'")
                st.stop()
            del st.session_state["pending"]
            if answer == "yes":
                st.session_state["result"] = final
                st.session_state["last_goal"] = goal
            else:
                st.session_state["report"] = "Research cancelled. No searches were used."
            st.rerun()

    # ----- Results -----
    if "result" in st.session_state:
        r = st.session_state["result"]
        report, sources = r["report"], r["sources"]
        display = r.get("display", report)
        urdu = display != report
        body = display.split("Sources:")[0]
        fc = r.get("factcheck", {"claims": [], "confidence": None})

        m1, m2, m3, m4, m5 = st.columns(5)
        m1.metric("Good sources", len(sources))
        m2.metric("Sources cited", f"{len(cited_numbers(report))}/{len(sources)}")
        m3.metric("Fact-check confidence",
                  f"{fc['confidence']}%" if fc["confidence"] is not None else "n/a",
                  confidence_label(fc["confidence"]), delta_color="off")
        m4.metric("Agents used", len(r.get("team", [])) or 1)
        m5.metric("Time", f"{r['seconds']}s")

        t1, t2, t5, t3, t4 = st.tabs(["📄 Report", "🔗 Sources", "✅ Fact-check", "📊 Chart",
                                      "🧭 How AMOUR worked"])
        with t1:
            if r.get("critic_notes"):
                with st.expander("🧐 What the Critic improved"):
                    for note in r["critic_notes"]:
                        st.write(f"• {note}")
            if urdu:
                st.markdown(f'<div dir="rtl" style="text-align:right;font-size:1.15em">\n\n'
                            f'{body}\n\n</div>', unsafe_allow_html=True)
            else:
                st.markdown(body.replace("\n", "  \n"))
            d1, d2, d3, d4 = st.columns(4)
            g = st.session_state["last_goal"]
            d1.download_button("⬇️ Word (.docx)", make_docx(g, display, sources),
                               file_name="amour_report.docx")
            d2.download_button("⬇️ PDF" + (" (English)" if urdu else ""), make_pdf(g, report, sources),
                               file_name="amour_report.pdf")
            d3.download_button("⬇️ Markdown", display, file_name="amour_report.md")
            if d4.button("👀 Watch weekly"):
                add_watch(g)
                st.success("Added. AMOUR will re-check it every 7 days.")
        with t2:
            cols = st.columns(2)
            for i, s in enumerate(sources, start=1):
                with cols[(i - 1) % 2].container(border=True):
                    st.markdown(f"**[{i}] {s['title']}**")
                    st.caption(urlparse(s["url"]).netloc.replace("www.", ""))
                    st.write(s["content"][:200] + "...")
                    st.markdown(f"[Open source ↗]({s['url']})")
        with t5:
            st.write("Each cited sentence was compared with the text of the source it cites, "
                     "using a local meaning model. Numbers in a claim must also appear in the source.")
            for c in fc["claims"]:
                icon = "✅" if c["supported"] else ("⚠️" if c["source"] else "❔")
                with st.expander(f"{icon} {c['claim'][:110]}  ·  match {c['score']}"):
                    if c["source"]:
                        st.caption(f"Closest text in source [{c['source']}]:")
                        st.write(c["evidence"])
                    else:
                        st.caption("No source text available to check this claim.")
        with t3:
            st.image(make_chart(report, sources))
        with t4:
            st.write("Each step the agents took, with the time since you clicked Approve:")
            for label, seconds in r["trace"]:
                st.write(f"• {label} · {seconds}s")

    elif "report" in st.session_state:
        st.markdown(st.session_state["report"].replace("\n", "  \n"))

# ---------------- Chat (RAG) ----------------
with chat_tab:
    st.caption("Ask questions about everything AMOUR has researched before. "
               "Each question uses 1 Gemini call.")
    if "chat" not in st.session_state:
        st.session_state["chat"] = []
    for role, text in st.session_state["chat"]:
        st.chat_message(role).markdown(text)
    question = st.text_input("Your question", placeholder="e.g. Which suppliers are in Lahore?",
                             key="chat_q")
    if st.button("💬 Ask") and question.strip():
        try:
            with st.spinner("Searching your reports..."):
                answer, excerpts = ask(question)
            if excerpts:
                answer += "\n\n---\n*Excerpts used:*\n\n" + "\n\n".join(
                    f"**[E{i}]** *({g})* {t}" for i, (t, g) in enumerate(excerpts, start=1))
            st.session_state["chat"] += [("user", question), ("assistant", answer)]
            st.rerun()
        except Exception as e:
            show_error(e, "Chat")

# ---------------- Price tracker ----------------
with price_tab:
    st.caption("AMOUR saves every price it finds in a report. Watch a topic weekly to build a "
               "price history over time. (No Gemini calls.)")
    goals = goals_with_prices()
    if not goals:
        st.info("No prices found yet. Research something with prices, e.g. "
                "'phone case wholesale prices in Pakistan'.")
    else:
        chosen = st.selectbox("Topic", goals)
        currency = st.radio("Currency", ["PKR", "USD"], horizontal=True)
        history = price_history(chosen, currency)
        if history:
            df = pd.DataFrame(history).set_index("date")
            st.line_chart(df, y=["lowest", "typical", "highest"])
            st.caption(f"{len(history)} research run(s). 'Typical' is the median price found in each run.")
        else:
            st.caption(f"No {currency} prices for this topic.")
        st.subheader("Prices found in the latest report")
        st.dataframe(pd.DataFrame(latest_prices(chosen), columns=["Item", "Price", "Currency", "Found"]),
                     hide_index=True)

# ---------------- Sidebar ----------------
with st.sidebar:
    st.header("👀 Watched topics")
    watches = list_watches()
    if not watches:
        st.caption("Nothing watched yet.")
    for wid, w_goal, last in watches:
        status = "due" if is_due(last) else f"checked {last}"
        st.write(f"• {w_goal} ({status})")
    if watches and st.button("Run due checks now"):
        try:
            with st.spinner("Re-checking watched topics..."):
                checked = run_due_watches()
            st.success(f"Re-checked {len(checked)} topic(s).")
        except Exception as e:
            show_error(e, "Watch check")

    st.header("🔔 What changed")
    changes = list_changes()
    if not changes:
        st.caption("Weekly checks will show changes here.")
    for c_goal, summary, when in changes:
        with st.expander(f"{c_goal} ({when})"):
            st.markdown(summary)

    st.header("🗂️ Past research")
    for rid, past_goal, when in list_research():
        if st.button(f"{past_goal} ({when})", key=f"r{rid}"):
            st.session_state["report"] = get_report(rid)
            st.session_state.pop("result", None)
            st.session_state.pop("last_goal", None)
