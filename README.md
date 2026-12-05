<p align="center">
  <img src="web/logo.svg" width="72" alt="AMOUR logo">
</p>

<h1 align="center">AMOUR</h1>
<p align="center"><b>An autonomous multi-agent system for business market and opportunity research</b></p>

<p align="center">
  <a href="https://amour-brlt.onrender.com"><b>Live demo</b></a> ·
  <a href="Project%20Documentation/AMOUR_Final_Report.pdf">Final report (PDF)</a> ·
  <a href="Project%20Documentation/AI%20LAB%20Proposal.pdf">Proposal</a>
</p>

![AMOUR landing page](docs/screenshots/landing.png)

Ask a business question in plain English, like *"compare wholesale suppliers of phone cases in Pakistan"*. AMOUR plans the searches, waits for your approval, searches the web, throws out weak sources, writes a cited report, has a critic agent review it, and fact-checks every cited sentence against the page it came from. A run takes about 30 seconds.

Built for the Artificial Intelligence Lab (AIL 201) at Bahria University, Islamabad.

## What it does

- **Three research modes.** *Quick* runs a fixed LangGraph pipeline. *Team* has a supervisor send 2 or 3 specialists (market, suppliers, pricing, content) to research in parallel. *Explorer* lets Gemini pick its own tools: web search, page reading and a safe calculator.
- **You approve first.** The agent pauses after planning, and nothing is searched until you say yes.
- **Source checker.** Social media results are dropped. If fewer than 6 good sources remain, the agent re-plans and searches again.
- **Critic agent.** A second pass removes uncited or vague claims before you see the report.
- **Local fact-checker.** Each cited sentence is compared with its source using an embedding model on the server, with no extra API calls.
- **Memory.** SQLite stores every report, and ChromaDB finds related past research so new plans build on it.
- **Ask your reports.** Chat with everything AMOUR has learned. Answers quote the excerpts they used.
- **Urdu reports, price tracker, weekly watchlist,** and Word, PDF and Markdown export.
- **Web app** with guest mode, free accounts, share links, and light and dark themes.

![A finished report](docs/screenshots/report.png)

## How it works

![Research workflow](docs/workflow.png)

![System architecture](docs/architecture.png)

## Results

| Task | Sources cited, before | Sources cited, after | Time, before | Time, after |
| --- | --- | --- | --- | --- |
| Amazon product research | 9 of 11 | 10 of 10 | 26 s | 32 s |
| Wholesale supplier comparison | 8 of 9 | 7 of 7 | 37 s | 29 s |
| Content ideas | 7 of 14 | 6 of 6 | 63 s | 30 s |

One change to the writer prompt took citation coverage from 71% to 100%. All 21 automated tests pass.

## Run it on your PC

1. Create a `.env` file in the project folder:
   ```
   GOOGLE_API_KEY=your-gemini-key
   TAVILY_API_KEY=your-tavily-key
   ```
2. Install the requirements into a virtual environment:
   ```
   python -m venv venv
   venv\Scripts\activate
   pip install -r requirements.txt
   ```
3. Start the web app with `run_web.bat` (or `python server.py`) and open http://127.0.0.1:8600.
   The Streamlit version runs with `run_app.bat` at http://localhost:8501.
4. Run the tests with `python -m pytest`, and the evaluation with `python evaluate.py`.

On your own PC there are no daily limits and every saved report is visible.

## Tech stack

Python · LangGraph and LangChain · Google Gemini · Tavily · SQLite · ChromaDB · Starlette and Uvicorn · Streamlit · Chart.js · pytest · Render

## Project structure

| File | Purpose |
| --- | --- |
| `agent_graph.py` | Quick mode: plan, approve, search, check, write, critic, save |
| `team_graph.py` | Team mode: supervisor and parallel specialists |
| `tool_graph.py`, `tools.py` | Explorer mode and its tools |
| `planner.py`, `searcher.py`, `writer.py`, `checker.py`, `critic.py` | Shared building blocks |
| `memory.py`, `semantic.py` | SQLite storage and ChromaDB memory |
| `factcheck.py`, `prices.py`, `translate.py`, `chat.py` | Fact-checker, price tracker, Urdu, chat |
| `watcher.py`, `changes.py` | Weekly re-checks and change summaries |
| `server.py`, `accounts.py`, `web/` | Web app, accounts and guest limits |
| `app.py`, `ui.py` | Streamlit app |
| `evaluate.py`, `tests/` | Evaluation and automated tests |

## Team

- **Mansour Fakhri**
- **Usman Tariq**

Supervised by Abdul Rahman, Department of Computer Science, Bahria University, Islamabad E-8 Campus.
