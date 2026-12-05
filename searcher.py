import os
from concurrent.futures import ThreadPoolExecutor
from dotenv import load_dotenv
from tavily import TavilyClient
from planner import make_plan
from logger import log

load_dotenv()
tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))


def search_one(q):
    print(f"Searching: {q}")
    try:
        results = tavily.search(q, max_results=3)
    except Exception as e:
        print(f"  Search failed, skipping: {e}")
        log.warning(f"Search failed for '{q}': {e}")
        return []
    return [{"query": q, "title": r["title"], "url": r["url"], "content": r["content"]}
            for r in results["results"]]


def run_searches(queries):
    # Run all searches AT THE SAME TIME instead of one after another
    with ThreadPoolExecutor(max_workers=4) as pool:
        results_per_query = list(pool.map(search_one, queries))
    sources = []
    for results in results_per_query:
        sources.extend(results)
    return sources


if __name__ == "__main__":
    goal = input("What do you want to research? ")
    plan = make_plan(goal)
    sources = run_searches(plan)
    print(f"\nAMOUR collected {len(sources)} sources:")
    for i, s in enumerate(sources, start=1):
        print(f"{i}. {s['title']}")
        print(f"   {s['url']}")
