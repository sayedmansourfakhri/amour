"""AMOUR's look: custom theme, hero header, feature cards and interactive charts.

Everything visual lives here so app.py stays about the agents.
"""
from collections import Counter
from html import escape
from urllib.parse import urlparse

import altair as alt
import pandas as pd
import streamlit as st

from export import citation_counts

ACCENT = "#6C4CF1"
ACCENT_2 = "#22B8CF"
INK = "#1E1B2E"

CSS = """
<style>
@import url('https://fonts.googleapis.com/css2?family=Plus+Jakarta+Sans:wght@400;500;600;700;800&display=swap');

:root {
  --accent: #6C4CF1;
  --accent-2: #22B8CF;
  --ink: #1E1B2E;
  --sub: #5B5675;
  --line: #E6E1FA;
  --card: #FFFFFF;
  --soft: #F6F4FF;
  --shadow: 0 1px 2px rgba(30,27,46,.04), 0 8px 24px rgba(108,76,241,.08);
}

html, body, [class*="css"], .stMarkdown, button, input, textarea, select {
  font-family: 'Plus Jakarta Sans', system-ui, -apple-system, 'Segoe UI', sans-serif !important;
}

/* Page background: soft wash of colour at the top */
[data-testid="stAppViewContainer"] {
  background:
    radial-gradient(1200px 420px at 10% -10%, rgba(108,76,241,.10), transparent 60%),
    radial-gradient(900px 380px at 95% -5%, rgba(34,184,207,.10), transparent 60%),
    #FBFAFF;
}
[data-testid="stHeader"] { background: transparent; }
.block-container { padding-top: 2.2rem; max-width: 1200px; }

/* Hero */
.amour-hero {
  position: relative; overflow: hidden;
  border-radius: 22px; padding: 30px 34px; margin-bottom: 18px;
  background: linear-gradient(120deg, #4B2FD6 0%, #6C4CF1 45%, #22B8CF 120%);
  color: #fff; box-shadow: 0 18px 40px rgba(76,47,214,.25);
}
.amour-hero::after {
  content: ""; position: absolute; right: -60px; top: -60px; width: 260px; height: 260px;
  border-radius: 50%; background: rgba(255,255,255,.10);
}
.amour-hero::before {
  content: ""; position: absolute; right: 120px; bottom: -90px; width: 200px; height: 200px;
  border-radius: 50%; background: rgba(255,255,255,.07);
}
.amour-hero h1 {
  color: #fff !important; font-size: 2.3rem; font-weight: 800; letter-spacing: -.02em;
  margin: 0 0 4px 0; padding: 0;
}
.amour-hero p { margin: 0; opacity: .92; font-size: 1.02rem; max-width: 760px; }
.amour-chips { margin-top: 14px; display: flex; flex-wrap: wrap; gap: 8px; }
.amour-chip {
  background: rgba(255,255,255,.16); border: 1px solid rgba(255,255,255,.28);
  padding: 4px 12px; border-radius: 999px; font-size: .82rem; font-weight: 600;
  backdrop-filter: blur(4px);
}

/* Tabs as pills (Streamlit 1.68 uses role=tablist / data-testid=stTab) */
.stTabs [role="tablist"] {
  gap: 6px; background: var(--soft); padding: 6px; border-radius: 14px;
  border: 1px solid var(--line); width: fit-content; max-width: 100%;
}
.stTabs [role="tablist"]::after, .stTabs [role="tablist"]::before { display: none !important; }
.stTabs [data-testid="stTab"] {
  height: auto; padding: 8px 16px; border-radius: 10px; color: var(--sub);
  background: transparent; border: none !important;
}
.stTabs [data-testid="stTab"] p { font-weight: 600; }
.stTabs [data-testid="stTab"][aria-selected="true"] {
  background: #fff !important; box-shadow: 0 2px 8px rgba(108,76,241,.15);
}
.stTabs [data-testid="stTab"][aria-selected="true"] p { color: var(--accent) !important; }
.stTabs [data-testid="stTab"]::after { display: none !important; }

/* Cards: bordered containers, metrics, expanders */
[data-testid="stVerticalBlockBorderWrapper"]:has(> div > [data-testid="stVerticalBlock"]) {
  border-radius: 16px;
}
div[data-testid="stVerticalBlockBorderWrapper"] {
  border-color: var(--line) !important; background: var(--card); box-shadow: var(--shadow);
}
[data-testid="stMetric"] {
  background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 14px 16px; box-shadow: var(--shadow);
}
[data-testid="stMetricLabel"] p { color: var(--sub); font-weight: 600; font-size: .85rem; }
[data-testid="stMetricValue"] { color: var(--ink); font-weight: 800; }
[data-testid="stExpander"] details {
  border-radius: 14px; border-color: var(--line); background: var(--card);
}

/* Inputs */
.stTextInput input, .stSelectbox [data-baseweb="select"] > div {
  border-radius: 12px !important; border-color: var(--line) !important; background: #fff;
}
.stTextInput input:focus { border-color: var(--accent) !important;
  box-shadow: 0 0 0 3px rgba(108,76,241,.15) !important; }

/* Buttons */
.stButton button, .stDownloadButton button {
  border-radius: 12px; font-weight: 600; border: 1px solid var(--line);
  transition: transform .12s ease, box-shadow .12s ease;
}
.stButton button:hover, .stDownloadButton button:hover {
  transform: translateY(-1px); box-shadow: 0 6px 16px rgba(108,76,241,.15);
  border-color: var(--accent); color: var(--accent);
}
[data-testid="stBaseButton-primary"] {
  background: linear-gradient(120deg, #5A3BE8, #6C4CF1 60%, #8B6CFF) !important;
  border: none !important; color: #fff !important;
  box-shadow: 0 8px 18px rgba(108,76,241,.30);
}
[data-testid="stBaseButton-primary"]:hover { color: #fff !important; }

/* Sidebar */
[data-testid="stSidebar"] {
  background: linear-gradient(180deg, #1E1B2E 0%, #2A2342 100%);
}
[data-testid="stSidebar"] * { color: #E9E6F7; }
[data-testid="stSidebar"] h2 {
  font-size: .78rem !important; text-transform: uppercase; letter-spacing: .12em;
  color: #A99CF5 !important; margin-top: 1.2rem;
}
[data-testid="stSidebar"] .stButton button {
  background: rgba(255,255,255,.06); border: 1px solid rgba(255,255,255,.10);
  text-align: left; justify-content: flex-start; width: 100%;
}
[data-testid="stSidebar"] .stButton button:hover {
  background: rgba(108,76,241,.35); color: #fff; border-color: transparent;
}
[data-testid="stSidebar"] [data-testid="stExpander"] details {
  background: rgba(255,255,255,.05); border-color: rgba(255,255,255,.10);
}

/* Feature cards and small widgets */
.amour-grid { display: grid; grid-template-columns: repeat(auto-fit, minmax(180px, 1fr));
  gap: 14px; margin: 6px 0 4px; }
.amour-card {
  background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 18px; box-shadow: var(--shadow);
}
.amour-card .icon {
  width: 40px; height: 40px; border-radius: 12px; display: grid; place-items: center;
  font-size: 1.25rem; background: var(--soft); margin-bottom: 10px;
}
.amour-card b { display: block; color: var(--ink); margin-bottom: 4px; }
.amour-card span { color: var(--sub); font-size: .9rem; line-height: 1.45; }
.amour-section { font-weight: 800; color: var(--ink); font-size: 1.05rem; margin: 18px 0 6px; }

.amour-gauge { background: var(--card); border: 1px solid var(--line); border-radius: 16px;
  padding: 16px 18px; box-shadow: var(--shadow); margin-bottom: 12px; }
.amour-gauge .top { display: flex; justify-content: space-between; font-weight: 700;
  color: var(--ink); margin-bottom: 8px; }
.amour-gauge .bar { height: 12px; border-radius: 999px; background: #EEEAFD; overflow: hidden; }
.amour-gauge .fill { height: 100%; border-radius: 999px; }
.amour-gauge .legend { display: flex; gap: 16px; margin-top: 10px; color: var(--sub);
  font-size: .86rem; flex-wrap: wrap; }

.amour-source { border-left: 4px solid var(--accent); }
.amour-source .site { display: inline-block; font-size: .75rem; font-weight: 700;
  color: var(--accent); background: var(--soft); padding: 2px 10px; border-radius: 999px;
  margin-bottom: 6px; }

.amour-steps { position: relative; margin-left: 8px; padding-left: 22px;
  border-left: 2px dashed var(--line); }
.amour-step { position: relative; margin: 0 0 12px; }
.amour-step::before { content: ""; position: absolute; left: -29px; top: 5px; width: 12px;
  height: 12px; border-radius: 50%; background: var(--accent);
  box-shadow: 0 0 0 4px rgba(108,76,241,.15); }
.amour-step small { color: var(--sub); margin-left: 6px; }
</style>
"""


def apply_theme():
    st.markdown(CSS, unsafe_allow_html=True)


def hero():
    chips = ["🧭 Plans its own searches", "👥 Agent team", "🛡️ Source checks",
             "✅ Local fact-check", "🧠 Remembers past research", "اردو Urdu reports"]
    st.markdown(
        '<div class="amour-hero"><h1>🔎 AMOUR</h1>'
        "<p>Autonomous multi-agent business research. It plans, searches in parallel, checks "
        "sources, writes, reviews its own work and remembers what it learned.</p>"
        '<div class="amour-chips">' + "".join(f'<span class="amour-chip">{c}</span>' for c in chips)
        + "</div></div>",
        unsafe_allow_html=True,
    )


def cards(items):
    """items: list of (icon, title, text)."""
    st.markdown(
        '<div class="amour-grid">' + "".join(
            f'<div class="amour-card"><div class="icon">{i}</div><b>{escape(t)}</b>'
            f"<span>{escape(x)}</span></div>" for i, t, x in items) + "</div>",
        unsafe_allow_html=True,
    )


def welcome():
    st.markdown('<div class="amour-section">How it works</div>', unsafe_allow_html=True)
    cards([
        ("⚡", "Single agent", "Fastest. Plans a few searches, writes a cited report. About 3 Gemini calls."),
        ("👥", "Agent team", "A Supervisor picks specialists who research in parallel, then a Critic improves it."),
        ("🛠️", "Tool agent", "The AI chooses its own tools step by step. You see every choice live."),
        ("✅", "Checked, not guessed", "Every cited sentence is matched against its source on your PC."),
    ])


def confidence_gauge(claims, confidence, label):
    supported = sum(1 for c in claims if c["supported"])
    weak = sum(1 for c in claims if not c["supported"] and c["source"])
    unchecked = len(claims) - supported - weak
    pct = confidence or 0
    color = "#2FB57A" if pct >= 75 else "#F2A93B" if pct >= 50 else "#E5484D"
    shown = f"{confidence}%" if confidence is not None else "n/a"
    st.markdown(
        f'<div class="amour-gauge"><div class="top"><span>Fact-check confidence · {escape(label or "")}'
        f"</span><span>{shown}</span></div>"
        f'<div class="bar"><div class="fill" style="width:{pct}%;background:{color}"></div></div>'
        f'<div class="legend"><span>✅ {supported} supported</span><span>⚠️ {weak} weak match</span>'
        f"<span>❔ {unchecked} no source text</span></div></div>",
        unsafe_allow_html=True,
    )


def source_card(i, source):
    site = urlparse(source["url"]).netloc.replace("www.", "")
    with st.container(border=True):
        st.markdown(f'<span class="site">[{i}] {escape(site)}</span>', unsafe_allow_html=True)
        st.markdown(f"**{source['title']}**")
        st.caption(source["content"][:200] + "...")
        st.markdown(f"[Open source ↗]({source['url']})")


def steps_timeline(trace):
    st.markdown(
        '<div class="amour-steps">' + "".join(
            f'<div class="amour-step">{escape(label)}<small>{seconds}s</small></div>'
            for label, seconds in trace) + "</div>",
        unsafe_allow_html=True,
    )


def _style(chart):
    return (chart.configure_view(strokeWidth=0)
            .configure_axis(labelColor="#5B5675", titleColor="#5B5675", gridColor="#EEEAFD",
                            domainColor="#E6E1FA", labelFont="Plus Jakarta Sans",
                            titleFont="Plus Jakarta Sans")
            .configure_legend(labelColor="#5B5675", titleColor="#5B5675", orient="top"))


def citation_chart(report, sources):
    """Interactive bar chart: how often the report cited each website."""
    per_site = Counter()
    for n, c in citation_counts(report).items():
        if 1 <= n <= len(sources):
            per_site[urlparse(sources[n - 1]["url"]).netloc.replace("www.", "")] += c
    if not per_site:
        st.info("The report has no citations to chart.")
        return
    df = pd.DataFrame(per_site.most_common(10), columns=["Website", "Citations"])
    bars = alt.Chart(df).mark_bar(cornerRadiusEnd=8, height=22).encode(
        x=alt.X("Citations:Q", title="Times cited in the report", axis=alt.Axis(tickMinStep=1)),
        y=alt.Y("Website:N", sort="-x", title=None),
        color=alt.Color("Citations:Q", scale=alt.Scale(range=["#B9A9FF", ACCENT]), legend=None),
        tooltip=["Website", "Citations"],
    )
    labels = bars.mark_text(align="left", dx=6, color=INK, fontWeight="bold").encode(
        text="Citations:Q", color=alt.value(INK))
    st.markdown('<div class="amour-section">Which websites the report relied on</div>',
                unsafe_allow_html=True)
    st.altair_chart(_style((bars + labels).properties(height=max(160, 34 * len(df)))),
                    width="stretch")


def price_chart(history, currency):
    """Shaded lowest–highest band with the typical (median) price as a line."""
    df = pd.DataFrame(history)
    df["date"] = pd.to_datetime(df["date"], errors="coerce").fillna(pd.Timestamp.today())
    base = alt.Chart(df).encode(x=alt.X("date:T", title=None))
    band = base.mark_area(opacity=.18, color=ACCENT).encode(
        y=alt.Y("lowest:Q", title=f"Price ({currency})"), y2="highest:Q")
    line = base.mark_line(color=ACCENT, strokeWidth=3, point=alt.OverlayMarkDef(
        filled=True, size=70, color=ACCENT)).encode(
        y="typical:Q",
        tooltip=[alt.Tooltip("date:T", title="Date"),
                 alt.Tooltip("lowest:Q", title="Lowest", format=",.0f"),
                 alt.Tooltip("typical:Q", title="Typical", format=",.0f"),
                 alt.Tooltip("highest:Q", title="Highest", format=",.0f")])
    edges = alt.layer(
        base.mark_line(color=ACCENT_2, strokeDash=[4, 4]).encode(y="lowest:Q"),
        base.mark_line(color="#F2A93B", strokeDash=[4, 4]).encode(y="highest:Q"),
    )
    st.altair_chart(_style((band + edges + line).properties(height=320)), width="stretch")
