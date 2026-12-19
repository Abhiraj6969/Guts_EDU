"""Page-aware local retrieval, with optional CPU multilingual embeddings."""

import re

import faiss
import fitz
import httpx
import numpy as np
from rank_bm25 import BM25Okapi


def chunks(name, content):
    if name.lower().endswith(".pdf"):
        with fitz.open(stream=content, filetype="pdf") as doc:
            if len(doc) > 300:
                raise ValueError("PDF exceeds 300 pages")
            pages = [page.get_text() for page in doc]
    else:
        pages = [content.decode("utf-8-sig")]
    result = []
    for page, text in enumerate(pages, 1):
        section, buffer = "", ""
        for line in text.splitlines():
            if line.startswith("#") or len(buffer) + len(line) > 850:
                if buffer.strip():
                    result.append((name, page, section, buffer.strip()))
                buffer = ""
            if line.startswith("#"):
                section = line.lstrip("# ").strip()[:200]
            for start in range(0, len(line), 850):
                if start:
                    result.append((name, page, section, buffer.strip()))
                    buffer = ""
                buffer += line[start : start + 850] + "\n"
        if buffer.strip():
            result.append((name, page, section, buffer.strip()))
    if not 0 < len(result) <= 750:
        raise ValueError("Document must contain 1 to 750 readable passages")
    return result


def embeddings(texts):
    with httpx.Client(trust_env=False, timeout=60) as client:
        res = client.post(
            "http://127.0.0.1:11434/api/embed",
            json={"model": "bge-m3", "input": texts, "options": {"num_gpu": 0}},
        )
        res.raise_for_status()
        vectors = np.asarray(res.json()["embeddings"], dtype="float32")
        faiss.normalize_L2(vectors)
        return vectors


def retrieve(rows, query):
    if not rows:
        return []

    def tokens(s):
        return re.findall(r"[\w\u0900-\u097f]+", s.casefold())

    docs = [tokens(row["body"]) for row in rows]
    terms = tokens(query)
    if not any(docs):
        return []
    scores = BM25Okapi(docs).get_scores(terms)
    sparse = [i for i in np.argsort(-scores) if set(terms).intersection(docs[i])]
    ranks = {}

    def add(indices):
        for rank, i in enumerate(indices[:20]):
            ranks[i] = ranks.get(i, 0) + 1 / (60 + rank + 1)

    add(sparse)
    dense = [i for i, r in enumerate(rows) if r["vector"]]
    if dense:
        try:
            vectors = np.stack([np.frombuffer(rows[i]["vector"], dtype="float32") for i in dense])
            index = faiss.IndexFlatIP(vectors.shape[1])
            index.add(vectors)
            distances, ids = index.search(embeddings([query]), min(20, len(dense)))
            add([dense[i] for i, d in zip(ids[0], distances[0]) if d >= 0.45])
        except (httpx.HTTPError, ValueError):
            pass
    result, seen = [], set()
    for i in sorted(ranks, key=ranks.get, reverse=True):
        row = rows[i]
        if row["body"] not in seen:
            result.append({k: row[k] for k in ("title", "page", "section", "body")})
            seen.add(row["body"])
        if len(result) == 3:
            break
    return result
