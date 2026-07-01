"""LLM-as-judge: generation quality (faithfulness + answer relevancy).

This is the LLM-QUALITY half of the eval matrix. It judges the *generated
answer*, not retrieval. It needs a Gemini key (the judge is an LLM), so it's the
slow/optional half -- gate it behind --llm in the runner.

Two judged metrics, both 0-1, higher is better:

  Faithfulness (groundedness): does the answer only state things the retrieved
    passages support? The judge splits the answer into atomic claims and counts
    how many are backed by the passages. Score = supported / total. This is the
    single most important generation metric for a policy bot -- an unfaithful
    answer is a confidently-wrong policy statement. Refusals / no-claim answers
    return None (nothing to check) and are dropped from the average.

  Answer relevancy: does the answer actually address the question? The judge
    reverse-generates questions the answer would answer; we embed those and the
    original question and take mean cosine similarity. High = the answer stays
    on the asked topic instead of drifting.

The judge runs at temperature 0 for repeatability. Both prompts force strict
output formats so parsing is deterministic.
"""

from __future__ import annotations

import json
import os
import time
from dataclasses import dataclass
from typing import Callable, List, Optional

import numpy as np

JudgeFn = Callable[[str], str]


# --------------------------------------------------------------------------- #
# Judge construction                                                          #
# --------------------------------------------------------------------------- #
def build_gemini_judge(model: str = "gemini-2.5-flash", api_key: Optional[str] = None) -> Optional[JudgeFn]:
    """Return call(prompt) -> text at temperature 0, or None if unavailable."""
    try:
        from google import genai
        from google.genai import types
    except ImportError:
        return None

    key = api_key or os.environ.get("GEMINI_API_KEY")
    if not key:
        return None
    client = genai.Client(api_key=key)

    def call(prompt: str, system: Optional[str] = None, max_tokens: int = 1024) -> str:
        resp = client.models.generate_content(
            model=model,
            contents=prompt,
            config=types.GenerateContentConfig(
                system_instruction=system,
                temperature=0.0,
                max_output_tokens=max_tokens,
            ),
        )
        return (resp.text or "").strip()

    return call


def with_retry(judge: JudgeFn, attempts: int = 3, base_delay: float = 5.0) -> JudgeFn:
    """Wrap a judge so it retries only on transient (rate-limit / 5xx) errors."""
    def wrapped(prompt: str) -> str:
        for attempt in range(attempts):
            try:
                return judge(prompt)
            except Exception as e:
                msg = str(e)
                transient = any(s in msg for s in ("429", "RESOURCE_EXHAUSTED", "503", "UNAVAILABLE", "500"))
                if transient and attempt < attempts - 1:
                    time.sleep(base_delay * (attempt + 1))
                    continue
                raise
        return ""
    return wrapped


# --------------------------------------------------------------------------- #
# Prompts                                                                     #
# --------------------------------------------------------------------------- #
FAITHFULNESS_PROMPT = (
    "You are evaluating whether an ANSWER is grounded in the given PASSAGES.\n"
    "Break the ANSWER into standalone factual claims. For each claim, decide if "
    "it is directly supported by the PASSAGES.\n"
    "Reply with ONLY a JSON object, no other text, in this exact form:\n"
    '{{"total_claims": <int>, "supported_claims": <int>}}\n\n'
    "PASSAGES:\n{contexts}\n\nANSWER:\n{answer}"
)

REVERSE_Q_PROMPT = (
    "Read the ANSWER below. Generate 3 distinct questions that this answer "
    "directly and completely answers. Output one question per line, with no "
    "numbering or extra text.\n\nANSWER:\n{answer}"
)

# Relevancy via LLM-judged question equivalence:
#   1. The judge reads ONLY the answer and infers the single question it best answers.
#   2. The judge then compares that inferred question to the ORIGINAL question and
#      scores how well they match (1.0 = same intent, 0.0 = unrelated).
# This is more interpretable than embedding cosine -- the score is the judge's
# direct equivalence verdict, not a similarity number on the embedder's scale --
# and it comes with a one-line reason for auditing.
RELEVANCY_MATCH_PROMPT = (
    "You are checking whether an answer is on-topic for a question.\n"
    "Step 1: Read ONLY the ANSWER and write the single question it most directly "
    "and completely answers (the INFERRED question).\n"
    "Step 2: Compare your INFERRED question to the ORIGINAL question and rate how "
    "well they match in intent on a 0.0-1.0 scale: 1.0 = same question/intent, "
    "0.5 = related but partial, 0.0 = unrelated.\n"
    "Reply with ONLY a JSON object, no other text, in this exact form:\n"
    '{{"inferred_question": "<text>", "match_score": <float 0-1>, "reason": "<short>"}}\n\n'
    "ORIGINAL question:\n{question}\n\nANSWER:\n{answer}"
)


# --------------------------------------------------------------------------- #
# Parsing + metric helpers                                                    #
# --------------------------------------------------------------------------- #
def parse_faithfulness(text: str) -> Optional[float]:
    """Parse judge JSON into a 0-1 score, or None if no checkable claims."""
    cleaned = text.strip().replace("```json", "").replace("```", "").strip()
    try:
        data = json.loads(cleaned)
        total = int(data.get("total_claims", 0))
        supported = int(data.get("supported_claims", 0))
    except (ValueError, TypeError, KeyError):
        return None
    if total <= 0:
        return None
    return min(supported, total) / total


def parse_relevancy_match(text: str):
    """Parse the equivalence-judge JSON into (match_score, inferred_q, reason).

    Returns (None, None, None) if the judge output won't parse, so a single bad
    response is dropped rather than crashing the run.
    """
    cleaned = text.strip().replace("```json", "").replace("```", "").strip()
    try:
        data = json.loads(cleaned)
        score = float(data.get("match_score"))
    except (ValueError, TypeError, KeyError):
        return None, None, None
    score = max(0.0, min(1.0, score))   # clamp to [0,1]
    return score, data.get("inferred_question"), data.get("reason")


def _cosine(a: np.ndarray, b: np.ndarray) -> float:
    a = np.asarray(a, dtype=float)
    b = np.asarray(b, dtype=float)
    denom = np.linalg.norm(a) * np.linalg.norm(b)
    return float(a @ b / denom) if denom > 0 else 0.0


@dataclass
class GenerationScore:
    question: str
    faithfulness: Optional[float]
    relevancy: Optional[float]
    inferred_question: Optional[str] = None   # what the judge thought the Q was
    relevancy_reason: Optional[str] = None    # judge's one-line justification


def judge_answer(
    question: str,
    answer: str,
    contexts: List[str],
    judge: JudgeFn,
    embed_model,
    delay: float = 0.5,
    relevancy_mode: str = "match",   # "match" = LLM equivalence; "cosine" = embedding fallback
) -> GenerationScore:
    """Score one (question, answer, contexts) triple on both LLM metrics.

    relevancy_mode:
      "match"  (default) -- judge infers the question from the answer alone, then
                scores how well it matches the original question (interpretable,
                one judge call, returns a reason).
      "cosine" -- legacy: reverse-generate questions, mean embedding cosine to the
                original. Kept as a no-extra-LLM-judgment fallback.

    `embed_model` is the bot's SentenceTransformer (used only in cosine mode).
    """
    # --- Faithfulness ---
    ctx_block = "\n\n".join(f"[{i+1}] {c}" for i, c in enumerate(contexts))
    faith = parse_faithfulness(judge(FAITHFULNESS_PROMPT.format(contexts=ctx_block, answer=answer)))
    time.sleep(delay)

    # --- Answer relevancy ---
    relevancy: Optional[float] = None
    inferred_q: Optional[str] = None
    reason: Optional[str] = None

    if relevancy_mode == "cosine":
        gen_qs = [ln.strip() for ln in judge(REVERSE_Q_PROMPT.format(answer=answer)).splitlines() if ln.strip()]
        time.sleep(delay)
        if gen_qs:
            vecs = embed_model.encode([question] + gen_qs, convert_to_numpy=True)
            relevancy = float(np.mean([_cosine(vecs[0], v) for v in vecs[1:]]))
    else:  # "match" -- LLM-judged question equivalence
        raw = judge(RELEVANCY_MATCH_PROMPT.format(question=question, answer=answer))
        time.sleep(delay)
        relevancy, inferred_q, reason = parse_relevancy_match(raw)

    return GenerationScore(
        question=question, faithfulness=faith, relevancy=relevancy,
        inferred_question=inferred_q, relevancy_reason=reason,
    )


@dataclass
class GenerationReport:
    n_scored: int
    mean_faithfulness: Optional[float]
    mean_relevancy: Optional[float]
    per_query: List[GenerationScore]


def aggregate_generation(scores: List[GenerationScore]) -> GenerationReport:
    faith = [s.faithfulness for s in scores if s.faithfulness is not None]
    relev = [s.relevancy for s in scores if s.relevancy is not None]
    return GenerationReport(
        n_scored=len(scores),
        mean_faithfulness=(sum(faith) / len(faith)) if faith else None,
        mean_relevancy=(sum(relev) / len(relev)) if relev else None,
        per_query=scores,
    )
