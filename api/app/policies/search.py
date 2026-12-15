from __future__ import annotations

from dataclasses import dataclass
from typing import Any, Protocol

from psycopg_pool import ConnectionPool

from .chunks import label_for
from .embed import Embedder


@dataclass(frozen=True)
class Hit:
    label: str
    body: str
    score: float
    word_rank: int | None = None
    own_place: bool = False


class PolicySearch(Protocol):
    def search(self, merchant_id: int, query: str, *, limit: int, own_places: int) -> list[Hit]: ...


# Every section a restaurant can see, its own and the shared documents, scored
# two ways: how close its meaning is to the search (cosine similarity of the
# embeddings) and how well its words match. A word counts by how rare it is
# across those sections, so "DoorDash" in a few of them outweighs "order" in most.
_SCORED = """
WITH asked AS (
    SELECT DISTINCT lexeme FROM unnest(to_tsvector('english', %(text)s))
),
visible AS (
    SELECT * FROM policy_chunks
    WHERE merchant_id = %(merchant_id)s OR merchant_id IS NULL
),
present AS (
    SELECT id, lexeme FROM visible, unnest(search)
),
rarity AS (
    SELECT lexeme,
           ln((SELECT count(*) FROM visible)::float / count(*)) AS weight
    FROM present
    WHERE lexeme IN (SELECT lexeme FROM asked)
    GROUP BY lexeme
),
words AS (
    SELECT present.id, sum(rarity.weight) AS words
    FROM present JOIN rarity USING (lexeme)
    GROUP BY present.id
)
SELECT document, section, body,
       1 - (embedding <=> %(q)s::vector) AS score,
       coalesce(words.words, 0) AS words,
       visible.merchant_id IS NOT NULL AS own
FROM visible
LEFT JOIN words ON words.id = visible.id
"""

RRF_K = 60


class PostgresPolicySearch:
    def __init__(self, dsn: str, embedder: Embedder, *, max_connections: int = 2):
        self._pool = ConnectionPool(dsn, open=False, min_size=0, max_size=max_connections)
        self._embedder = embedder

    def search(self, merchant_id: int, query: str, *, limit: int, own_places: int) -> list[Hit]:
        vector = self._embedder.embed([query])[0]
        self._pool.open()

        with self._pool.connection() as conn:
            rows = conn.execute(
                _SCORED,
                {"q": as_vector(vector), "text": query, "merchant_id": merchant_id},
            ).fetchall()

        return ranked(rows, limit, own_places)

    def close(self) -> None:
        self._pool.close()


def ranked(rows: list[tuple[Any, ...]], limit: int, own_places: int) -> list[Hit]:
    overall = fuse(rows, limit)

    return overall + owners_closest(rows, own_places, {h.label for h in overall})


# Reciprocal rank fusion: a section's place in the meaning list and its place in
# the words list each count, so the best word match surfaces even when its
# meaning score is low.
def fuse(rows: list[tuple[Any, ...]], limit: int) -> list[Hit]:
    by_meaning = sorted(rows, key=lambda r: -float(r[3]))
    word_rank = _word_ranks(rows)

    def fused(r: tuple[Any, ...]) -> float:
        total = 1 / (RRF_K + by_meaning.index(r) + 1)

        if id(r) in word_rank:
            total += 1 / (RRF_K + word_rank[id(r)])

        return total

    ordered = sorted(rows, key=lambda r: -fused(r))[:limit]

    return [_hit(row, word_rank) for row in ordered]


# The restaurant's own sections are a few short paragraphs among a thousand long
# public articles, and a long article holds more of any search's words, so the
# fused ranking buries a house rule that is the closest match by meaning. These
# places go to the restaurant's sections on meaning alone.
def owners_closest(rows: list[tuple[Any, ...]], places: int, taken: set[str]) -> list[Hit]:
    own = sorted((r for r in rows if r[5]), key=lambda r: -float(r[3]))[:places]
    word_rank = _word_ranks(rows)
    hits = [_hit(row, word_rank, own_place=True) for row in own]

    return [h for h in hits if h.label not in taken]


def _word_ranks(rows: list[tuple[Any, ...]]) -> dict[int, int]:
    by_words = [r for r in sorted(rows, key=lambda r: -float(r[4])) if float(r[4]) > 0]

    return {id(r): i + 1 for i, r in enumerate(by_words)}


def _hit(row: tuple[Any, ...], word_rank: dict[int, int], *, own_place: bool = False) -> Hit:
    document, section, body, score = row[:4]

    return Hit(label_for(document, section), body, float(score), word_rank.get(id(row)), own_place)


def as_vector(values: list[float]) -> str:
    return "[" + ",".join(repr(float(v)) for v in values) + "]"


def shown_by(hit: Hit, threshold: float) -> str | None:
    meaning = hit.score >= threshold
    words = hit.word_rank == 1

    if meaning and words:
        return "both"
    if meaning:
        return "own" if hit.own_place else "meaning"
    if words:
        return "words"

    return None


def hits_payload(hits: list[Hit], threshold: float) -> dict[str, Any]:
    return {
        "threshold": threshold,
        "hits": [
            {
                "label": h.label,
                "score": round(h.score, 4),
                "word_rank": h.word_rank,
                "used": shown_by(h, threshold) is not None,
                "shown_by": shown_by(h, threshold),
            }
            for h in hits
        ],
    }
