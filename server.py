"""AMOUR web app: a custom interface on top of the same agents the Streamlit app uses.

Run with run_web.bat (or: python server.py) and open http://127.0.0.1:8600
The backend is plain Starlette + Uvicorn (FastAPI is built on the same two libraries).
"""
import hashlib
import hmac
import json
import os
import re
import threading
import time
import webbrowser
from pathlib import Path
from urllib.parse import parse_qs
from uuid import uuid4

from dotenv import load_dotenv

ROOT = Path(__file__).resolve().parent
os.chdir(ROOT)                      # amour.db and chroma_db live next to this file
load_dotenv()

from langgraph.checkpoint.memory import InMemorySaver
from langgraph.types import Command
from starlette.applications import Starlette
from starlette.middleware import Middleware
from starlette.middleware.base import BaseHTTPMiddleware
from starlette.responses import (FileResponse, HTMLResponse, JSONResponse, RedirectResponse, Response,
                                 StreamingResponse)
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

import agent_graph
import team_graph
import tool_graph
from chat import ask
from evaluate import DEMOS, cited_numbers
from export import make_docx, make_pdf
from factcheck import check_report, confidence_label
from llm import LIMIT_MESSAGE, is_limit_error
from logger import log
from memory import add_watch, get_report, list_changes, list_research, list_watches
from prices import goals_with_prices, latest_prices, price_history
from semantic import find_related
from translate import to_urdu
from watcher import is_due, run_due_watches

# On Render (or any host) PORT is set for us and the app must listen on all addresses.
ONLINE = "PORT" in os.environ
HOST, PORT = ("0.0.0.0", int(os.environ["PORT"])) if ONLINE else ("127.0.0.1", 8600)
PASSWORD = os.getenv("APP_PASSWORD", "")
COOKIE = "amour_auth"
FRIENDLY_ERROR = ("AMOUR hit a problem. Check your internet, or wait a minute if you've used "
                  "the free limit. Details are saved in amour.log.")

AGENTS = {
    "single": agent_graph.builder.compile(checkpointer=InMemorySaver()),
    "team": team_graph.builder.compile(checkpointer=InMemorySaver()),
    "tools": tool_graph.builder.compile(checkpointer=InMemorySaver()),
}
AGENT_NAMES = {k: v.split(":")[0] for k, v in team_graph.SPECIALISTS.items()}

# step name -> (stage shown in the pipeline, text shown in the live log)
STEPS = {
    "search": ("search", "Searching the web"),
    "check": ("check", "Checking source quality"),
    "replan": ("search", "Not enough good sources, planning new searches"),
    "write": ("write", "Writing the report"),
    "specialist": ("search", "Specialist finished"),
    "combine": ("write", "Combining the team's sections"),
    "critic": ("critic", "Critic reviewing and improving the report"),
    "save": ("save", "Saving to memory"),
    "agent": ("search", "Agent thinking"),
    "tools": ("search", "Tool finished"),
    "finalize": ("write", "Formatting citations"),
}


def error_message(e, what):
    log.error(f"{what} failed: {e}")
    return LIMIT_MESSAGE if is_limit_error(e) else FRIENDLY_ERROR


def parse_sources(report):
    """Old saved reports only have text, so rebuild the sources list from 'Sources:' lines."""
    sources = []
    for line in report.partition("Sources:")[2].splitlines():
        m = re.match(r"\s*\[(\d+)\]\s*(.*?)\s+-\s+(https?://\S+)\s*$", line)
        if m:
            sources.append({"title": m.group(2), "url": m.group(3), "content": ""})
    return sources


# ---------------- password (only when APP_PASSWORD is set, e.g. online) ----------------

def auth_token():
    return hmac.new(PASSWORD.encode(), b"amour-web", hashlib.sha256).hexdigest()


LOGIN_PAGE = """<!doctype html><html lang="en"><meta charset="utf-8"><meta name="viewport" content="width=device-width,initial-scale=1">
<title>AMOUR · Sign in</title><link href="https://fonts.googleapis.com/css2?family=Fraunces:opsz,wght@9..144,600&family=Inter:wght@400;600&display=swap" rel="stylesheet">
<style>body{margin:0;min-height:100vh;display:grid;place-items:center;font-family:Inter,system-ui,sans-serif;color:#17142A;
background:radial-gradient(60% 60% at 80% 0%,rgba(18,165,148,.45),transparent 60%),radial-gradient(60% 70% at 0% 100%,rgba(139,112,255,.6),transparent 60%),#2B1C7A}
form{background:#fff;padding:36px;border-radius:22px;width:min(380px,90vw);box-shadow:0 30px 60px -20px rgba(0,0,0,.5)}
.mark{width:46px;height:46px;border-radius:13px;display:grid;place-items:center;color:#fff;font:700 24px Fraunces,Georgia;background:linear-gradient(135deg,#8B70FF,#6C4CF1 50%,#12A594)}
h1{font:600 26px Fraunces,Georgia;margin:16px 0 4px}p{color:#8A869B;margin:0 0 22px;font-size:14px}
input{width:100%;box-sizing:border-box;padding:12px 14px;border:1px solid #E7E3DA;border-radius:12px;font:inherit;outline:none}
input:focus{border-color:#6C4CF1;box-shadow:0 0 0 4px rgba(108,76,241,.15)}
button{margin-top:14px;width:100%;padding:12px;border:none;border-radius:12px;color:#fff;font:600 15px Inter;cursor:pointer;background:linear-gradient(135deg,#7B5CFF,#5536E0)}
.err{color:#E0484E;font-size:13px;margin-top:10px}</style>
<form method="post" action="/login"><div class="mark">A</div><h1>AMOUR</h1><p>Research agents · enter the password to continue</p>
<input type="password" name="password" placeholder="Password" autofocus required><button>Sign in</button>{error}</form></html>"""


async def login(request):
    if request.method == "POST":
        form = parse_qs((await request.body()).decode())   # no python-multipart needed
        typed = form.get("password", [""])[0]
        if PASSWORD and hmac.compare_digest(typed.encode(), PASSWORD.encode()):
            res = RedirectResponse("/", status_code=303)
            res.set_cookie(COOKIE, auth_token(), max_age=60 * 60 * 24 * 30, httponly=True,
                           samesite="lax", secure=ONLINE)
            return res
        return HTMLResponse(LOGIN_PAGE.replace("{error}", '<div class="err">Wrong password.</div>'), 401)
    return HTMLResponse(LOGIN_PAGE.replace("{error}", ""))


class PasswordGate(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        if (not PASSWORD or request.url.path in ("/login", "/healthz")
                or hmac.compare_digest(request.cookies.get(COOKIE, ""), auth_token())):
            return await call_next(request)
        if request.url.path.startswith("/api/"):
            return JSONResponse({"error": "Please sign in again."}, 401)
        return RedirectResponse("/login", status_code=303)


async def healthz(request):
    return JSONResponse({"ok": True})


# ---------------- pages ----------------

async def home(request):
    return FileResponse(ROOT / "web" / "index.html")


# ---------------- API ----------------

async def overview(request):
    watches = [{"id": w, "goal": g, "last": last, "due": is_due(last)} for w, g, last in list_watches()]
    return JSONResponse({
        "research": [{"id": i, "goal": g, "when": w} for i, g, w in list_research()],
        "watches": watches,
        "changes": [{"goal": g, "summary": s, "when": w} for g, s, w in list_changes()],
        "price_topics": goals_with_prices(),
        "demos": list(DEMOS.values()),
    })


async def plan(request):
    body = await request.json()
    goal, mode = body.get("goal", "").strip(), body.get("mode", "single")
    if not goal or mode not in AGENTS:
        return JSONResponse({"error": "Type what you want to research first."}, 400)
    config = {"configurable": {"thread_id": str(uuid4())}}
    try:
        result = AGENTS[mode].invoke({"goal": goal}, config)
        pending = result["__interrupt__"][0].value
    except Exception as e:
        return JSONResponse({"error": error_message(e, f"Planning for '{goal}'")}, 500)
    for member in pending.get("team", []):
        member["name"] = AGENT_NAMES.get(member["agent"], member["agent"])
    try:
        related = [{"id": i, "goal": g, "distance": d} for i, g, d in find_related(goal)]
    except Exception:
        related = []
    return JSONResponse({"thread": config["configurable"]["thread_id"], "mode": mode,
                         "pending": pending, "related": related})


def run_stream(mode, thread, answer, language):
    """Yields one JSON line per step, then the finished result."""
    agent = AGENTS[mode]
    config = {"configurable": {"thread_id": thread}}
    start = time.time()

    def line(**data):
        return json.dumps(data, ensure_ascii=False) + "\n"

    if not agent.get_state(config).next:
        yield line(type="error", message="That plan expired because the app restarted. Make a plan again.")
        return
    trace = []
    try:
        for update in agent.stream(Command(resume=answer), config, stream_mode="updates"):
            for step, data in update.items():
                if step not in STEPS:
                    continue
                stage, label = STEPS[step]
                if step == "specialist" and data:
                    label = f"{AGENT_NAMES[data['sections'][0]['agent']]} finished"
                elif step == "agent" and data:
                    calls = data["messages"][0].tool_calls
                    label = ("Agent chose: " + ", ".join(
                        f"{c['name']}({str(list(c['args'].values())[0])[:50]})" for c in calls)
                        if calls else "Agent decided it has enough and wrote the report")
                elif data and "sources" in data:
                    label += f" ({len(data['sources'])} sources)"
                seconds = round(time.time() - start, 1)
                trace.append({"label": label, "seconds": seconds, "stage": stage})
                yield line(type="step", stage=stage, label=label, seconds=seconds)
        final = agent.get_state(config).values
        if answer != "yes" or not final.get("report"):
            yield line(type="cancelled")
            return
        report, sources = final["report"], final["sources"]
        yield line(type="step", stage="factcheck", label="Fact-checking every claim on your PC",
                   seconds=round(time.time() - start, 1))
        fc = check_report(report, sources)
        display = report
        if language == "ur":
            yield line(type="step", stage="factcheck", label="Translating to Urdu",
                       seconds=round(time.time() - start, 1))
            display = to_urdu(report)
        yield line(type="result", report=report, display=display, urdu=language == "ur",
                   sources=sources, factcheck=fc, confidence_label=confidence_label(fc["confidence"]),
                   critic_notes=final.get("critic_notes", []),
                   team=[{"agent": t["agent"], "name": AGENT_NAMES.get(t["agent"], t["agent"])}
                         for t in final.get("team", [])],
                   cited=sorted(cited_numbers(report)), seconds=round(time.time() - start),
                   trace=trace)
    except Exception as e:
        yield line(type="error", message=error_message(e, "Research"))


async def run(request):
    body = await request.json()
    mode = body.get("mode")
    if mode not in AGENTS or not body.get("thread"):
        return JSONResponse({"error": "Make a plan first."}, 400)
    answer = "yes" if body.get("answer") == "yes" else "no"
    return StreamingResponse(run_stream(mode, body["thread"], answer, body.get("language", "en")),
                             media_type="application/x-ndjson")


async def report(request):
    rid = int(request.path_params["rid"])
    goal = next((g for i, g, _ in list_research() if i == rid), "")
    text = get_report(rid)
    return JSONResponse({"id": rid, "goal": goal, "report": text, "sources": parse_sources(text),
                         "cited": sorted(cited_numbers(text))})


async def chat(request):
    question = (await request.json()).get("question", "").strip()
    if not question:
        return JSONResponse({"error": "Type a question."}, 400)
    try:
        answer, excerpts = ask(question)
    except Exception as e:
        return JSONResponse({"error": error_message(e, "Chat")}, 500)
    return JSONResponse({"answer": answer, "excerpts": [{"text": t, "goal": g} for t, g in excerpts]})


async def prices(request):
    goal = request.query_params.get("goal", "")
    currency = request.query_params.get("currency", "PKR")
    return JSONResponse({
        "history": price_history(goal, currency),
        "latest": [{"item": i, "amount": a, "currency": c, "found": f} for i, a, c, f in latest_prices(goal)],
    })


async def watch(request):
    goal = (await request.json()).get("goal", "").strip()
    if goal:
        add_watch(goal)
    return JSONResponse({"ok": bool(goal)})


async def run_watches(request):
    try:
        done = run_due_watches()
    except Exception as e:
        return JSONResponse({"error": error_message(e, "Watch check")}, 500)
    return JSONResponse({"checked": len(done)})


async def export(request):
    fmt = request.path_params["fmt"]
    body = await request.json()
    goal, text, sources = body.get("goal", "AMOUR report"), body.get("report", ""), body.get("sources", [])
    if fmt == "docx":
        data = make_docx(goal, text, sources)
        media = "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif fmt == "pdf":
        data = make_pdf(goal, text, sources)
        media = "application/pdf"
    else:
        return JSONResponse({"error": "Unknown format."}, 400)
    if hasattr(data, "getvalue"):
        data = data.getvalue()
    return Response(bytes(data), media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="amour_report.{fmt}"'})


app = Starlette(middleware=[Middleware(PasswordGate)], routes=[
    Route("/", home),
    Route("/login", login, methods=["GET", "POST"]),
    Route("/healthz", healthz),
    Route("/api/overview", overview),
    Route("/api/plan", plan, methods=["POST"]),
    Route("/api/run", run, methods=["POST"]),
    Route("/api/report/{rid:int}", report),
    Route("/api/chat", chat, methods=["POST"]),
    Route("/api/prices", prices),
    Route("/api/watch", watch, methods=["POST"]),
    Route("/api/watch/run", run_watches, methods=["POST"]),
    Route("/api/export/{fmt}", export, methods=["POST"]),
    Mount("/web", StaticFiles(directory=ROOT / "web"), name="web"),
])


if __name__ == "__main__":
    import uvicorn
    url = f"http://{HOST}:{PORT}"
    print(f"AMOUR is starting at {url}")
    if not ONLINE:
        threading.Timer(2.5, lambda: webbrowser.open(url)).start()
    uvicorn.run(app, host=HOST, port=PORT, log_level="warning")
