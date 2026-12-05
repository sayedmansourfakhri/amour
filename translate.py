# translate.py - show the report in Urdu. AMOUR researches and fact-checks in English,
# then translates the finished report (1 Gemini call), keeping every [n] citation.
from llm import get_llm

llm = get_llm()


def to_urdu(report):
    body, _, sources = report.partition("Sources:")
    prompt = (
        "Translate this business research report into clear, simple Urdu (Urdu script).\n"
        "Keep every citation like [3] exactly where it is. Keep brand names, company names, "
        "place names, prices and numbers as they are. Keep the same headings and bullet points.\n\n"
        f"{body}"
    )
    urdu = llm.invoke(prompt).text.strip()
    return urdu + ("\n\nSources:" + sources if sources else "")
