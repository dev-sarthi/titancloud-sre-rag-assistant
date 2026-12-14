# Enterprise Cloud SRE & Incident Runbook Assistant

**Parth Sarthi · Project 2 · Hitech GenAI Biweekly Part 2**

An on-call engineer can ask about an alert, escalation deadline or SLA and check the supporting PDF page. The assistant searches only the assigned TitanCloud runbook. It returns `[not found]` with an empty source list when evidence fails its checks.

**Verified locally** · 50 pages · 97 chunks · 409 dimensions · 5/5 assessment cases · 13/13 pytest cases

![Running the five questions in the desktop viewer](screenshots/execution_output.png)

## Run locally

Use Python 3.13 (tested on 3.13.4) and a virtual environment. These commands use PowerShell.

```powershell
git clone https://github.com/dev-sarthi/titancloud-sre-rag-assistant.git
cd titancloud-sre-rag-assistant
python -m venv .venv
.\.venv\Scripts\Activate.ps1
python -m pip install -r requirements.txt
Copy-Item .env.example .env
```

Place the authorized original at `data/titancloud_sre_incident_runbook_50p.pdf` before running the next commands. Rename a downloaded duplicate if needed, or set `PDF_PATH` in .env. The original file's SHA-256 digest, 50 page headers and nonempty page bodies are checked. A re-exported PDF will fail validation. Keep the document, .env and the Chroma directory private. No API key is needed.

```powershell
python ingest.py
python evaluate.py
python -m pytest -q
python viewer.py
```

Close the viewer before starting the optional interactive dashboard with `python -m streamlit run app.py`. It offers question shortcuts, batch evaluation and expandable source text. Run it locally because the context can contain confidential information. The desktop viewer requires Tk. On Windows with Pillow 13, `python viewer.py --capture` captures its live window to the screenshot path above.

## How retrieval works

```mermaid
flowchart TD
  A[Authorized PDF] --> B[PyPDF extraction and page checks]
  B --> C[Overlapping page chunks]
  C --> D[Sentence Transformers]
  D --> E[(Local ChromaDB)]
  Q[Question] --> F[Same encoder]
  F --> G[Top eight candidates]
  E --> G
  G --> H{Evidence sufficient?}
  H -->|Yes| I[Extract answer and cite page]
  H -->|No| J[Return not found with no sources]
```

1. **Ingest.** PyPDF reads each page separately. The parser strips repeated headers, footers and the generic compliance reminder. It preserves policy rows and numbered steps. Long passages split near sentence endings between 500 and 800 characters, with about 100–145 characters repeated. Short sections stay intact. IDs such as `p01-c00` preserve page and chunk order.
2. **Embed.** The default `EMBEDDER=bow` uses the Sentence Transformers BoW module with binary term frequency, smoothed inverse document frequency and unit normalization. Vocabulary and weights come from the PDF. There is no model download. To experiment with a locally cached MiniLM model, set `EMBEDDER` to the absolute path of its Sentence Transformers directory and rerun ingestion. This changes the collection and may require tuning retrieval thresholds.
3. **Persist.** ChromaDB PersistentClient stores text, vectors, page numbers and unique IDs under `chroma_db/`. The collection key incorporates the PDF digest, encoder setting, chunk text and version. Startup reconstructs vocabulary from the PDF and upserts only missing IDs. The first process added 97 chunks. A fresh evaluation process reported 0 new chunks and returned the same 97 stored documents.
4. **Retrieve.** Chroma ranks candidates by cosine similarity. Retrieved text and metadata must match the corresponding page chunk. The filter checks identifier matches, at least two shared terms, 48% query coverage and 0.12 minimum similarity. A local smoothed unigram language model scores the query against each passage alongside coverage and similarity.
5. **Generate.** The extractive generator selects a matching numeric interval, a related list of escalation steps or a relevant passage. It checks the selected text against retrieved evidence before returning a page. Expected outputs live only in evaluation code and tests. No external service or generative LLM supplies answers.

## Python interface

```python
from rag import answer

# def answer(question: str) -> dict
result = answer("How long to acknowledge a P0 alert?")
print(result["answer"], result["sources"])
```

The result contains a string and a list of one-based PDF page numbers. The exact fallback is `{"answer": "[not found]", "sources": []}`. Missing input files and integrity errors raise explicit errors.

## Assessment results

[Machine-readable results](results/assessment_results.json) include the original prompts, expected values, generated text and page checks. The following table records the local run.

| Question | Expected | Actual | PDF page | Result |
|---|---|---|---|---|
| Q1. What exact service-credit percentage is owed to enterprise customers if monthly cluster uptime falls to 99.2%? | 25% service credit | 99.00% to 99.49% uptime (including 99.2%): 25% service credit | 9 | PASS |
| Q2. When error code ERR_PG_REPLICA_LAG is triggered, what is the maximum replication-lag threshold, in seconds, before automatic failover begins? | 45 seconds, exceeded across three consecutive 5-second probes | The maximum permitted replication lag threshold is strictly 45 seconds. If replication lag exceeds 45 seconds across three consecutive 5-second health probes, the Patroni consensus controller automatically fences the degraded node and initiates failover to the healthy standby. | 22 | PASS |
| Q3. What is TitanCloud's current stock ticker price on the NASDAQ exchange? | [not found] | [not found] | — | PASS |
| Q4. How many minutes does the L1 On-Call Engineer have to acknowledge a Severity-1 (P0) alert before it is escalated to the VP of Infrastructure? | L1 has 5 minutes. L2 is paged at minute 5. VP escalation at minute 15 total. | The L1 On-Call Engineer has a maximum of 5 minutes to acknowledge the alert. If unacknowledged at the 5-minute mark, PagerDuty pages the L2 Staff SRE Lead. If the alert remains unacknowledged for 15 minutes total (10 minutes after L2 page), it automatically escalates to the VP of Infrastructure. | 41 | PASS |
| Q5. What is the approved procedure for replacing a cracked screen on a company-issued iPhone 15? | [not found] | [not found] | — | PASS |

## Files and checks

| Path | Responsibility |
|---|---|
| `config.py`, `.env.example`, `requirements.txt` | Local settings and dependencies |
| `data/README.md`, `.gitignore` | Document placement and exclusions |
| `ingest.py`, `rag.py` | Index, retrieval, evidence validation and answer API |
| `questions.json`, `evaluate.py` | Exact prompts, independent expectations and report generation |
| `tests/test_rag.py` | All assessment outputs, stored vectors, paraphrases, alternate SLA band and abstention tests |
| `app.py`, `viewer.py` | Streamlit search and desktop evaluation viewer |
| `results/`, `screenshots/` | Evaluation JSON and live execution screenshot |

## Limits and reproducibility

The recorded run used the default offline encoder and desktop viewer. The Streamlit file passed Python compilation but its runtime and the optional MiniLM configuration were not tested. The tests require the original PDF. Run ingestion twice to check that the second process reports zero additions. Run evaluation to regenerate the JSON, then compare it with the committed report.

Term overlap can miss synonyms or accept a related passage that does not resolve a different question. The parser assumes the supplied runbook layout, selects one source page and does not combine policies across pages. Verify operational decisions against the original page. For a new encoder at the same filesystem path, increment the collection version in ingest.py before indexing again.
