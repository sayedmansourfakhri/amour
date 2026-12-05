"""AMOUR web app: landing page, guest mode, accounts and the research workspace.

Run with run_web.bat (or: python server.py) and open http://127.0.0.1:8600
Online (Render sets PORT) it listens on 0.0.0.0:$PORT, guests get a small daily allowance,
and each person only sees their own reports. On your own PC there are no limits and you see everything.
"""
import json
import os
import re
import threading
import time
import webbrowser
from pathlib import Path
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
from starlette.responses import FileResponse, JSONResponse, Response, StreamingResponse
from starlette.routing import Mount, Route
from starlette.staticfiles import StaticFiles

import accounts
import agent_graph
import semantic
import team_graph
import tool_graph
from changes import describe_changes
from evaluate import DEMOS, cited_numbers
from export import make_docx, make_pdf
from factcheck import check_report, confidence_label
from llm import LIMIT_MESSAGE, get_llm, is_limit_error
from logger import log
from memory import add_change, add_watch, get_report, latest_report_for, list_changes, list_watches, mark_checked
from translate import to_urdu
from watcher import is_due

ONLINE = "PORT" in os.environ
HOST, PORT = ("0.0.0.0", int(os.environ["PORT"])) if ONLINE else ("127.0.0.1", 8600)
SESSION, GUEST = "amour_session", "amour_guest"
FRIENDLY_ERROR = ("AMOUR could not finish. Check the internet connection, or wait a minute if the free "
                  "Gemini limit was reached. Details are in amour.log.")

accounts.setup()
AGENTS = {
    "single": agent_graph.builder.compile(checkpointer=InMemorySaver()),
    "team": team_graph.builder.compile(checkpointer=InMemorySaver()),
    "tools": tool_graph.builder.compile(checkpointer=InMemorySaver()),
}
AGENT_NAMES = {k: v.split(":")[0] for k, v in team_graph.SPECIALISTS.items()}
PLANS = {}            # thread id -> who made the plan, so nobody else can run it
_llm = None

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


# ---------------- who is asking ----------------

class Who:
    def __init__(self, request):
        self.user = accounts.user_for_token(request.cookies.get(SESSION))
        self.guest_id = request.state.guest_id
        self.owner = f"user:{self.user['id']}" if self.user else f"guest:{self.guest_id}"
        ip = (request.headers.get("x-forwarded-for") or (request.client.host if request.client else "")).split(",")[0].strip()
        self.actors = [self.owner] + ([f"ip:{ip}"] if not self.user and ip else [])
        self.unlimited = not ONLINE or accounts.is_admin(self.user)
        self.tier = "user" if self.user else "guest"

    def ids(self):
        return accounts.owned_ids(self.owner, local_all=not ONLINE)

    def can_see(self, rid):
        return rid in self.ids()

    def usage(self):
        out = {}
        for kind in ("research", "chat"):
            limit = None if self.unlimited else accounts.LIMITS[self.tier][kind]
            out[kind] = {"used": max(accounts.used(a, kind) for a in self.actors), "limit": limit}
        return out

    def allow(self, kind):
        if self.unlimited:
            return None
        limit = accounts.LIMITS[self.tier][kind]
        if max(accounts.used(a, kind) for a in self.actors) >= limit:
            what = "research runs" if kind == "research" else "questions"
            if self.user:
                return f"You've used today's {limit} {what}. The allowance resets at midnight."
            return f"Guests get {limit} {what} a day. Create a free account to get more."
        accounts.spend(self.actors, kind)
        return None


class GuestCookie(BaseHTTPMiddleware):
    async def dispatch(self, request, call_next):
        gid = request.cookies.get(GUEST)
        fresh = not gid or not re.fullmatch(r"[0-9a-f]{32}", gid)
        request.state.guest_id = uuid4().hex if fresh else gid
        response = await call_next(request)
        if fresh:
            response.set_cookie(GUEST, request.state.guest_id, max_age=60 * 60 * 24 * 365, httponly=True,
                                samesite="lax", secure=ONLINE)
        return response


def err(message, status=400):
    return JSONResponse({"error": message}, status)


def error_message(e, what):
    log.error(f"{what} failed: {e}")
    return LIMIT_MESSAGE if is_limit_error(e) else FRIENDLY_ERROR


def parse_sources(report):
    sources = []
    for line in report.partition("Sources:")[2].splitlines():
        m = re.match(r"\s*\[(\d+)\]\s*(.*?)\s+-\s+(https?://\S+)\s*$", line)
        if m:
            sources.append({"title": m.group(2), "url": m.group(3), "content": ""})
    return sources


def me_payload(who):
    return {"user": accounts.public_user(who.user) if who.user else None, "online": ONLINE,
            "usage": who.usage(), "limits": accounts.LIMITS}


# ---------------- pages ----------------

async def page(request):
    return FileResponse(ROOT / "web" / "index.html")


# ---------------- account ----------------

async def me(request):
    return JSONResponse(me_payload(Who(request)))


def signed_in(request, user_id):
    who = Who(request)
    accounts.transfer(who.owner, f"user:{user_id}")       # keep what they made as a guest
    res = JSONResponse({"ok": True})
    res.set_cookie(SESSION, accounts.new_session(user_id), max_age=60 * 60 * 24 * 30, httponly=True,
                   samesite="lax", secure=ONLINE)
    return res


async def signup(request):
    b = await request.json()
    try:
        uid = accounts.create_user(b.get("name", ""), b.get("email", ""), b.get("password", ""))
    except ValueError as e:
        return err(str(e))
    return signed_in(request, uid)


async def login(request):
    b = await request.json()
    uid = accounts.check_login(b.get("email", ""), b.get("password", ""))
    if not uid:
        time.sleep(0.6)
        return err("That email and password don't match an account.", 401)
    return signed_in(request, uid)


async def logout(request):
    accounts.end_session(request.cookies.get(SESSION))
    res = JSONResponse({"ok": True})
    res.delete_cookie(SESSION)
    return res


async def profile(request):
    who = Who(request)
    if not who.user:
        return err("Sign in to change your profile.", 401)
    b = await request.json()
    accounts.update_profile(who.user["id"], b.get("name"), b.get("default_mode"), b.get("default_lang"))
    return JSONResponse(me_payload(Who(request)))


async def password(request):
    who = Who(request)
    if not who.user:
        return err("Sign in first.", 401)
    b = await request.json()
    try:
        accounts.change_password(who.user["id"], b.get("old", ""), b.get("new", ""))
    except ValueError as e:
        return err(str(e))
    return JSONResponse({"ok": True})


async def delete_account(request):
    who = Who(request)
    if not who.user:
        return err("Sign in first.", 401)
    b = await request.json()
    if not accounts.check_login(who.user["email"], b.get("password", "")):
        return err("Your password is not correct.", 401)
    accounts.delete_account(who.user["id"])
    res = JSONResponse({"ok": True})
    res.delete_cookie(SESSION)
    return res


async def export_all(request):
    who = Who(request)
    data = [{"id": r["id"], "goal": r["goal"], "created_at": r["created_at"], "report": get_report(r["id"])}
            for r in accounts.library(who.ids())]
    return Response(json.dumps({"reports": data}, ensure_ascii=False, indent=2), media_type="application/json",
                    headers={"Content-Disposition": 'attachment; filename="amour_reports.json"'})


# ---------------- workspace data ----------------

async def overview(request):
    who = Who(request)
    goals = accounts.watched_goals(who.owner, local_all=not ONLINE)
    watches = [{"id": w, "goal": g, "last": last, "due": is_due(last)} for w, g, last in list_watches() if g in goals]
    ids = who.ids()
    return JSONResponse({
        **me_payload(who),
        "research": accounts.library(ids),
        "watches": watches,
        "changes": [{"goal": g, "summary": s, "when": w} for g, s, w in list_changes(50) if g in goals][:10],
        "price_topics": accounts.price_topics(ids),
        "demos": list(DEMOS.values()),
    })


async def plan(request):
    who = Who(request)
    b = await request.json()
    goal, mode = b.get("goal", "").strip()[:300], b.get("mode", "single")
    if not goal or mode not in AGENTS:
        return err("Type what you want to research first.")
    blocked = who.allow("research")
    if blocked:
        return err(blocked, 429)
    config = {"configurable": {"thread_id": str(uuid4())}}
    try:
        result = AGENTS[mode].invoke({"goal": goal}, config)
        pending = result["__interrupt__"][0].value
    except Exception as e:
        return err(error_message(e, f"Planning for '{goal}'"), 500)
    for member in pending.get("team", []):
        member["name"] = AGENT_NAMES.get(member["agent"], member["agent"])
    ids = set(who.ids())
    try:
        related = [{"id": i, "goal": g} for i, g, _ in semantic.find_related(goal) if i in ids]
    except Exception:
        related = []
    thread = config["configurable"]["thread_id"]
    PLANS[thread] = {"owner": who.owner, "goal": goal, "mode": mode}
    return JSONResponse({"thread": thread, "mode": mode, "pending": pending, "related": related})


def newest_report_id(goal, after):
    with accounts.db() as c:
        row = c.execute("SELECT id FROM research WHERE goal = ? AND id > ? AND id NOT IN (SELECT research_id FROM owners) "
                        "ORDER BY id LIMIT 1", (goal, after)).fetchone()
    return row[0] if row else None


def max_id():
    with accounts.db() as c:
        return c.execute("SELECT COALESCE(MAX(id), 0) FROM research").fetchone()[0]


def run_stream(thread, answer, language):
    info = PLANS.get(thread)
    agent = AGENTS[info["mode"]]
    config = {"configurable": {"thread_id": thread}}
    start, before = time.time(), max_id()

    def line(**data):
        return json.dumps(data, ensure_ascii=False) + "\n"

    if not agent.get_state(config).next:
        yield line(type="error", message="That plan expired because AMOUR restarted. Make the plan again.")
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
                    label = ("Agent chose " + ", ".join(
                        f"{c['name']}({str(list(c['args'].values())[0])[:50]})" for c in calls)
                        if calls else "Agent decided it has enough and wrote the report")
                elif data and "sources" in data:
                    label += f" ({len(data['sources'])} sources)"
                seconds = round(time.time() - start, 1)
                trace.append({"label": label, "seconds": seconds, "stage": stage})
                yield line(type="step", stage=stage, label=label, seconds=seconds)
        final = agent.get_state(config).values
        if answer != "yes" or not final.get("report"):
            PLANS.pop(thread, None)
            yield line(type="cancelled")
            return
        report, sources = final["report"], final["sources"]
        yield line(type="step", stage="factcheck", label="Fact-checking every cited sentence",
                   seconds=round(time.time() - start, 1))
        fc = check_report(report, sources)
        display = report
        if language == "ur":
            yield line(type="step", stage="factcheck", label="Translating to Urdu", seconds=round(time.time() - start, 1))
            display = to_urdu(report)
        rid = newest_report_id(info["goal"], before)
        if rid:
            accounts.claim(rid, info["owner"], info["mode"], round(time.time() - start), fc["confidence"], len(sources))
        PLANS.pop(thread, None)
        yield line(type="result", id=rid, report=report, display=display, urdu=language == "ur",
                   sources=sources, factcheck=fc, confidence_label=confidence_label(fc["confidence"]),
                   critic_notes=final.get("critic_notes", []),
                   team=[{"agent": t["agent"], "name": AGENT_NAMES.get(t["agent"], t["agent"])}
                         for t in final.get("team", [])],
                   cited=sorted(cited_numbers(report)), seconds=round(time.time() - start), trace=trace)
    except Exception as e:
        yield line(type="error", message=error_message(e, "Research"))


async def run(request):
    who = Who(request)
    b = await request.json()
    thread = b.get("thread", "")
    if PLANS.get(thread, {}).get("owner") != who.owner:
        return err("Make a plan first.")
    answer = "yes" if b.get("answer") == "yes" else "no"
    return StreamingResponse(run_stream(thread, answer, b.get("language", "en")), media_type="application/x-ndjson")


def report_payload(rid):
    text = get_report(rid)
    m = accounts.meta(rid)
    with accounts.db() as c:
        row = c.execute("SELECT goal, created_at FROM research WHERE id = ?", (rid,)).fetchone()
    return {"id": rid, "goal": row["goal"] if row else "", "when": row["created_at"] if row else "",
            "report": text, "sources": parse_sources(text), "cited": sorted(cited_numbers(text)),
            "mode": m.get("mode"), "starred": bool(m.get("starred")), "share_token": m.get("share_token"),
            "seconds": m.get("seconds"), "confidence": m.get("confidence")}


async def report(request):
    who, rid = Who(request), request.path_params["rid"]
    if not who.can_see(rid):
        return err("This report isn't in your library.", 404)
    return JSONResponse(report_payload(rid))


async def report_action(request):
    who, rid, action = Who(request), request.path_params["rid"], request.path_params["action"]
    if not who.can_see(rid):
        return err("This report isn't in your library.", 404)
    b = await request.json() if action in ("star", "share") else {}
    if action == "star":
        accounts.set_star(rid, bool(b.get("starred")))
    elif action == "share":
        return JSONResponse({"share_token": accounts.share(rid, bool(b.get("on")))})
    elif action == "delete":
        accounts.delete_report(rid)
    else:
        return err("Unknown action.", 404)
    return JSONResponse({"ok": True})


async def shared(request):
    row = accounts.shared(request.path_params["token"])
    if not row:
        return err("This link was turned off or never existed.", 404)
    m = accounts.meta(row["id"])
    return JSONResponse({"goal": row["goal"], "when": row["created_at"], "mode": row["mode"], "report": row["report"],
                         "confidence": m.get("confidence"), "seconds": m.get("seconds"),
                         "sources": parse_sources(row["report"]), "cited": sorted(cited_numbers(row["report"]))})


async def chat(request):
    global _llm
    who = Who(request)
    question = (await request.json()).get("question", "").strip()[:500]
    if not question:
        return err("Type a question.")
    ids = who.ids()
    chunks = semantic.get_chunks()
    if not ids or chunks.count() == 0:
        return JSONResponse({"answer": "There are no reports in your library yet. Run a research first, then ask about it.",
                             "excerpts": []})
    blocked = who.allow("chat")
    if blocked:
        return err(blocked, 429)
    try:
        res = chunks.query(query_texts=[question], n_results=min(5, chunks.count()),
                           where={"research_id": {"$in": ids}})
        excerpts = [(d, m["goal"]) for d, m in zip(res["documents"][0], res["metadatas"][0])]
        if not excerpts:
            return JSONResponse({"answer": "Nothing in your reports matches that question yet.", "excerpts": []})
        context = "".join(f"[E{i}] (from research: {g})\n{t}\n\n" for i, (t, g) in enumerate(excerpts, start=1))
        _llm = _llm or get_llm()
        answer = _llm.invoke(
            "You are AMOUR. Answer the question using ONLY these excerpts from past research reports. "
            "Cite excerpts like [E1]. If the excerpts don't contain the answer, say so.\n\n"
            f"Excerpts:\n{context}Question: {question}").text
    except Exception as e:
        return err(error_message(e, "Chat"), 500)
    return JSONResponse({"answer": answer, "excerpts": [{"text": t, "goal": g} for t, g in excerpts]})


async def prices(request):
    who = Who(request)
    history, latest = accounts.price_history(who.ids(), request.query_params.get("goal", ""),
                                             request.query_params.get("currency", "PKR"))
    return JSONResponse({"history": history, "latest": latest})


async def watch(request):
    who = Who(request)
    if ONLINE and not who.user:
        return err("Create a free account to watch topics weekly.", 401)
    b = await request.json()
    goal = b.get("goal", "").strip()
    if not goal:
        return err("Nothing to watch.")
    if b.get("remove"):
        accounts.remove_watch(goal, who.owner)
    else:
        add_watch(goal)
        accounts.add_watch_owner(goal, who.owner)
    return JSONResponse({"ok": True})


async def run_watches(request):
    who = Who(request)
    if ONLINE and not who.user:
        return err("Create a free account to use the watchlist.", 401)
    goals = accounts.watched_goals(who.owner, local_all=not ONLINE)
    done = 0
    try:
        for wid, goal, last in list_watches():
            if goal not in goals or not is_due(last):
                continue
            blocked = who.allow("research")
            if blocked:
                return JSONResponse({"checked": done, "note": blocked})
            old, before = latest_report_for(goal), max_id()
            config = {"configurable": {"thread_id": str(uuid4())}}
            agent_graph.amour.invoke({"goal": goal}, config)
            agent_graph.amour.invoke(Command(resume="yes"), config)
            rid = newest_report_id(goal, before)
            if rid:
                accounts.claim(rid, who.owner, "single")
            add_change(goal, describe_changes(goal, old, latest_report_for(goal)))
            mark_checked(wid)
            done += 1
    except Exception as e:
        return err(error_message(e, "Watch check"), 500)
    return JSONResponse({"checked": done})


async def export(request):
    fmt = request.path_params["fmt"]
    b = await request.json()
    goal, text, sources = b.get("goal", "AMOUR report"), b.get("report", ""), b.get("sources", [])
    if fmt == "docx":
        data, media = make_docx(goal, text, sources), "application/vnd.openxmlformats-officedocument.wordprocessingml.document"
    elif fmt == "pdf":
        data, media = make_pdf(goal, text, sources), "application/pdf"
    else:
        return err("Unknown format.")
    if hasattr(data, "getvalue"):
        data = data.getvalue()
    return Response(bytes(data), media_type=media,
                    headers={"Content-Disposition": f'attachment; filename="amour_report.{fmt}"'})


async def healthz(request):
    return JSONResponse({"ok": True})


app = Starlette(middleware=[Middleware(GuestCookie)], routes=[
    Route("/", page), Route("/app", page), Route("/s/{token}", page), Route("/healthz", healthz),
    Route("/api/me", me),
    Route("/api/signup", signup, methods=["POST"]),
    Route("/api/login", login, methods=["POST"]),
    Route("/api/logout", logout, methods=["POST"]),
    Route("/api/profile", profile, methods=["POST"]),
    Route("/api/password", password, methods=["POST"]),
    Route("/api/account/delete", delete_account, methods=["POST"]),
    Route("/api/export-all", export_all),
    Route("/api/overview", overview),
    Route("/api/plan", plan, methods=["POST"]),
    Route("/api/run", run, methods=["POST"]),
    Route("/api/report/{rid:int}", report),
    Route("/api/report/{rid:int}/{action}", report_action, methods=["POST"]),
    Route("/api/shared/{token}", shared),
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
