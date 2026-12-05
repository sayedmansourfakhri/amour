# llm.py - one place that decides which Gemini model AMOUR uses.
# Each free model has its OWN daily limit, so if one runs out we try the next.
from dotenv import load_dotenv
from langchain_google_genai import ChatGoogleGenerativeAI

load_dotenv()

MODELS = ["gemini-3.8-flash", "gemini-3.6-flash", "gemini-3.5-flash-lite"]


def get_llm(tools=None):
    models = [ChatGoogleGenerativeAI(model=m, max_retries=1) for m in MODELS]
    if tools:
        # "bind" the tools so Gemini knows it is ALLOWED to call them
        models = [m.bind_tools(tools) for m in models]
    main, *backups = models
    return main.with_fallbacks(backups)


def is_limit_error(error):
    text = str(error)
    return "429" in text or "RESOURCE_EXHAUSTED" in text


LIMIT_MESSAGE = ("AMOUR has used today's free Gemini limit on all its models. "
                 "It resets at midnight Pacific time (about 1 PM in Pakistan). Try again then.")
