"""Page-local ingestion and persistent, content-addressed retrieval."""
import hashlib
import math
import re
from collections import Counter
from functools import lru_cache

from config import DB, PDF, MODEL
import chromadb
from pypdf import PdfReader
from sentence_transformers import SentenceTransformer
from sentence_transformers.sentence_transformer.modules import BoW

STOP = set("what is the in at and to if an on it of for when how a from by this that does have before after many which are be titancloud exact do with can i my s".split())


def words(text):
    tokens = re.findall(r"[a-z][a-z0-9_]*|\d+(?:\.\d+)?%?", text.lower())
    return [w.removesuffix("s") if w.endswith(("ts", "ds", "rs", "es")) else w
            for w in tokens if w not in STOP]


def split(text):
    while len(text) > 800:
        cut = text.rfind(". ", 500, 800)
        end = cut + 1 if cut >= 0 else text.rfind(" ", 650, 800)
        if end < 1:
            end = 800
        yield text[:end]
        start = text.find(" ", end - 145, end - 100)
        text = text[start + 1 if start >= 0 else end - 120:]
    if text:
        yield text


def extract():
    reader = PdfReader(PDF)
    if len(reader.pages) != 50:
        raise ValueError("Expected the assigned 50-page runbook")
    rows = {}
    for page, obj in enumerate(reader.pages, 1):
        raw = obj.extract_text()
        if f"Document Page {page} of 50" not in raw or "TitanCloud" not in raw:
            raise ValueError(f"Missing or incorrect text on page {page}")
        body = re.split(r"={10,}", raw)[-1].split("Operational Compliance Note")[0]
        body = body.split(f"Page {page} of 50 |")[0].strip()
        body = re.sub(r"\n(?!- |\d+\. |[A-Z ]+:)", " ", body)
        if not body:
            raise ValueError(f"Empty page {page}")
        for n, chunk in enumerate(split(body)):
            rows[f"p{page:02}-c{n:02}"] = (page, chunk)
    return rows


class Index:
    def __init__(self):
        digest = hashlib.sha256(PDF.read_bytes()).hexdigest()
        if digest != "c367780fdc636e1798e250eca0b675d33d3cc4c895ee156b404d58294d524e3f":
            raise ValueError("Use the original, unmodified TitanCloud assessment PDF")
        self.rows = extract()
        docs = [doc for _, doc in self.rows.values()]
        counts = Counter(w for doc in docs for w in set(words(doc)))
        self.weights = {w: 1 + math.log((1 + len(docs))/(1 + n)) for w, n in counts.items()}
        if MODEL == "bow":
            self.model = SentenceTransformer(modules=[
                BoW(sorted(counts), self.weights, cumulative_term_frequency=False)
            ], device="cpu")
        else:
            self.model = SentenceTransformer(MODEL, local_files_only=True, device="cpu")
        self.client = chromadb.PersistentClient(path=str(DB))
        key = hashlib.sha256((digest + MODEL + "v1" + repr(self.rows)).encode()).hexdigest()
        self.db = self.client.get_or_create_collection(
            "runbook-" + key[:32], embedding_function=None, metadata={"hnsw:space": "cosine"})
        missing = sorted(self.rows.keys() - set(self.db.get(include=[])["ids"]))
        self.added = len(missing)
        if missing:
            chunks = [self.rows[k][1] for k in missing]
            self.db.upsert(ids=missing, documents=chunks, embeddings=self.encode(chunks),
                           metadatas=[{"page": self.rows[k][0], "chunk_id": k} for k in missing])
        if self.db.count() != len(self.rows):
            raise RuntimeError("Incomplete index")
        self.pages = len({p for p, _ in self.rows.values()})

    def encode(self, texts):
        if MODEL == "bow":
            texts = [" ".join(words(t)) for t in texts]
        return self.model.encode(texts, normalize_embeddings=True, show_progress_bar=False).tolist()

    def search(self, question):
        result = self.db.query(query_embeddings=self.encode([question]), n_results=8)
        for k, doc, meta, distance in zip(*(result[x][0] for x in
                                           ("ids", "documents", "metadatas", "distances"))):
            if self.rows.get(k) == (meta["page"], doc) and meta["chunk_id"] == k:
                yield meta["page"], doc, 1 - distance


@lru_cache(maxsize=1)
def index():
    return Index()


if __name__ == "__main__":
    idx = index()
    print(f"{idx.pages} pages | {idx.db.count()} chunks | {idx.added} new | {MODEL}")
    print("Vector dimensions", len(idx.db.peek(1)["embeddings"][0]))
