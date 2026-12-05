from dotenv import load_dotenv
from llm import get_llm

load_dotenv()
llm = get_llm()


def make_plan(goal):
    prompt = (
        "You are a market research planner.\n"
        f"Goal: {goal}\n"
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
