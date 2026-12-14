import pytest
from evaluate import evaluate
from ingest import index
from rag import answer


def test_assessment():
    rows = list(evaluate())
    assert len(rows) == 5 and all(r["status"] == "PASS" for r in rows)


def test_index():
    idx = index()
    assert idx.pages == 50
    assert idx.db.count() == len(idx.rows)
    stored = idx.db.get(include=["embeddings", "metadatas", "documents"])
    assert {m["page"] for m in stored["metadatas"]} == set(range(1, 51))
    for k, vec, doc, meta in zip(*(stored[x] for x in
                                   ("ids", "embeddings", "documents", "metadatas"))):
        assert len(vec) and any(vec)
        assert idx.rows[k] == (meta["page"], doc)
        assert k == meta["chunk_id"]


@pytest.mark.parametrize("question,page,phrase", [
    ("At 99.2% uptime what SLA credit applies?", 9, "25%"),
    ("What service credit for 99.70% uptime?", 9, "10%"),
    ("What is the replication lag limit for automatic failover?", 22, "45 seconds"),
    ("When is L2 paged for an unacknowledged P0 alert?", 41, "5-minute mark"),
    ("How long to acknowledge a P0 alert?", 41, "5 minutes"),
])
def test_variants(question, page, phrase):
    result = answer(question)
    assert result["sources"] == [page]
    assert phrase in result["answer"]


@pytest.mark.parametrize("question", ["", "CEO salary?", "What is the price of gold?",
                                      "What is the deadline for a P9 alert?",
                                      "What service credit for 100% uptime?",
                                      "What is ERR_UNKNOWN replication lag?"])
def test_missing(question):
    assert answer(question) == {"answer": "[not found]", "sources": []}
