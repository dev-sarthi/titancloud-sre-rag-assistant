"""Extractive QA with a smoothed unigram language model for passage selection."""
import math
import re
from collections import Counter

from ingest import index, words


def likelihood(query, text):
    bag = Counter(words(text))
    total = sum(bag.values()) + 1
    return sum(math.log((bag[t] + .01) / total) for t in query) / max(1, len(query))


def extract_answer(question, doc):
    # Keep related numbered steps together. A table query must match a row.
    rows = re.findall(r"^- (.+)$", doc, re.M)
    values = re.findall(r"\d+(?:\.\d+)?%", question)
    if rows and values:
        if len(values) != 1:
            return None
        value = float(values[0][:-1])
        for row in rows:
            bounds = [float(x) for x in re.findall(r"(\d+(?:\.\d+)?)%", row.split(":")[0])]
            if (len(bounds) >= 2 and bounds[0] <= value <= bounds[1]) or (
                    row.lower().startswith("below") and bounds and value < bounds[0]):
                return row
        return None
    if rows:
        return doc.split("\n", 1)[-1]
    steps = re.findall(r"^\d+\. (.+)$", doc, re.M)
    if len(steps) > 1 and "Reference Clause" not in doc:
        return " ".join(steps)
    lines = [line for line in doc.splitlines() if not line.startswith("SECTION ")]
    if not lines:
        return None
    best = max(lines, key=lambda line: likelihood(words(question), line))
    return re.sub(r"^[A-Z ]+: ", "", best)


def respond(question):
    miss = {"answer": "[not found]", "sources": []}
    terms = set(words(question))
    if not terms:
        return miss, ""
    required = {w for w in terms if "_" in w or re.fullmatch(r"[a-z]+\d+", w)}
    candidates = []
    for page, doc, similarity in index().search(question):
        tokens = set(words(doc))
        overlap = terms & tokens
        if not required <= tokens or similarity < .12:
            continue
        if len(overlap) < 2 or len(overlap) / len(terms) < .48:
            continue
        if any(w.endswith("%") for w in terms) and "%" not in doc:
            continue
        score = similarity + len(overlap)/len(terms) + .06 * likelihood(terms, doc)
        candidates.append((score, page, doc))
    if not candidates:
        return miss, ""
    _, page, doc = max(candidates)
    result = extract_answer(question, doc)
    if not result or " ".join(result.split()) not in " ".join(doc.split()):
        # Numbered lists retain their original numbering for evidence validation.
        if not result or any(s not in doc for s in re.split(r"(?<=\.) ", result)):
            return miss, ""
    return {"answer": result, "sources": [page]}, doc


def answer(question: str) -> dict:
    """Returns {"answer": <str>, "sources": [<page_or_chunk_id>, ...]}"""
    return respond(question)[0]
