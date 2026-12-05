# chat.py - "chat with your reports" using RAG (Retrieval-Augmented Generation).
# 1) RETRIEVE: find the paragraphs from past reports closest in meaning to the question.
# 2) AUGMENT: put those paragraphs into the prompt.
# 3) GENERATE: Gemini answers using ONLY them. One Gemini call per question.
from llm import get_llm
from semantic import search_chunks

llm = get_llm()


def ask(question):
    excerpts = search_chunks(question)
    if not excerpts:
        return "I don't have any saved reports yet. Run a research first.", []
    context = "".join(f"[E{i}] (from research: {goal})\n{text}\n\n"
                      for i, (text, goal) in enumerate(excerpts, start=1))
    prompt = (
        "You are AMOUR. Answer the question using ONLY these excerpts from past research "
        "reports. Cite excerpts like [E1]. If the excerpts don't contain the answer, say so.\n\n"
        f"Excerpts:\n{context}Question: {question}"
    )
    return llm.invoke(prompt).text, excerpts
