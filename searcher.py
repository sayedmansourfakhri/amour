import os
from dotenv import load_dotenv
from tavily import TavilyClient
from planner import make_plan

load_dotenv()
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


def run_searches(queries):
    sources = []
    for q in queries:
        print(f"Searching: {q}")
        results = tavily.search(q, max_results=3)
        for r in results["results"]:
            sources.append({
                "query": q,
                "title": r["title"],
                "url": r["url"],
                "content": r["content"],
            })
    return sources


if __name__ == "__main__":
    goal = input("What do you want to research? ")
    plan = make_plan(goal)
    sources = run_searches(plan)
    print(f"\nAMOUR collected {len(sources)} sources:")
    for i, s in enumerate(sources, start=1):
        print(f"{i}. {s['title']}")
        print(f"   {s['url']}")