"""Retrieval metrics: grounded Precision / Recall / F1 @k (plus Hit-rate, MRR).

This is the RETRIEVAL half of the eval matrix. It scores *which documents the
retriever surfaced* against the gold documents that actually answer the
question -- no LLM involved, runs instantly.

Why precision/recall/F1 and not just Hit-rate?
  Hit-rate@k and MRR only ask "did the gold doc show up, and how high?" They say
  nothing about how much junk came along. For a policy assistant that feeds
  retrieved chunks into an LLM, junk chunks dilute the context and invite
  hallucination, so we want to penalise over-retrieval too.

  We score at the DOCUMENT level (the .md a chunk came from), because gold labels
  are document-level and chunk ids shift whenever docs are edited.

  For a query with gold set G (the gold .md files) and the set R of distinct
  source docs among the top-k retrieved chunks:

      precision@k = |R ∩ G| / |R|     (of the docs we surfaced, how many were right)
      recall@k    = |R ∩ G| / |G|     (of the docs we should have found, how many we got)
      f1@k        = harmonic mean of the two

  We report the MACRO average (mean of per-query scores) so every question counts
  equally regardless of how many gold docs it has. Single-doc questions make
  recall@k binary (0 or 1); multi_doc questions are where recall really bites.

Refusal questions (gold_sources == []) are scored separately as refusal accuracy,
not folded into P/R/F1 (there's no gold doc to retrieve).
"""

from __future__ import annotations

from dataclasses import dataclass
from typing import List, Optional, Sequence

from src.phase1_bot import RetrievalResult


@dataclass
class RetrievalScore:
    precision: float
    recall: float
    f1: float
    hit: bool                 # was at least one gold doc in top-k?
    reciprocal_rank: float    # 1/rank of first gold doc, else 0
    retrieved_docs: List[str]
    gold_docs: List[str]


def _distinct_sources(results: Sequence[RetrievalResult], k: int) -> List[str]:
    """Distinct source .md files among the top-k retrieved chunks, order kept.

    Document-level dedup: two chunks from password_policy.md count as one doc,
    so precision reflects distinct documents pulled in, not chunk count.
    """
    seen: List[str] = []
    for r in results[:k]:
        src = r.passage.source
        if src not in seen:
            seen.append(src)
    return seen


def score_retrieval(
    results: Sequence[RetrievalResult],
    gold_sources: Sequence[str],
    k: int,
) -> RetrievalScore:
    """Precision/Recall/F1/Hit/RR for one query at cutoff k (document level)."""
    retrieved = _distinct_sources(results, k)
    gold = list(dict.fromkeys(gold_sources))   # dedup, keep order

    retrieved_set = set(retrieved)
    gold_set = set(gold)
    hits = retrieved_set & gold_set

    precision = len(hits) / len(retrieved_set) if retrieved_set else 0.0
    recall = len(hits) / len(gold_set) if gold_set else 0.0
    f1 = (2 * precision * recall / (precision + recall)) if (precision + recall) else 0.0

    # Reciprocal rank of the first gold doc in the retrieved order.
    rr = 0.0
    for i, src in enumerate(retrieved, start=1):
        if src in gold_set:
            rr = 1.0 / i
            break

    return RetrievalScore(
        precision=precision,
        recall=recall,
        f1=f1,
        hit=bool(hits),
        reciprocal_rank=rr,
        retrieved_docs=retrieved,
        gold_docs=gold,
    )


@dataclass
class RetrievalReport:
    n: int
    macro_precision: float
    macro_recall: float
    macro_f1: float
    hit_rate: float
    mrr: float
    per_query: List[RetrievalScore]


def aggregate_retrieval(scores: List[RetrievalScore]) -> RetrievalReport:
    """Macro-average a list of per-query scores into one report."""
    n = len(scores)
    if n == 0:
        return RetrievalReport(0, 0.0, 0.0, 0.0, 0.0, 0.0, [])
    return RetrievalReport(
        n=n,
        macro_precision=sum(s.precision for s in scores) / n,
        macro_recall=sum(s.recall for s in scores) / n,
        macro_f1=sum(s.f1 for s in scores) / n,
        hit_rate=sum(1 for s in scores if s.hit) / n,
        mrr=sum(s.reciprocal_rank for s in scores) / n,
        per_query=scores,
    )
