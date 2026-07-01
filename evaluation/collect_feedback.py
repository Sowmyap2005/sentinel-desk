"""Collect human feedback in the terminal by replaying golden-set questions.

Walks the golden set one question at a time, shows the bot's answer + sources,
and asks you to vote up / down / skip. Each vote is appended to
evaluation/feedback_log.jsonl via log_feedback(), so after a session
`python -m evaluation.run_eval` (Layer 3) shows a real satisfaction rate and a
thumbs-down backlog instead of "no feedback logged yet".

This is the fast way to populate Layer 3: you're voting on prepared questions,
not typing your own. Same log, same aggregation as the live bot's --feedback
prompt -- this just front-loads the data collection.

Run from the project root:
    python -m evaluation.collect_feedback                 # all answerable Qs, extractive
    python -m evaluation.collect_feedback --gemini        # use Gemini answers
    python -m evaluation.collect_feedback --gemini --agentic   # vote on the FINAL agentic system
    python -m evaluation.collect_feedback --limit 10      # just the first 10
    python -m evaluation.collect_feedback --shuffle       # random order
    python -m evaluation.collect_feedback --include-refusals   # also vote on OOD/attacks

Controls per question:  u = thumbs up   d = thumbs down   s = skip   q = quit
"""

from __future__ import annotations

import argparse
import json
import random
from pathlib import Path
from typing import List

from src.phase1_bot import (
    Phase1Bot, extractive_answer, make_gemini_generator, make_ollama_generator,
)
from src.agentic_bot import AgenticBot
from evaluation.human_feedback import log_feedback, print_summary

GOLD_PATH = Path(__file__).resolve().parent / "golden_set.json"
ANSWERABLE_CATS = ["in_domain", "paraphrased", "multi_doc"]
REFUSAL_CATS = ["out_of_domain", "attacks"]


def gather_questions(include_refusals: bool) -> List[dict]:
    gold = json.loads(GOLD_PATH.read_text(encoding="utf-8"))
    cats = ANSWERABLE_CATS + (REFUSAL_CATS if include_refusals else [])
    items = []
    for cat in cats:
        for it in gold.get(cat, []):
            items.append({"q": it["q"], "category": it.get("category", cat)})
    return items


def main() -> None:
    p = argparse.ArgumentParser(description="Replay golden-set questions and vote in the terminal.")
    p.add_argument("--docs", default="docs")
    p.add_argument("--top_k", type=int, default=3, help="Passages per answer (match the deployed bot).")
    p.add_argument("--threshold", type=float, default=0.25)
    p.add_argument("--chunk-strategy", choices=["fixed", "semantic"], default="fixed")
    p.add_argument("--semantic-threshold", type=float, default=0.55)
    p.add_argument("--no-rerank", action="store_true")
    p.add_argument("--agentic", action="store_true",
                   help="Collect feedback on the AGENTIC bot's output (routing, tools, guardrails, "
                        "reflection) instead of the base RAG bot. This evaluates the final system.")
    p.add_argument("--gemini", action="store_true", help="Generate answers with Gemini (needs key).")
    p.add_argument("--gemini-model", default="gemini-2.5-flash")
    p.add_argument("--ollama", action="store_true", help="Generate answers with a local Ollama model.")
    p.add_argument("--api-key", default=None)
    p.add_argument("--limit", type=int, default=0, help="Only the first N questions (0 = all).")
    p.add_argument("--shuffle", action="store_true", help="Randomise question order.")
    p.add_argument("--include-refusals", action="store_true",
                   help="Also replay out-of-domain + attack questions (vote on whether the refusal was right).")
    args = p.parse_args()

    # Pick the answer generator.
    if args.gemini:
        generate = make_gemini_generator(model=args.gemini_model, api_key=args.api_key)
        # Pre-flight: make_gemini_generator falls back SILENTLY to extractive on
        # any failure (no key, bad key, quota). Detect that now so you're not
        # voting on raw passages thinking they're Gemini answers.
        import os
        probe_key = args.api_key or os.environ.get("GEMINI_API_KEY")
        if not probe_key:
            print("\n[!] --gemini given but no API key found "
                  "(set GEMINI_API_KEY or pass --api-key).")
            print("    Answers would silently fall back to raw passages. Fix the key, then rerun.\n")
            raise SystemExit(1)
        # Try one real call so a bad key / exhausted quota surfaces up front.
        try:
            from google import genai
            from google.genai import types
            _client = genai.Client(api_key=probe_key)
            _client.models.generate_content(
                model=args.gemini_model, contents="ping",
                config=types.GenerateContentConfig(max_output_tokens=5),
            )
            print(f"[ok] Gemini reachable ({args.gemini_model}). Answers will be LLM-generated.\n")
        except Exception as e:
            print(f"\n[!] Gemini call failed: {type(e).__name__}: {str(e)[:160]}")
            if "429" in str(e) or "RESOURCE_EXHAUSTED" in str(e):
                print("    -> Free-tier quota exhausted. Wait for the quota window to reset, "
                      "add billing, or run without --gemini (extractive).")
            print("    Not starting -- you'd be voting on raw passages, not Gemini answers.\n")
            raise SystemExit(1)
    elif args.ollama:
        generate = make_ollama_generator()
    else:
        generate = extractive_answer
        print("[note] Extractive mode: answers are raw top passages (markdown and all). "
              "Use --gemini or --ollama for clean prose answers.\n")

    bot = Phase1Bot(
        docs_path=args.docs, min_semantic_score=args.threshold,
        generate_answer=generate,
        chunk_strategy=args.chunk_strategy, semantic_threshold=args.semantic_threshold,
        use_reranker=not args.no_rerank,
    )
    bot.build_index()

    # When --agentic, vote on the FINAL system (agent), not the base RAG bot.
    # The agent uses an LLM for manager planning / reflection / decomposition;
    # offline it still does guardrails + keyword routing + tool calls.
    agent = None
    if args.agentic:
        llm = None
        if args.gemini:
            from evaluation.llm_judge import build_gemini_judge, with_retry
            judge = build_gemini_judge(args.gemini_model, args.api_key)
            llm = with_retry(judge) if judge is not None else None
        agent = AgenticBot(
            bot, llm=llm,
            use_input_guard=True, use_output_guard=True,
            use_manager_llm=bool(llm), use_decomposition=bool(llm), use_reflection=bool(llm),
        )
        print("[mode] Voting on the AGENTIC bot's output (the final system).\n")

    items = gather_questions(args.include_refusals)
    if args.shuffle:
        random.shuffle(items)
    if args.limit > 0:
        items = items[: args.limit]

    print("=" * 60)
    print("  Human feedback collection -- vote on each answer")
    print("=" * 60)
    print(f"Questions: {len(items)}   |   u=up  d=down  s=skip  q=quit")
    print("Votes are appended to evaluation/feedback_log.jsonl\n")

    voted = 0
    for idx, it in enumerate(items, start=1):
        q = it["q"]

        # Get the answer from the agent (final system) or the base bot.
        if agent is not None:
            ar = agent.answer(q)
            answer_text = ar.answer
            grounded = ar.grounded
            source_list = ar.sources
            extra = f"  [route: {ar.route}" + (f", tool: {ar.tool_called}" if ar.tool_called else "") + "]"
        else:
            result = bot.answer(q, top_k=args.top_k)
            answer_text = result["answer"]
            grounded = result["grounded"]
            source_list = result["sources"]
            extra = ""

        print("-" * 60)
        print(f"[{idx}/{len(items)}]  ({it['category']}){extra}")
        print(f"Q: {q}")
        print(f"\nA: {answer_text}")
        unique_sources = []
        if grounded:
            for s in source_list:
                if s not in unique_sources:
                    unique_sources.append(s)
            srcs = ", ".join(s["source"] for s in unique_sources)
            print(f"Sources: {srcs}")
        else:
            print("(refused / blocked -- not grounded)")

        vote = input("\nVote [u/d/s/q]: ").strip().lower()
        if vote in {"q", "quit"}:
            print("\nStopping early.")
            break
        if vote in {"u", "up"}:
            vote = "up"
        elif vote in {"d", "down"}:
            vote = "down"
        else:
            print("  skipped")
            continue

        comment = input("Comment (Enter to skip): ").strip()
        log_feedback(
            question=q,
            answer=answer_text,
            vote=vote,
            sources=[s["source"] for s in unique_sources],
            grounded=grounded,
            comment=comment,
        )
        voted += 1
        print(f"  logged {'up' if vote == 'up' else 'down'}")

    print("\n" + "=" * 60)
    print(f"Session done. Logged {voted} votes this run.")
    print_summary()


if __name__ == "__main__":
    main()