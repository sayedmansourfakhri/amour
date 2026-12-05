# evaluate.py - runs AMOUR's 3 demo tasks and measures how well it did.
import re
import time
from uuid import uuid4
from langgraph.types import Command
from agent_graph import amour
from checker import is_weak
from factcheck import check_report
from llm import is_limit_error, LIMIT_MESSAGE

DEMOS = {
    "Amazon product research":
        "best products to sell on Amazon in 2026 for a new seller with a small budget",
    "Wholesale supplier comparison":
        "compare wholesale suppliers of phone cases in Pakistan",
    "Content ideas":
        "trending YouTube, Instagram and TikTok content ideas for a small skincare business in Pakistan",
}


def cited_numbers(report):
    body = report.split("Sources:")[0]
    numbers = set()
    for group in re.findall(r"\[([\d,\s]+)\]", body):
        numbers.update(int(n) for n in group.split(",") if n.strip())
    return numbers


def run_demo(goal):
    config = {"configurable": {"thread_id": str(uuid4())}}
    start = time.time()
    amour.invoke({"goal": goal}, config)
    result = amour.invoke(Command(resume="yes"), config)
    seconds = round(time.time() - start)

    sources = result["sources"]
    cited = cited_numbers(result["report"])
    return {
        "time (s)": seconds,
        "search rounds": result["rounds"],
        "sources used": len(sources),
        "weak sources left": sum(is_weak(s["url"]) for s in sources),
        "sources cited": f"{len(cited)}/{len(sources)}",
        "citations in text": len(re.findall(r"\[[\d,\s]+\]", result["report"].split("Sources:")[0])),
        "fact-check confidence": f"{check_report(result['report'], sources)['confidence']}%",
    }


if __name__ == "__main__":
    rows = []
    for name, goal in DEMOS.items():
        print(f"\n=== {name} ===")
        try:
            rows.append((name, run_demo(goal)))
        except Exception as e:
            if is_limit_error(e):
                print(LIMIT_MESSAGE)
                break
            print(f"This task failed: {e}")

    if not rows:
        raise SystemExit("No tasks finished, so there is no table this time.")

    headers = list(rows[0][1].keys())
    table = "| Task | " + " | ".join(headers) + " |\n"
    table += "|---" * (len(headers) + 1) + "|\n"
    for name, m in rows:
        table += f"| {name} | " + " | ".join(str(m[h]) for h in headers) + " |\n"

    print("\n" + table)
    with open("evaluation.md", "w", encoding="utf-8") as f:
        f.write("# AMOUR evaluation\n\n" + table)
    print("Saved to evaluation.md")
