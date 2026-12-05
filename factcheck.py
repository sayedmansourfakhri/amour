# factcheck.py - checks that each cited claim really appears in the source it cites.
# Runs 100% on your PC (local embedding model), so it uses ZERO Gemini calls.
import re

import numpy as np
from chromadb.utils.embedding_functions import DefaultEmbeddingFunction

SUPPORTED = 0.5        # similarity needed to count a claim as supported (0 to 1)
_embed = None


def embed(texts):
    global _embed
    if _embed is None:
        _embed = DefaultEmbeddingFunction()     # same free local model ChromaDB uses
    return [np.array(v) for v in _embed(texts)]


def split_sentences(text):
    return [s.strip() for s in re.split(r"(?<=[.!?])\s+|\n+", text) if len(s.strip()) > 20]


def cited_claims(report):
    """Find every sentence that has a [n] citation and the numbers it cites."""
    body = report.split("Sources:")[0]
    claims = []
    for sentence in split_sentences(body):
        numbers = [int(n) for group in re.findall(r"\[([\d,\s]+)\]", sentence)
                   for n in group.split(",") if n.strip()]
        if numbers:
            clean = re.sub(r"\[[\d,\s]+\]", "", sentence).strip(" *-•#")
            claims.append((clean, numbers))
    return claims


def numbers_in(text):
    return set(re.findall(r"\d[\d,]*\.?\d*", text.replace(",", "")))


def check_report(report, sources):
    claims = cited_claims(report)
    results = []
    for claim, numbers in claims:
        best_score, best_text, best_n = 0.0, "", None
        for n in numbers:
            if not (1 <= n <= len(sources)) or not sources[n - 1].get("content"):
                continue
            pieces = split_sentences(sources[n - 1]["content"]) or [sources[n - 1]["content"]]
            vectors = embed([claim] + pieces)
            scores = [float(vectors[0] @ v) for v in vectors[1:]]
            i = int(np.argmax(scores))
            if scores[i] > best_score:
                best_score, best_text, best_n = scores[i], pieces[i], n
        # A number in the claim (price, %, year) must also appear in the source
        claim_numbers = numbers_in(claim)
        numbers_ok = not claim_numbers or claim_numbers & numbers_in(
            " ".join(sources[n - 1].get("content", "") for n in numbers if 1 <= n <= len(sources)))
        ok = best_score >= SUPPORTED and bool(numbers_ok)
        results.append({"claim": claim, "cites": numbers, "supported": ok,
                        "score": round(best_score, 2), "evidence": best_text, "source": best_n})
    checkable = [r for r in results if r["source"] is not None]
    confidence = round(100 * sum(r["supported"] for r in checkable) / len(checkable)) if checkable else None
    return {"claims": results, "confidence": confidence}


def confidence_label(confidence):
    if confidence is None:
        return "Not checkable"
    return "High" if confidence >= 80 else "Medium" if confidence >= 50 else "Low"
