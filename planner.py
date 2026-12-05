from dotenv import load_dotenv
from llm import get_llm

load_dotenv()
llm = get_llm()


def make_plan(goal, known=""):
    memory_part = ""
    if known:
        memory_part = (f"What AMOUR already knows from past research:\n{known}\n"
                       "Write queries that find NEW or UPDATED information, not what is already known.\n")
    prompt = (
        "You are a market research planner.\n"
        f"Goal: {goal}\n"
        f"{memory_part}"
        "Write 4 short web search queries that would help reach this goal.\n"
        "Write one query per line. No numbers, no extra text."
    )
    reply = llm.invoke(prompt)
    queries = [line.strip() for line in reply.text.split("\n") if line.strip()]
    return queries


if __name__ == "__main__":
    goal = input("What do you want to research? ")
    plan = make_plan(goal)
    print("\nAMOUR's research plan:")
    for i, q in enumerate(plan, start=1):
        print(f"{i}. {q}")
