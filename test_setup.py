import os
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI
from tavily import TavilyClient

load_dotenv()

llm = ChatGoogleGenerativeAI(model="gemini-3.8-flash")
reply = llm.invoke("Say hello to Mansour in one short sentence.")
print("Gemini says:", reply.text)

tavily = TavilyClient(api_key=os.getenv("TAVILY_API_KEY"))
results = tavily.search("best selling kitchen products on Amazon 2026", max_results=2)
print("\nTavily found:")
for r in results["results"]:
    print("-", r["title"], "|", r["url"])