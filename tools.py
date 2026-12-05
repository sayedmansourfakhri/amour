# tools.py - tools the AI can CHOOSE to use by itself (tool calling).
# The docstring of each tool is what Gemini reads to decide when to use it.
import ast
import operator
from urllib.parse import urlparse

from langchain_core.tools import tool
from searcher import tavily


@tool
def web_search(query: str) -> str:
    """Search the web for current information. Returns titles, URLs and short text."""
    results = tavily.search(query, max_results=4)["results"]
    return "\n\n".join(f"URL: {r['url']}\nTITLE: {r['title']}\nTEXT: {r['content'][:500]}"
                       for r in results) or "No results."


@tool
def fetch_page(url: str) -> str:
    """Read the full text of one web page. Use it when a search result looks important
    and you need details such as prices, addresses or numbers."""
    data = tavily.extract(urls=[url])
    if not data.get("results"):
        return "Could not read that page."
    site = urlparse(url).netloc.replace("www.", "")
    return f"URL: {url}\nTITLE: {site} (full page)\nTEXT: {data['results'][0]['raw_content'][:3000]}"


OPS = {ast.Add: operator.add, ast.Sub: operator.sub, ast.Mult: operator.mul,
       ast.Div: operator.truediv, ast.Pow: operator.pow, ast.Mod: operator.mod,
       ast.USub: operator.neg}


def safe_eval(node):
    if isinstance(node, ast.Constant) and isinstance(node.value, (int, float)):
        return node.value
    if isinstance(node, ast.BinOp) and type(node.op) in OPS:
        return OPS[type(node.op)](safe_eval(node.left), safe_eval(node.right))
    if isinstance(node, ast.UnaryOp) and type(node.op) in OPS:
        return OPS[type(node.op)](safe_eval(node.operand))
    raise ValueError("Only numbers and + - * / ** % are allowed")


@tool
def calculator(expression: str) -> str:
    """Do exact maths, e.g. profit margins or unit prices: '(1200-750)/1200*100'."""
    try:
        return str(round(safe_eval(ast.parse(expression, mode="eval").body), 4))
    except Exception as e:
        return f"Calculator error: {e}"


TOOLS = [web_search, fetch_page, calculator]
