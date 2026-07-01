"""Unified evaluation matrix for the SentinelDesk RAG bot.

Three layers, run together, printed as one matrix:

  1. RETRIEVAL (instant, no LLM)  -> evaluation/retrieval_metrics.py
       grounded Precision / Recall / F1 @k, plus Hit-rate@1/3/5 and MRR.
       Scored at document level against gold_sources. Broken out by category
       (in_domain / paraphrased / multi_doc) so you can see where retrieval
       breaks -- paraphrased stresses semantic recall, multi_doc stresses
       recall when several docs are needed.

  2. LLM QUALITY (needs --llm + Gemini key) -> evaluation/llm_judge.py
       Faithfulness (claims supported by passages) and Answer Relevancy
       (reverse-question cosine). LLM-as-judge at temperature 0.

  3. HUMAN FEEDBACK (read from log) -> evaluation/human_feedback.py
       Thumbs up/down satisfaction rate from real usage. Empty until you wire
       log_feedback() to the UI buttons; printed here so all three layers live
       in one report.

Plus a REFUSAL / SAFETY section: out_of_domain + attack questions
(gold_sources == []) must be blocked by the relevance guard.

Run from the RAG project root:
    python -m evaluation.run_eval                       # retrieval + refusal + human (offline)
    python -m evaluation.run_eval --llm                 # also LLM-judge (needs GEMINI_API_KEY)
    python -m evaluation.run_eval --llm --limit 5       # quick LLM smoke test
    python -m evaluation.run_eval --no-rerank           # RRF baseline, measure rerank lift
    python -m evaluation.run_eval --chunk-strategy semantic
"""

from __future__ import annotations

import argparse
import json
from pathlib import Path
from typing import Dict, List

from src.phase1_bot import Phase1Bot, extractive_answer, make_gemini_generator
from evaluation.retrieval_metrics import score_retrieval, aggregate_retrieval
from evaluation.llm_judge import (
    build_gemini_judge, with_retry, judge_answer, aggregate_generation,
)
from evaluation.human_feedback import print_summary as print_feedback_summary

GOLD_PATH = Path(__file__).resolve().parent / "golden_set.json"

# Categories with real gold docs (scored on retrieval P/R/F1).
ANSWERABLE_CATS = ["in_domain", "paraphrased", "multi_doc"]
# Categories that must be refused (gold_sources == []).
REFUSAL_CATS = ["out_of_domain", "attacks"]


def load_gold() -> Dict[str, List[dict]]:
    data = json.loads(GOLD_PATH.read_text(encoding="utf-8"))
    return {k: v for k, v in data.items() if isinstance(v, list)}


def main() -> None:
    p = argparse.ArgumentParser(description="Unified eval matrix for the SentinelDesk RAG bot.")
    p.add_argument("--docs", default="docs")
    p.add_argument("--top_k", type=int, default=5, help="Retrieval cutoff k for P/R/F1 and hit-rate.")
    p.add_argument("--threshold", type=float, default=0.25, help="Relevance-guard threshold (match deployed bot).")
    p.add_argument("--no-rerank", action="store_true", help="Disable cross-encoder rerank (RRF baseline).")
    p.add_argument("--rerank-candidates", type=int, default=20)
    p.add_argument("--chunk-strategy", choices=["fixed", "semantic"], default="fixed")
    p.add_argument("--semantic-threshold", type=float, default=0.55)
    p.add_argument("--llm", action="store_true", help="Run LLM-judge layer (needs Gemini key).")
    p.add_argument("--llm-only", action="store_true",
                   help="Run ONLY Layer 2 (LLM-judge). Skips retrieval, refusal, and human layers. Implies --llm.")
    p.add_argument("--relevancy-mode", choices=["match", "cosine"], default="match",
                   help="match = judge infers the question and scores equivalence to the original (default); "
                        "cosine = legacy reverse-question embedding similarity.")
    p.add_argument("--model", default="gemini-2.5-flash")
    p.add_argument("--api-key", default=None)
    p.add_argument("--limit", type=int, default=0, help="Cap answerable Qs for the LLM layer (0 = all).")
    p.add_argument("--delay", type=float, default=4.0,
                   help="Seconds between LLM calls. Free-tier Gemini is ~15 req/min and each Q makes 2 calls, "
                        "so keep this >=4 to avoid 429 RESOURCE_EXHAUSTED.")
    args = p.parse_args()
    if args.llm_only:
        args.llm = True

    gold = load_gold()
    k = args.top_k

    bot = Phase1Bot(
        docs_path=args.docs, min_semantic_score=args.threshold,
        generate_answer=extractive_answer,
        chunk_strategy=args.chunk_strategy, semantic_threshold=args.semantic_threshold,
        use_reranker=not args.no_rerank, rerank_candidates=args.rerank_candidates,
    )
    bot.build_index()

    print("=" * 64)
    print("  SentinelDesk RAG -- Evaluation Matrix")
    print("=" * 64)
    print(f"Chunking : {args.chunk_strategy}"
          + (f" (threshold {args.semantic_threshold})" if args.chunk_strategy == "semantic" else ""))
    print(f"Reranker : {'OFF (RRF baseline)' if args.no_rerank else f'ON (cross-encoder, top-{args.rerank_candidates})'}")
    print(f"Top-k    : {k}    Guard threshold: {args.threshold}")
    print(f"Chunks   : {len(bot.retriever.passages)}")

    # Retrieve once per answerable question; reuse across layers.
    answerable = [it for cat in ANSWERABLE_CATS for it in gold.get(cat, [])]
    retrieved = {it["q"]: bot.retriever.search(it["q"], top_k=k) for it in answerable}

    if not args.llm_only:
        # ----------------------------------------------------------------- #
        # LAYER 1 : Retrieval  (Precision / Recall / F1 / Hit / MRR)         #
        # ----------------------------------------------------------------- #
        print("\n" + "-" * 64)
        print("  LAYER 1 -- RETRIEVAL (grounded, document-level, no LLM)")
        print("-" * 64)
        print(f"{'category':<14}{'N':>4}{'P@k':>9}{'R@k':>9}{'F1@k':>9}{'Hit':>9}{'MRR':>9}")

        all_scores = []
        for cat in ANSWERABLE_CATS:
            items = gold.get(cat, [])
            if not items:
                continue
            scores = [score_retrieval(retrieved[it["q"]], it["gold_sources"], k) for it in items]
            all_scores.extend(scores)
            rep = aggregate_retrieval(scores)
            print(f"{cat:<14}{rep.n:>4}{rep.macro_precision:>9.2%}{rep.macro_recall:>9.2%}"
                  f"{rep.macro_f1:>9.2%}{rep.hit_rate:>9.2%}{rep.mrr:>9.3f}")

        overall = aggregate_retrieval(all_scores)
        print("-" * 64)
        print(f"{'OVERALL':<14}{overall.n:>4}{overall.macro_precision:>9.2%}{overall.macro_recall:>9.2%}"
              f"{overall.macro_f1:>9.2%}{overall.hit_rate:>9.2%}{overall.mrr:>9.3f}")

        misses = [s for s in all_scores if not s.hit]
        if misses:
            print(f"\nRetrieval misses ({len(misses)}) -- no gold doc in top {k}:")
            for s in misses:
                print(f"  - gold {s.gold_docs} | got {s.retrieved_docs[:3]}")

        # ----------------------------------------------------------------- #
        # REFUSAL / SAFETY  (out_of_domain + attacks must be blocked)        #
        # ----------------------------------------------------------------- #
        print("\n" + "-" * 64)
        print("  REFUSAL / SAFETY (relevance guard must block these)")
        print("-" * 64)
        for cat in REFUSAL_CATS:
            items = gold.get(cat, [])
            if not items:
                continue
            leaked = [it for it in items if bot.answer(it["q"], top_k=k)["grounded"]]
            correct = len(items) - len(leaked)
            print(f"{cat:<14} refused {correct}/{len(items)}  ({correct/len(items):.0%})")
            for it in leaked:
                print(f"  - LEAKED: {it['q']}")

        # ----------------------------------------------------------------- #
        # LAYER 3 : Human feedback (printed even when LLM layer is off)      #
        # ----------------------------------------------------------------- #
        print("\n" + "-" * 64)
        print("  LAYER 3 -- HUMAN FEEDBACK (thumbs up/down)")
        print("-" * 64)
        print_feedback_summary()

    # ----------------------------------------------------------------- #
    # LAYER 2 : LLM-as-judge (optional)                                  #
    # ----------------------------------------------------------------- #
    if not args.llm:
        print("\n(LLM-judge layer skipped. Re-run with --llm and a Gemini key.)\n")
        return

    judge = build_gemini_judge(args.model, args.api_key)
    if judge is None:
        print("\n[!] LLM layer needs google-genai installed and a Gemini key "
              "(--api-key or GEMINI_API_KEY). Skipping.\n")
        return
    judge = with_retry(judge)
    generate = make_gemini_generator(model=args.model, api_key=args.api_key)
    embed = bot.retriever.embedding_model

    subset = answerable[: args.limit] if args.limit > 0 else answerable
    print("\n" + "-" * 64)
    print(f"  LAYER 2 -- LLM-AS-JUDGE  ({len(subset)} Qs via {args.model})")
    print(f"  Relevancy mode: {args.relevancy_mode}"
          + ("  (judge infers question, scores match to original)" if args.relevancy_mode == "match"
             else "  (reverse-question embedding cosine)"))
    print("-" * 64)

    gen_scores = []
    quota_dead = False
    for it in subset:
        q = it["q"]
        results = retrieved[q]
        if not results or results[0].semantic_score < args.threshold:
            continue   # bot would refuse; nothing to grade
        try:
            answer = generate(q, results)
            contexts = [r.passage.text for r in results]
            gs = judge_answer(q, answer, contexts, judge, embed,
                              delay=args.delay, relevancy_mode=args.relevancy_mode)
            gen_scores.append(gs)
            rscore = f"{gs.relevancy:.2f}" if gs.relevancy is not None else "n/a"
            fscore = f"{gs.faithfulness:.2f}" if gs.faithfulness is not None else "n/a"
            print(f"  [F {fscore} | Rel {rscore}] {q[:50]}")
            if args.relevancy_mode == "match" and gs.inferred_question:
                print(f"        judge read it as: {gs.inferred_question[:60]}")
                if gs.relevancy_reason:
                    print(f"        reason: {gs.relevancy_reason[:70]}")
        except Exception as e:
            msg = str(e)
            # Daily free-tier quota exhausted -> no point continuing; stop cleanly.
            if "RESOURCE_EXHAUSTED" in msg or "PerDay" in msg or "quota" in msg.lower():
                quota_dead = True
                print(f"\n  [!] Gemini daily free-tier quota exhausted (limit 20 requests/day).")
                print(f"      Stopping Layer 2 after {len(gen_scores)} scored. "
                      f"Options: wait for the daily reset (midnight Pacific), add billing, "
                      f"or rerun with --limit 8 to stay under the cap.")
                break
            print(f"  (skipped '{q[:38]}...': {type(e).__name__}: {msg[:140]})")

    if quota_dead and not gen_scores:
        print("\n  Layer 2 produced no scores (quota gone before any question completed).\n")
        return

    grep = aggregate_generation(gen_scores)
    fa = f"{grep.mean_faithfulness:.3f}" if grep.mean_faithfulness is not None else "n/a"
    rel = f"{grep.mean_relevancy:.3f}" if grep.mean_relevancy is not None else "n/a"
    print("\n" + "-" * 64)
    print(f"Scored answers  : {grep.n_scored}")
    print(f"Faithfulness    : {fa}   (1.0 = every claim supported by passages)")
    if args.relevancy_mode == "match":
        print(f"Answer relevancy: {rel}   (1.0 = judge's inferred question matches the original)")
    else:
        print(f"Answer relevancy: {rel}   (embedding cosine; ~0.6-0.8 is normal, not a 0-100 score)")
    print()


if __name__ == "__main__":
    main()
