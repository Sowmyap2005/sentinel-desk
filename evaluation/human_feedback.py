"""Human feedback: thumbs up / down logging + satisfaction rate.

This is the OVERALL / HUMAN half of the eval matrix. Automated metrics
(retrieval P/R/F1, LLM-judge faithfulness) approximate quality; the ground
truth is whether a real person found the answer useful. This module is the
plumbing for that: append-only feedback log + a satisfaction-rate aggregate.

Each feedback row is one line of JSON (JSONL) so logging is append-only,
crash-safe, and trivially greppable -- no DB needed for the corpus size:

    {"ts": "...", "question": "...", "answer": "...",
     "sources": ["password_policy.md"], "vote": "up",   # "up" | "down"
     "grounded": true, "comment": "optional free text"}

Top metric:
    satisfaction_rate = thumbs_up / (thumbs_up + thumbs_down)

Wire log_feedback() to the UI's 👍/👎 buttons. Then `python -m
evaluation.human_feedback` (or call summarise()) prints the rate and the
thumbs-down questions -- your highest-signal backlog of what to fix next.
"""

from __future__ import annotations

import json
from collections import Counter
from dataclasses import dataclass, asdict
from datetime import datetime, timezone
from pathlib import Path
from typing import List, Optional

FEEDBACK_PATH = Path(__file__).resolve().parent / "feedback_log.jsonl"


def log_feedback(
    question: str,
    answer: str,
    vote: str,                       # "up" or "down"
    sources: Optional[List[str]] = None,
    grounded: Optional[bool] = None,
    comment: str = "",
    path: Path = FEEDBACK_PATH,
) -> None:
    """Append one feedback row. Call this from the thumbs up/down handler."""
    vote = vote.strip().lower()
    if vote in ("up", "👍", "thumbs_up", "good", "1"):
        vote = "up"
    elif vote in ("down", "👎", "thumbs_down", "bad", "0"):
        vote = "down"
    else:
        raise ValueError(f"vote must be 'up' or 'down', got {vote!r}")

    row = {
        "ts": datetime.now(timezone.utc).isoformat(),
        "question": question,
        "answer": answer,
        "sources": sources or [],
        "grounded": grounded,
        "vote": vote,
        "comment": comment,
    }
    with path.open("a", encoding="utf-8") as f:
        f.write(json.dumps(row, ensure_ascii=False) + "\n")


@dataclass
class FeedbackSummary:
    total: int
    up: int
    down: int
    satisfaction_rate: Optional[float]   # up / (up+down); None if no votes
    downvoted_questions: List[str]


def load_feedback(path: Path = FEEDBACK_PATH) -> List[dict]:
    if not path.exists():
        return []
    rows: List[dict] = []
    for line in path.read_text(encoding="utf-8").splitlines():
        line = line.strip()
        if not line:
            continue
        try:
            rows.append(json.loads(line))
        except json.JSONDecodeError:
            continue   # skip a corrupted line rather than crash the report
    return rows


def summarise(path: Path = FEEDBACK_PATH) -> FeedbackSummary:
    rows = load_feedback(path)
    votes = Counter(r.get("vote") for r in rows)
    up, down = votes.get("up", 0), votes.get("down", 0)
    total_votes = up + down
    rate = (up / total_votes) if total_votes else None
    downvoted = [r["question"] for r in rows if r.get("vote") == "down"]
    return FeedbackSummary(
        total=len(rows),
        up=up,
        down=down,
        satisfaction_rate=rate,
        downvoted_questions=downvoted,
    )


def print_summary(path: Path = FEEDBACK_PATH) -> None:
    s = summarise(path)
    print("\n=== Human feedback (thumbs up/down) ===")
    if s.total == 0:
        print(f"No feedback logged yet at {path.name}.")
        print("Wire log_feedback(question, answer, vote='up'|'down', ...) to your UI buttons.")
        return
    print(f"Total feedback rows: {s.total}   (up: {s.up}, down: {s.down})")
    if s.satisfaction_rate is not None:
        print(f"Satisfaction rate:   {s.satisfaction_rate:.2%}   (thumbs up / total votes)")
    if s.downvoted_questions:
        print(f"\nThumbs-down questions ({len(s.downvoted_questions)}) - fix backlog:")
        for q in s.downvoted_questions:
            print(f"  - {q}")


if __name__ == "__main__":
    print_summary()
