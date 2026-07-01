from __future__ import annotations

import argparse

from .phase1_bot import (
    Phase1Bot,
    extractive_answer,
    make_gemini_generator,
    make_ollama_generator,
)

# Human feedback logging. Imported lazily-safe: if the evaluation package isn't
# on the path for some reason, the bot still answers, just without logging.
try:
    from evaluation.human_feedback import log_feedback
except Exception:  # pragma: no cover
    log_feedback = None


def main() -> None:
    parser = argparse.ArgumentParser(description="Phase 1 doc-based help bot (BM25 + semantic + RRF).")
    parser.add_argument("query", nargs="*", help="Question to ask the help bot.")
    parser.add_argument("--docs", default="docs", help="Folder containing markdown help articles.")
    parser.add_argument("--top_k", type=int, default=3, help="Number of passages to fuse/return.")
    parser.add_argument(
        "--chunk-size",
        type=int,
        default=250,
        help="Max words per chunk for the sliding word-window chunker.",
    )
    parser.add_argument(
        "--chunk-overlap",
        type=float,
        default=0.10,
        help="Fraction of each chunk that overlaps the next (0.10 = 10%%). Fixed strategy only.",
    )
    parser.add_argument(
        "--chunk-strategy",
        choices=["fixed", "semantic"],
        default="fixed",
        help="fixed = sliding word window; semantic = split on embedding-similarity topic breaks.",
    )
    parser.add_argument(
        "--semantic-threshold",
        type=float,
        default=0.55,
        help="Cosine below this between consecutive sentences = topic break. Semantic strategy only.",
    )
    parser.add_argument(
        "--no-rerank",
        action="store_true",
        help="Disable the Stage-2 cross-encoder reranker (use RRF order only).",
    )
    parser.add_argument(
        "--rerank-candidates",
        type=int,
        default=20,
        help="How many Stage-1 candidates to rerank with the cross-encoder.",
    )
    parser.add_argument(
        "--threshold",
        type=float,
        default=0.25,
        help="Min top semantic score to answer; below this the bot says it couldn't find it.",
    )
    parser.add_argument(
        "--model",
        default="llama3.2:3b",
        help="Ollama model for answer generation (free/offline). Ignored with --extractive or --gemini.",
    )
    parser.add_argument(
        "--gemini",
        action="store_true",
        help="Use Google Gemini (free via AI Studio) for answers instead of Ollama.",
    )
    parser.add_argument(
        "--gemini-model",
        default="gemini-2.5-flash",
        help="Gemini model name (free tier). Used only with --gemini.",
    )
    parser.add_argument(
        "--api-key",
        default=None,
        help="Gemini API key. If omitted, the GEMINI_API_KEY env var is used.",
    )
    parser.add_argument(
        "--extractive",
        action="store_true",
        help="Skip the LLM entirely; return the top passage verbatim (zero cost).",
    )
    parser.add_argument("--interactive", action="store_true", help="Run in interactive mode.")
    parser.add_argument(
        "--feedback",
        action="store_true",
        help="After each answer, prompt for a thumbs up/down and log it to "
             "evaluation/feedback_log.jsonl (feeds Layer 3 of the eval matrix).",
    )
    args = parser.parse_args()

    if args.extractive:
        generator = extractive_answer
    elif args.gemini:
        generator = make_gemini_generator(model=args.gemini_model, api_key=args.api_key)
    else:
        generator = make_ollama_generator(model=args.model)
    bot = Phase1Bot(
        docs_path=args.docs,
        min_semantic_score=args.threshold,
        generate_answer=generator,
        chunk_size=args.chunk_size,
        chunk_overlap_ratio=args.chunk_overlap,
        chunk_strategy=args.chunk_strategy,
        semantic_threshold=args.semantic_threshold,
        use_reranker=not args.no_rerank,
        rerank_candidates=args.rerank_candidates,
    )
    bot.build_index()

    def ask(query_text: str) -> None:
        result = bot.answer(query_text, top_k=args.top_k)
        print("\nQUESTION:")
        print(query_text)
        print("\nANSWER:")
        print(result["answer"])
        unique_sources = []
        if result["grounded"]:
            print("\nSOURCES:")
            for source in result["sources"]:
                if source not in unique_sources:
                    unique_sources.append(source)
            for index, source in enumerate(unique_sources, start=1):
                print(f"{index}. {source['title']} ({source['source']})")

        # ----- Human feedback (Layer 3) -----
        # Only prompt when --feedback is on, we're interactive, and logging works.
        if args.feedback and args.interactive and log_feedback is not None:
            vote = input("\nWas this helpful? [u]p / [d]own / [s]kip: ").strip().lower()
            if vote in {"u", "up", "y", "yes"}:
                vote = "up"
            elif vote in {"d", "down", "n", "no"}:
                vote = "down"
            else:
                vote = None  # skip / empty / anything else
            if vote:
                comment = input("Optional comment (Enter to skip): ").strip()
                log_feedback(
                    question=query_text,
                    answer=result["answer"],
                    vote=vote,
                    sources=[s["source"] for s in unique_sources],
                    grounded=result["grounded"],
                    comment=comment,
                )
                print(f"  Logged 👍 thumbs-up." if vote == "up" else "  Logged 👎 thumbs-down.")

    if args.interactive:
        print("Phase 1 help bot. Type a question and press Enter. Type 'quit' to exit.")
        while True:
            query_text = input("\n> ").strip()
            if query_text.lower() in {"quit", "exit", "q"}:
                break
            if not query_text:
                continue
            ask(query_text)
    else:
        if not args.query:
            parser.error("Please provide a query or use --interactive.")
        ask(" ".join(args.query))


if __name__ == "__main__":
    main()