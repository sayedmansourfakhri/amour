from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from planner import make_plan
from searcher import run_searches

load_dotenv()
llm = ChatGoogleGenerativeAI(model="gemini-3.8-flash")


def remove_duplicates(sources):
    seen = set()
    unique = []
    for s in sources:
        if s["url"] not in seen:
            seen.add(s["url"])
            unique.append(s)
    return unique


def write_report(goal, sources):
    if not sources:
        return "AMOUR could not find any usable sources. Try a clearer or broader goal."
    numbered = ""
    for i, s in enumerate(sources, start=1):
        numbered += f"[{i}] {s['title']}\n{s['content'][:800]}\n\n"

    prompt = (
        "You are AMOUR, a business research assistant.\n"
        f"Goal: {goal}\n\n"
        f"Sources:\n{numbered}"
        "Write a report (300 to 450 words) that answers the goal.\n"
        "Use ONLY the sources above. After every fact, add its number like [2].\n"
        "Use as many DIFFERENT sources as you can: every source that has a "
        "useful fact should be cited at least once.\n"
        "When two sources agree, cite both, like [2, 5].\n"
        "End with 3 clear recommendations."
    )
    reply = llm.invoke(prompt)
    report = reply.text + "\n\nSources:\n"
    for i, s in enumerate(sources, start=1):
        report += f"[{i}] {s['title']} - {s['url']}\n"
    return report


if __name__ == "__main__":
    goal = input("What do you want to research? ")
    plan = make_plan(goal)
    sources = remove_duplicates(run_searches(plan))
    report = write_report(goal, sources)
    print("\n" + report)
    with open("report.md", "w", encoding="utf-8") as f:
        f.write(f"# {goal}\n\n{report}")
    print("Saved to report.md")
