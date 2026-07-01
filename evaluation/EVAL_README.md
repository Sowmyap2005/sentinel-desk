# Evaluation Matrix

Three-layer eval for the SentinelDesk RAG bot. Run from the project root.

| Layer | What it measures | Metrics | LLM? |
|---|---|---|---|
| **1. Retrieval** | Did we fetch the right policy docs? | grounded **Precision / Recall / F1 @k**, Hit-rate@1/3/5, MRR | No |
| **2. LLM quality** | Is the generated answer good? | **Faithfulness**, **Answer Relevancy** (LLM-as-judge) | Yes (Gemini) |
| **3. Human** | Did a real user like it? | **Satisfaction rate** (thumbs up/down) | No |

Plus a **Refusal/Safety** section: out-of-domain + prompt-injection questions must be blocked by the relevance guard.

## Files
- `golden_set.json` — labelled questions. `gold_sources` is a **list** of `.md` files (set-based, so multi-doc questions score recall properly). `[]` = must be refused.
- `retrieval_metrics.py` — Layer 1. Pure functions, document-level P/R/F1.
- `llm_judge.py` — Layer 2. Gemini judge, faithfulness + relevancy.
- `human_feedback.py` — Layer 3. `log_feedback()` + satisfaction rate from `feedback_log.jsonl`.
- `run_eval.py` — runs all three into one matrix.

## Run
```bash
python -m evaluation.run_eval                    # Layers 1 + 3 + refusal (offline, instant)
python -m evaluation.run_eval --llm              # also Layer 2 (needs GEMINI_API_KEY)
python -m evaluation.run_eval --no-rerank        # RRF baseline — diff vs default = rerank lift
python -m evaluation.run_eval --chunk-strategy semantic   # diff vs fixed = chunking lift
```

## Wiring human feedback
Call this from your UI's 👍/👎 buttons:
```python
from evaluation.human_feedback import log_feedback
log_feedback(question, answer, vote="up", sources=["password_policy.md"], grounded=True)
```
Then `python -m evaluation.human_feedback` prints the satisfaction rate and your thumbs-down backlog.

**No UI yet? Use the CLI.** Two ways to collect votes in the terminal:

1. **Replay the golden set and vote on each answer** (fastest way to populate Layer 3):
   ```bash
   python -m evaluation.collect_feedback              # extractive answers
   python -m evaluation.collect_feedback --gemini     # Gemini answers
   python -m evaluation.collect_feedback --limit 10   # just the first 10
   ```
   Per question: `u` = up, `d` = down, `s` = skip, `q` = quit. Each vote appends to `feedback_log.jsonl`.

2. **Vote on your own typed questions** in the live bot:
   ```bash
   python -m src.run_bot --interactive --feedback --gemini
   ```

After either, re-run `python -m evaluation.run_eval` — Layer 3 shows the real satisfaction rate.

## Enabling Layer 2 (LLM-as-judge)
Two prerequisites, both one-time:

1. **Install the SDK** (already in requirements.txt):
   ```bash
   pip install google-genai
   ```
2. **Set a Gemini API key** (free from https://aistudio.google.com/app/apikey):
   ```bash
   # Windows PowerShell
   $env:GEMINI_API_KEY="your_key_here"
   # macOS / Linux
   export GEMINI_API_KEY="your_key_here"
   ```
   Or pass it inline: `--api-key your_key_here`

Then:
```bash
python -m evaluation.run_eval --llm --limit 5      # quick smoke test on 5 Qs
python -m evaluation.run_eval --llm                # full faithfulness + relevancy
```

### Run ONLY Layer 2
```bash
python -m evaluation.run_eval --llm-only                  # skips retrieval/refusal/human
python -m evaluation.run_eval --llm-only --limit 5        # quick check
```

### Relevancy modes
- `--relevancy-mode match` (**default**): the judge reads the answer alone, infers the question it answers, then scores how well that matches the original question (0–1), with a reason. Interpretable: 1.0 = same intent. The per-question output shows what the judge thought the question was.
- `--relevancy-mode cosine` (legacy): reverse-generates questions and takes embedding cosine. Numbers sit ~0.6–0.8 even for good answers — it's a similarity on the embedder's scale, **not** a 0–100 quality score.

### Rate limits (429 RESOURCE_EXHAUSTED)
Free-tier Gemini allows ~15 requests/min and each question makes ~2 judge calls. Default `--delay` is now **4.0s**. If you still see 429s, raise it: `--llm-only --delay 6`.

The PowerShell `$env:` var only lasts for that terminal session — set it each time, or add it to your system environment variables to persist.

## Why P/R/F1 over just Hit-rate
Hit-rate/MRR only ask whether the gold doc showed up and how high. P/R/F1 also penalise **over-retrieval** — junk chunks dilute the LLM context and invite hallucination. Recall@k bites hardest on `multi_doc` questions (several gold docs); precision@k catches a retriever that floods top-k with noise.
