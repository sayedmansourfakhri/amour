from datetime import datetime, timedelta
from uuid import uuid4
from langgraph.types import Command
from agent_graph import amour
from memory import list_watches, mark_checked, latest_report_for, add_change
from changes import describe_changes, send_email

DAYS_BETWEEN_CHECKS = 7


def is_due(last_checked):
    last = datetime.strptime(last_checked, "%Y-%m-%d %H:%M")
    return datetime.now() - last >= timedelta(days=DAYS_BETWEEN_CHECKS)


def run_due_watches(force=False):
    done = []
    for wid, goal, last_checked in list_watches():
        if force or is_due(last_checked):
            print(f"Re-checking: {goal}")
            old_report = latest_report_for(goal)
            config = {"configurable": {"thread_id": str(uuid4())}}
            amour.invoke({"goal": goal}, config)              # plans, then pauses
            amour.invoke(Command(resume="yes"), config)       # already approved when you added it
            summary = describe_changes(goal, old_report, latest_report_for(goal))
            add_change(goal, summary)
            mark_checked(wid)
            done.append((goal, summary))
    if done:
        text = "\n\n".join(f"## {g}\n{s}" for g, s in done)
        with open("what_changed.md", "a", encoding="utf-8") as f:
            f.write(f"\n# Weekly check {datetime.now():%Y-%m-%d %H:%M}\n\n{text}\n")
        try:
            if send_email("AMOUR weekly update", text):
                print("Email sent.")
        except Exception as e:
            print(f"Email failed: {e}")
    return done


if __name__ == "__main__":
    checked = run_due_watches()
    print(f"Done. Re-checked {len(checked)} topic(s).")
    for goal, summary in checked:
        print(f"\n== {goal} ==\n{summary}")
