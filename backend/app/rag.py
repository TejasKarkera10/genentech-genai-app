"""Retrieval over the clinical-trials corpus.

TF-IDF retrieval keeps the demo dependency-light and fully offline; the
`Retriever` interface (query -> ranked trials) is exactly what an embedding
/ vector-store retriever implements, so swapping in one is contained. The
corpus is loaded once and reused.
"""

from __future__ import annotations

from dataclasses import dataclass

from sklearn.feature_extraction.text import TfidfVectorizer
from sklearn.metrics.pairwise import cosine_similarity

from app.fetch_data import fetch


def _doc_text(t: dict) -> str:
    return " ".join(
        [
            t["title"],
            t["area"],
            " ".join(t.get("conditions", [])),
            " ".join(t.get("interventions", [])),
            t.get("summary", ""),
        ]
    )


@dataclass
class Retriever:
    """Lexical retrieval over trials, with light metadata filtering."""

    def __post_init__(self):
        self.trials = fetch()
        self.by_id = {t["nct_id"]: t for t in self.trials}
        self._vec = TfidfVectorizer(stop_words="english", ngram_range=(1, 2), min_df=1)
        self._matrix = self._vec.fit_transform(_doc_text(t) for t in self.trials)

    def search(
        self, query: str, k: int = 5, status: str | None = None
    ) -> list[dict]:
        q = self._vec.transform([query])
        scores = cosine_similarity(q, self._matrix)[0]
        order = scores.argsort()[::-1]
        out = []
        for i in order:
            if scores[i] <= 0:
                break
            trial = self.trials[i]
            if status and trial["status"] != status:
                continue
            out.append({**trial, "_score": round(float(scores[i]), 3)})
            if len(out) >= k:
                break
        return out

    def get(self, nct_id: str) -> dict | None:
        return self.by_id.get(nct_id.upper())


_retriever: Retriever | None = None


def get_retriever() -> Retriever:
    global _retriever
    if _retriever is None:
        _retriever = Retriever()
    return _retriever
