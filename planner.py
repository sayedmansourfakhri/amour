from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()
llm = ChatGoogleGenerativeAI(model="gemini-3.8-flash")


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