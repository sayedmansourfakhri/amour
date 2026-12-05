from datetime import datetime, timedelta
from uuid import uuid4
from langgraph.types import Command
from agent_graph import amour
from memory import list_watches, mark_checked

DAYS_BETWEEN_CHECKS = 7


def is_due(last_checked):
    last = datetime.strptime(last_checked, "%Y-%m-%d %H:%M")
    return datetime.now() - last >= timedelta(days=DAYS_BETWEEN_CHECKS)


def run_due_watches(force=False):
    done = []
    for wid, goal, last_checked in list_watches():
        if force or is_due(last_checked):
            print(f"Re-checking: {goal}")
            config = {"configurable": {"thread_id": str(uuid4())}}
            amour.invoke({"goal": goal}, config)              # plans, then pauses
            amour.invoke(Command(resume="yes"), config)       # already approved when you added it
            mark_checked(wid)
            done.append(goal)
    return done


if __name__ == "__main__":
    checked = run_due_watches()
    print(f"Done. Re-checked {len(checked)} topic(s).")
