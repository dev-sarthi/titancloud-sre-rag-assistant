import json
from config import ROOT
from ingest import index
from rag import answer

QUESTIONS = json.loads((ROOT / "questions.json").read_text())
EXPECTED = [
    ("25% service credit", [9], ["25% service credit"]),
    ("45 seconds, exceeded across three consecutive 5-second probes", [22],
     ["45 seconds", "three consecutive 5-second health probes"]),
    ("[not found]", [], []),
    ("L1 has 5 minutes. L2 is paged at minute 5. VP escalation at minute 15 total.", [41],
     ["5 minutes to acknowledge", "5-minute mark", "L2 Staff", "15 minutes total",
      "10 minutes after L2", "VP of Infrastructure"]),
    ("[not found]", [], [])
]


def evaluate():
    assert len(QUESTIONS) == len(EXPECTED)
    for q, (expected, pages, phrases) in zip(QUESTIONS, EXPECTED):
        actual = answer(q)
        ok = actual["sources"] == pages and (
            all(p in actual["answer"] for p in phrases) if pages else actual["answer"] == expected)
        yield dict(question=q, expected=expected, expected_pages=pages,
                   **actual, status="PASS" if ok else "FAIL")


if __name__ == "__main__":
    idx = index()
    print(f"{idx.pages} pages | {idx.db.count()} chunks | {idx.added} new")
    records = list(evaluate())
    out = ROOT / "results" / "assessment_results.json"
    out.parent.mkdir(exist_ok=True)
    out.write_text(json.dumps(records, indent=2), encoding="utf8")
    for i, r in enumerate(records, 1):
        print(i, r["status"], r["answer"], r["sources"])
    raise SystemExit(int(any(r["status"] != "PASS" for r in records)))
