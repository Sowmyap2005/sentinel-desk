---
title: SentinelDesk
emoji: 🛡️
colorFrom: blue
colorTo: gray
sdk: docker
app_port: 7860
pinned: false
---

# Phase 1: Document-Based Help Bot

A Phase 1 help bot that answers questions from company docs and shows its
sources, with a built-in evaluation harness.

## Chunking: fixed-window or semantic

Two strategies, selectable via `--chunk-strategy`:

**`fixed` (default) — sliding word-window.** Each chunk is up to 250 words with
10% (25-word) overlap; stride 225. Cheap and predictable, but boundaries ignore
meaning — a chunk can start mid-sentence and splice unrelated topics together.

**`semantic` — split where the topic changes.** Sentences are embedded; a new
chunk begins where consecutive-sentence cosine similarity drops below a threshold
(topic break), with a max-size cap (`chunk_size`) so no chunk runs away. Chunks
stay on one topic, so a "lost laptop" query matches a chunk that's *entirely*
about lost devices rather than one where it's one line among five topics. Costs a
sentence-by-sentence embedding pass at index time.

```powershell
# fixed window (default)
python -m src.run_bot "how do I report a lost laptop"

# semantic chunking
python -m src.run_bot --chunk-strategy semantic "how do I report a lost laptop"

# tune the topic-break sensitivity (lower = more, smaller chunks)
python -m src.run_bot --chunk-strategy semantic --semantic-threshold 0.5 "..."
```

On the 50-doc corpus, fixed yields ~308 chunks; semantic yields a similar count
but with topic-coherent boundaries. Run the eval both ways (`--chunk-strategy
fixed` vs `semantic`) to measure the retrieval lift.

## Retrieval: two-stage (hybrid retrieve → cross-encoder rerank)

**Stage 1 — retrieve (cheap, high recall).** Cast a wide net over all chunks:

1. **BM25** — lexical keyword ranking.
2. **Bi-encoder** — sentence-transformer embeddings (`all-MiniLM-L6-v2`), cosine similarity.
3. **RRF (Reciprocal Rank Fusion)** — merges both rankings via `1 / (k + rank)`.

Take the top-**N** candidates (default 20). Recall is what matters here — don't
miss the right chunk; precise ordering comes next.

**Stage 2 — rerank (expensive, high precision).** A **cross-encoder**
(`ms-marco-MiniLM-L-6-v2`) scores each of the N `(query, chunk)` pairs with full
token-level attention, then re-sorts. The best **top-k** (default 3) survive.

Why two stages: the bi-encoder embeds query and doc *separately* (fast, cacheable
over the whole corpus, but coarse). The cross-encoder reads query and doc
*together* (accurate, but one transformer pass per pair — too slow for the full
corpus). The cascade gets cross-encoder quality at near bi-encoder cost by only
reranking the 20 candidates, never all ~308 chunks.

Reranking is **toggleable** (`--no-rerank`) so you can measure its lift on
Hit-rate@k and MRR. With it off, Stage 1's RRF order is returned directly; if the
cross-encoder can't load, it falls back to the same order rather than failing.

A **relevance guard** checks the top bi-encoder cosine against a threshold first.
Below it, the bot says *"I couldn't find that in the help articles"* and makes
no answer-generation call — so it never confidently quotes an irrelevant doc.

## Answer generation

Turns retrieved passages into 1-3 plain sentences. Generation is **pluggable** —
pass any `AnswerGenerator` to `Phase1Bot(...)`. Three backends ship in the box:

- **Ollama** (default, offline) — a free local LLM (`llama3.2:3b`). No API key,
  no usage cost.
- **Google Gemini** (free tier, works online) — the path used for deployment.
- **Extractive** (zero cost, no LLM) — returns the top passage verbatim. Used as
  the automatic fallback if the chosen LLM is unreachable, so the bot always works.

The system prompt lives in `src/system_prompt.txt` (with few-shot examples) so it
can be edited without touching code. If the file is missing, a built-in copy is used.

## Install

```powershell
cd e:\RAG
python -m pip install -r requirements.txt
```

For offline LLM answers, install Ollama and pull a small model (one-time):

```powershell
# install Ollama from https://ollama.com, then:
ollama pull llama3.2:3b
```

For Gemini answers, get a free key at https://aistudio.google.com (no credit
card), then set it once:

```powershell
$env:GEMINI_API_KEY = "your-key-here"   # PowerShell, current session
# or pass it inline: python -m src.run_bot --gemini --api-key your-key "..."
```

## Run

```powershell
# LLM answers via Ollama (default, offline)
python -m src.run_bot "How do I get a refund for a cancelled order?"
python -m src.run_bot --interactive
python -m src.run_bot --model qwen2.5:3b "how do I cancel an order"

# LLM answers via Google Gemini (free tier, works online — for deployment)
python -m src.run_bot --gemini "how do I get a refund for a cancelled order?"
python -m src.run_bot --gemini --gemini-model gemini-2.5-flash "where is my order"

# zero-cost, no LLM (top passage verbatim)
python -m src.run_bot --extractive "where is my order"

# tighten the don't-hallucinate guard
python -m src.run_bot --threshold 0.3 "where is my order"

# reranking is on by default; disable it to compare against the RRF baseline
python -m src.run_bot --no-rerank "how do I report a lost laptop"

# rerank a wider candidate pool (more recall headroom, a little slower)
python -m src.run_bot --rerank-candidates 30 "how do I report a lost laptop"
```

## Measuring the rerank lift

Reranking is toggleable so its effect is measurable, not assumed. Run the eval
both ways and compare:

```powershell
python -m evaluation.run_eval                 # Stage 1 + cross-encoder rerank
python -m evaluation.run_eval --no-rerank     # Stage 1 only (RRF baseline)
```

The cross-encoder mainly moves **MRR** and **Hit@1** — it promotes the truly
relevant chunk to position 1 from candidates RRF ranked lower. Hit@k (for larger
k) moves less, since a chunk already in the top-N is just being reordered, not
newly found.

## Add docs

Drop `.md` files into `docs/`. All markdown files in that folder are loaded.

## Evaluation

The `evaluation/` folder scores the bot against a golden set of questions
(`golden_set.json`) using the four standard RAG metrics, split into a
retrieval half and a generation half.

**Retrieval (no LLM, runs instantly):**

1. **Context Recall** (hit-rate@k) — did the top-k retrieved passages include
   one from the document that holds the answer? Reported at k = 1, 3, 5.
2. **Context Precision** (MRR) — how high was that correct document ranked?
   1.0 means it was always first.

Gold labels are at the **document level** (which `.md` file holds the answer),
not the exact passage — robust for a small corpus, since passage indices shift
whenever a doc is edited but filenames don't.

**Generation (LLM-as-judge, needs a Gemini key):**

3. **Faithfulness** — the answer is broken into claims and each is checked
   against the retrieved passages; score = supported claims ÷ total claims.
   1.0 means no hallucination.
4. **Answer Relevancy** — questions are reverse-generated from the answer and
   compared to the original question via embedding cosine similarity; higher
   means the answer stayed on-topic.

Checks 3 & 4 reuse the bot's own Gemini generator and the loaded
`all-MiniLM-L6-v2` embedding model — no extra framework. A **refusal accuracy**
section also confirms off-topic questions (no gold document) are correctly
blocked by the relevance guard.

### Run

```powershell
# Checks 1, 2, and refusal accuracy — offline, no API key
python -m evaluation.run_eval

# add Checks 3 & 4 (needs GEMINI_API_KEY set)
python -m evaluation.run_eval --llm

# quick LLM smoke test on 5 questions, lighter free-tier model
python -m evaluation.run_eval --llm --limit 5 --model gemini-2.5-flash-lite
```

Checks 3 & 4 make ~3 Gemini calls per question. On the free tier, run the full
set once rather than repeating `--limit` runs, which re-spend daily quota. The
`gemini-2.5-flash` and `gemini-2.5-flash-lite` models have separate daily
quota buckets, so switching models is a quick way around a 429.

## Agentic layer

Phase 1 (`Phase1Bot`) is a single pass: search → guard → generate → answer. If
retrieval grabs the wrong chunk, it answers wrong and stops there. `AgenticBot`
(`src/agentic_bot.py`) wraps that same bot with a control loop, without
modifying it, so the one-shot bot stays as a measurable baseline and the agent
is a separate, toggleable mode. Four capabilities, each independently
switchable so you can measure each one's lift:

1. **Reflection loop** — after retrieval, an LLM self-check asks whether the
   passages actually answer the question. If not, it rewrites the query and
   retries. Fixes cases where the first retrieval attempt misses the right facet
   of the question.
2. **Query decomposition** — compound questions are split into sub-questions,
   each retrieved separately, then answered together. Fixes weak recall on
   multi-part questions (e.g. "how do I set up VPN and enable MFA").
3. **Multi-agent + tool use** — a Manager agent routes each request to either a
   Policy agent (read-only Q&A over the docs) or an Action agent, which can call
   one of 10 mock IT/security tools (`file_incident_ticket`,
   `reset_password_request`, `request_vpn_access`, `report_phishing`, etc.).
   Each tool call writes a persistent record to `evaluation/tickets_store.json`,
   so tickets survive across runs and can be listed/updated
   (`list_tickets`, `update_ticket_status`). A **scope guard** — an LLM
   YES/NO check — sits in front of the Action agent so it only files tickets
   for genuine in-scope IT/security requests, not off-topic asks.
4. **Guardrail agents** — an input-screening agent classifies each query as
   question / action / attack and blocks attacks before retrieval runs; an
   output-checking agent verifies the final answer wasn't manipulated by
   injected instructions in the retrieved docs.

Every LLM step above is optional and off by default cost-wise: cheap
keyword/regex classifiers run first, and only escalate to an LLM call when
genuinely ambiguous — so a typical question costs 0 extra LLM calls beyond the
base answer unless reflection or decomposition actually fires.

### Run

```powershell
# full agentic mode — reflection, decomposition, manager routing, guardrails, tools
python -m src.run_agentic "how do I report a lost laptop"

# see the step-by-step agent trace (routing decision, reflection, tool calls)
python -m src.run_agentic --trace "I need VPN access and want to reset my MFA"

# fully offline, no LLM reasoning (keyword-based routing/guards only)
python -m src.run_agentic --no-llm "reset my password"

# turn off individual capabilities to isolate their effect
python -m src.run_agentic --no-reflection "..."
python -m src.run_agentic --no-decomposition "..."
python -m src.run_agentic --no-input-guard --no-output-guard "..."
python -m src.run_agentic --no-router "..."
```

### Evaluating the agentic layer

`evaluation/agentic_eval.py` scores routing accuracy (did the Manager send the
query to the right agent), tool-call correctness, and guardrail catch-rate,
separate from the retrieval/generation metrics in `evaluation/run_eval.py`.

```powershell
python -m evaluation.agentic_eval
```

## Project layout

```
RAG/
├── docs/                  # markdown help articles (the knowledge base)
├── src/
│   ├── phase1_bot.py      # retrieval + relevance guard + pluggable generation
│   ├── agentic_bot.py     # reflection, decomposition, manager routing, tools, guardrails
│   ├── run_bot.py         # command-line interface (Phase 1, one-shot)
│   ├── run_agentic.py     # command-line interface (agentic mode)
│   └── system_prompt.txt  # editable system prompt with few-shot examples
├── api/
│   └── server.py          # FastAPI backend serving the deployed app
└── evaluation/
    ├── run_eval.py         # retrieval + generation metrics (Phase 1)
    ├── agentic_eval.py     # routing accuracy, tool correctness, guardrail catch-rate
    ├── golden_set.json     # questions + gold document labels
    └── tickets_store.json  # persistent record of tool-created tickets
```