"""Phase 1 doc-based help bot: hybrid retrieval (BM25 + semantic + RRF).

Chunking (two strategies, selectable):
- "fixed" (default): sliding word-window. Each chunk is up to `chunk_size` words
  with `chunk_overlap_ratio` overlap (250 words, 10% = 25-word overlap). Cheap and
  predictable, but boundaries ignore meaning -- a chunk can splice unrelated topics.
- "semantic": split where the topic changes. Sentences are embedded; a new chunk
  starts where consecutive-sentence cosine similarity drops below a threshold, with
  a max-size cap so no chunk exceeds `chunk_size` words. Chunks stay topic-pure,
  which sharpens retrieval at the cost of embedding the corpus sentence-by-sentence
  at index time.
Set via `chunk_strategy` on HybridRetriever / Phase1Bot. Toggle both and compare
on Hit-rate / MRR to measure the lift.

Retrieval pipeline (two stages):
Stage 1 - retrieve (recall): BM25 lexical + bi-encoder semantic, merged by
  Reciprocal Rank Fusion (RRF), keep the top-N candidates (default 20).
Stage 2 - rerank (precision): a cross-encoder scores each (query, candidate)
  pair with full token-level attention and re-sorts; the best `top_k` survive.
The bi-encoder is cheap and casts a wide net; the cross-encoder is accurate but
slow, so it only ever sees the N candidates, not the whole corpus. Reranking is
toggleable -- with it off, Stage 1's RRF order is returned directly.

A relevance guard (top bi-encoder cosine vs. a threshold) decides whether the
docs actually contain an answer before anything is returned, so the bot says
"I couldn't find that" instead of surfacing an irrelevant passage.

Answer generation (turning passages into plain sentences via an LLM) is left
as a pluggable step -- see `generate_answer`. The default is extractive
(returns the top passage verbatim) so the bot runs with zero model cost.
"""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path
from typing import Callable, List, Optional

import numpy as np
from rank_bm25 import BM25Okapi
from sentence_transformers import SentenceTransformer


# System prompt lives next to this file so it can be edited without touching
# code. Resolved relative to this file, so it works from any cwd.
_PROMPT_PATH = Path(__file__).resolve().parent / "system_prompt.txt"

_FALLBACK_SYSTEM_PROMPT = (
    "You are a help-desk assistant. Answer the user's question in 1-3 plain "
    "sentences using ONLY the provided help-article passages. Do not add facts "
    "that are not in the passages. If the passages do not contain the answer, "
    "reply exactly: I couldn't find that in the help articles."
)


def load_system_prompt(path: Path = _PROMPT_PATH) -> str:
    """Read the system prompt from disk. Falls back to a built-in copy if the
    file is missing, so the bot never breaks just because the file moved."""
    try:
        text = path.read_text(encoding="utf-8").strip()
        return text or _FALLBACK_SYSTEM_PROMPT
    except (FileNotFoundError, OSError):
        return _FALLBACK_SYSTEM_PROMPT


@dataclass
class Passage:
    id: int
    text: str
    title: str
    source: str


@dataclass
class RetrievalResult:
    passage: Passage
    rrf_score: float
    bm25_rank: int       # 1-indexed rank in the BM25 ordering
    semantic_rank: int   # 1-indexed rank in the semantic ordering
    semantic_score: float
    # Stage-2 reranking (filled in only when the cross-encoder runs):
    rerank_score: Optional[float] = None   # cross-encoder relevance logit
    stage1_rank: Optional[int] = None      # 1-indexed rank from RRF, pre-rerank


class HybridRetriever:
    def __init__(
        self,
        docs_path: str = "docs",
        embed_model: str = "all-MiniLM-L6-v2",
        rrf_k: int = 60,
        chunk_size: int = 250,
        chunk_overlap_ratio: float = 0.10,
        chunk_strategy: str = "fixed",
        semantic_threshold: float = 0.55,
        semantic_min_words: int = 40,
        use_reranker: bool = True,
        rerank_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
        rerank_candidates: int = 20,
    ):
        self.docs_path = Path(docs_path)
        self.embed_model_name = embed_model
        self.rrf_k = rrf_k
        # Chunking config.
        self.chunk_size = chunk_size                  # max words/chunk (both strategies)
        self.chunk_overlap_ratio = chunk_overlap_ratio
        self.chunk_strategy = chunk_strategy          # "fixed" | "semantic"
        self.semantic_threshold = semantic_threshold  # cosine below this = topic break
        self.semantic_min_words = semantic_min_words  # don't start a new chunk under this
        # Stage-2 cross-encoder reranker config.
        self.use_reranker = use_reranker
        self.rerank_model_name = rerank_model
        self.rerank_candidates = rerank_candidates
        self.passages: List[Passage] = []
        self.bm25: Optional[BM25Okapi] = None
        self.embedding_model: Optional[SentenceTransformer] = None
        self.embeddings: Optional[np.ndarray] = None
        self.reranker = None   # lazy-loaded CrossEncoder (see _load_reranker)

    # ----- text processing -------------------------------------------------
    @staticmethod
    def _normalize_text(text: str) -> str:
        return re.sub(r"\s+", " ", text.strip())

    @staticmethod
    def _strip_markdown(text: str) -> str:
        """Lightly flatten markdown so chunk word counts reflect real content,
        not '#', '|', or '*' noise. Keeps the words, drops the decoration."""
        # Drop code fences and table pipes; collapse heading/list markers.
        text = re.sub(r"```.*?```", " ", text, flags=re.DOTALL)
        text = re.sub(r"`([^`]*)`", r"\1", text)
        text = re.sub(r"^[ \t]*[#>\-\*\+]+[ \t]*", "", text, flags=re.MULTILINE)
        text = text.replace("|", " ")
        text = re.sub(r"\*{1,2}([^*]+)\*{1,2}", r"\1", text)  # bold/italic
        return text

    @staticmethod
    def _window_chunks(
        text: str,
        max_words: int = 250,
        overlap_ratio: float = 0.10,
    ) -> List[str]:
        """Sliding word-window chunker.

        Splits the document into chunks of up to `max_words` words, where each
        chunk overlaps the previous one by `overlap_ratio` of the window (10% of
        250 = 25 words). Overlap preserves context across chunk boundaries so a
        sentence split across two chunks is still retrievable from both.

        stride = max_words - overlap  (250 - 25 = 225 words advanced per step).
        """
        cleaned = HybridRetriever._normalize_text(
            HybridRetriever._strip_markdown(text)
        )
        words = cleaned.split()
        if not words:
            return []

        overlap = int(round(max_words * overlap_ratio))   # 25 for 250 @ 10%
        stride = max(1, max_words - overlap)               # 225

        chunks: List[str] = []
        start = 0
        n = len(words)
        while start < n:
            window = words[start : start + max_words]
            chunk = " ".join(window).strip()
            if len(chunk) > 30:                            # drop tiny tail noise
                chunks.append(chunk)
            if start + max_words >= n:                     # last window covers the end
                break
            start += stride
        return chunks

    @staticmethod
    def _tokenize(text: str) -> List[str]:
        return [t for t in re.findall(r"\w+", text.lower()) if len(t) > 1]

    @staticmethod
    def _split_sentences(text: str) -> List[str]:
        """Split flattened text into sentences. Lightweight regex splitter:
        breaks on ., !, ? followed by whitespace. Good enough for policy prose;
        avoids a heavy NLP dependency (nltk/spacy) for a small corpus."""
        cleaned = HybridRetriever._normalize_text(
            HybridRetriever._strip_markdown(text)
        )
        # Split after sentence-ending punctuation followed by a space.
        parts = re.split(r"(?<=[.!?])\s+", cleaned)
        return [p.strip() for p in parts if len(p.strip()) > 0]

    def _semantic_chunks(self, text: str) -> List[str]:
        """Semantic (embedding-similarity) chunker.

        1. Split the document into sentences.
        2. Embed every sentence with the bi-encoder.
        3. Walk sentence-to-sentence: when cosine similarity between consecutive
           sentences drops below `semantic_threshold`, the topic has shifted ->
           close the current chunk and start a new one at that boundary.
        4. Guard rails: don't emit a chunk under `semantic_min_words` (merge tiny
           fragments forward), and hard-split any chunk that exceeds `chunk_size`
           words so one long section can't dominate retrieval.

        So boundaries follow *meaning*, not a fixed word count -- a chunk stays
        on one topic instead of splicing several together. The size cap makes it
        "semantic boundaries + a max-size guard" rather than pure semantic.
        """
        sentences = self._split_sentences(text)
        if not sentences:
            return []
        if len(sentences) == 1:
            return [sentences[0]] if len(sentences[0]) > 30 else []

        if self.embedding_model is None:
            self.embedding_model = SentenceTransformer(
                f"sentence-transformers/{self.embed_model_name}"
            )
        sent_vecs = self.embedding_model.encode(
            sentences, convert_to_numpy=True, show_progress_bar=False
        )

        def cos(a: np.ndarray, b: np.ndarray) -> float:
            denom = max(float(np.linalg.norm(a) * np.linalg.norm(b)), 1e-9)
            return float(a @ b / denom)

        chunks: List[str] = []
        current: List[str] = [sentences[0]]
        current_words = len(sentences[0].split())

        for i in range(1, len(sentences)):
            sim = cos(sent_vecs[i - 1], sent_vecs[i])
            sent_words = len(sentences[i].split())
            would_exceed = current_words + sent_words > self.chunk_size

            # A topic break is only honoured once the current chunk has enough
            # words; otherwise we'd emit a sliver. A size overflow always breaks.
            topic_break = sim < self.semantic_threshold and current_words >= self.semantic_min_words

            if topic_break or would_exceed:
                chunk_text = " ".join(current).strip()
                if len(chunk_text) > 30:
                    chunks.append(chunk_text)
                current = [sentences[i]]
                current_words = sent_words
            else:
                current.append(sentences[i])
                current_words += sent_words

        tail = " ".join(current).strip()
        if len(tail) > 30:
            chunks.append(tail)
        return chunks

    def _chunk_document(self, text: str) -> List[str]:
        """Dispatch to the configured chunking strategy."""
        if self.chunk_strategy == "semantic":
            return self._semantic_chunks(text)
        # default: fixed sliding word-window
        return self._window_chunks(
            text,
            max_words=self.chunk_size,
            overlap_ratio=self.chunk_overlap_ratio,
        )

    # ----- indexing --------------------------------------------------------
    def load_documents(self) -> None:
        if not self.docs_path.exists():
            raise FileNotFoundError(f"Docs path not found: {self.docs_path}")

        self.passages.clear()
        current_id = 0
        for path in sorted(self.docs_path.glob("*.md")):
            raw = path.read_text(encoding="utf-8")
            title = path.stem.replace("-", " ").replace("_", " ").title()
            chunks = self._chunk_document(raw)   # fixed or semantic, per strategy
            for chunk_text in chunks:
                self.passages.append(
                    Passage(id=current_id, text=chunk_text, title=title, source=path.name)
                )
                current_id += 1

        if not self.passages:
            raise ValueError("No passages found in docs/. Add markdown help articles.")

    def build_index(self) -> None:
        if not self.passages:
            self.load_documents()

        # Semantic chunking may have already loaded the embedding model; reuse it.
        if self.embedding_model is None:
            self.embedding_model = SentenceTransformer(f"sentence-transformers/{self.embed_model_name}")
        corpus = [p.text for p in self.passages]
        self.bm25 = BM25Okapi([self._tokenize(t) for t in corpus])
        self.embeddings = self.embedding_model.encode(corpus, convert_to_numpy=True, show_progress_bar=False)

    def _load_reranker(self):
        """Lazily load the cross-encoder reranker on first use.

        If the model can't be loaded (offline, package missing, bad name), we
        disable reranking and fall back to the Stage-1 RRF order, so the bot
        still answers rather than crashing. Loaded once, then cached.
        """
        if self.reranker is not None or not self.use_reranker:
            return
        try:
            from sentence_transformers import CrossEncoder
            self.reranker = CrossEncoder(self.rerank_model_name)
        except Exception:
            # Model unavailable -> turn reranking off for the rest of the run.
            self.use_reranker = False
            self.reranker = None

    # ----- scoring ---------------------------------------------------------
    @staticmethod
    def _cosine_similarity(query_vec: np.ndarray, matrix: np.ndarray) -> np.ndarray:
        denom = np.maximum(np.linalg.norm(query_vec) * np.linalg.norm(matrix, axis=1), 1e-9)
        return matrix @ query_vec / denom

    @staticmethod
    def _ranks_from_scores(scores: np.ndarray) -> np.ndarray:
        """Return 1-indexed rank for each item (rank 1 = highest score)."""
        order = np.argsort(scores)[::-1]
        ranks = np.empty(len(scores), dtype=int)
        ranks[order] = np.arange(1, len(scores) + 1)
        return ranks

    def search(self, question: str, top_k: int = 3) -> List[RetrievalResult]:
        """Two-stage retrieval.

        Stage 1 (recall): BM25 + bi-encoder, merged by RRF, take top-N candidates.
        Stage 2 (precision): a cross-encoder rescines those N (query, chunk) pairs
        and re-sorts; the best `top_k` are returned.

        If reranking is disabled or the cross-encoder is unavailable, Stage 1's
        RRF order is returned directly (top_k of it), so behaviour degrades
        gracefully to the original hybrid pipeline.
        """
        if self.bm25 is None or self.embeddings is None:
            self.build_index()

        bm25_scores = self.bm25.get_scores(self._tokenize(question))
        query_vec = self.embedding_model.encode([question], convert_to_numpy=True)[0]
        semantic_scores = self._cosine_similarity(query_vec, self.embeddings)

        bm25_ranks = self._ranks_from_scores(bm25_scores)
        semantic_ranks = self._ranks_from_scores(semantic_scores)

        # ----- Stage 1: hybrid retrieve (BM25 + bi-encoder) fused with RRF -----
        rrf_scores = 1.0 / (self.rrf_k + bm25_ranks) + 1.0 / (self.rrf_k + semantic_ranks)

        # How many candidates to hand to the reranker. With reranking off, we
        # only need top_k. With it on, pull a wider pool (default 20) so the
        # cross-encoder has room to promote a chunk RRF ranked lower.
        self._load_reranker()
        do_rerank = self.use_reranker and self.reranker is not None
        n_candidates = max(top_k, self.rerank_candidates) if do_rerank else top_k

        stage1_indices = np.argsort(rrf_scores)[::-1][:n_candidates]

        candidates = [
            RetrievalResult(
                passage=self.passages[i],
                rrf_score=float(rrf_scores[i]),
                bm25_rank=int(bm25_ranks[i]),
                semantic_rank=int(semantic_ranks[i]),
                semantic_score=float(semantic_scores[i]),
                stage1_rank=stage1_pos + 1,   # 1-indexed RRF position
            )
            for stage1_pos, i in enumerate(stage1_indices)
        ]

        if not do_rerank:
            return candidates[:top_k]

        # ----- Stage 2: cross-encoder rerank the candidate pool ----------------
        pairs = [(question, c.passage.text) for c in candidates]
        scores = self.reranker.predict(pairs)   # one relevance logit per pair
        for c, s in zip(candidates, scores):
            c.rerank_score = float(s)

        # Re-sort by cross-encoder score (higher = more relevant), keep top_k.
        reranked = sorted(candidates, key=lambda c: c.rerank_score, reverse=True)
        return reranked[:top_k]


# Generator signature: (question, results) -> answer string.
AnswerGenerator = Callable[[str, List[RetrievalResult]], str]


def extractive_answer(question: str, results: List[RetrievalResult]) -> str:
    """Zero-cost default: return the top retrieved passage verbatim."""
    return results[0].passage.text if results else ""


def make_ollama_generator(
    model: str = "llama3.2:3b",
    host: str = "http://localhost:11434",
    timeout: float = 30.0,
    num_predict: int = 512,
) -> AnswerGenerator:
    """Build an AnswerGenerator backed by a local Ollama model.

    Free, offline, no API key. If Ollama isn't running or the call fails for
    any reason, it falls back to the extractive answer so the bot still works.
    """
    import json
    import urllib.error
    import urllib.request

    system = load_system_prompt()

    def generate(question: str, results: List[RetrievalResult]) -> str:
        context = "\n\n".join(
            f"[{i + 1}] (source: {r.passage.source}) {r.passage.text}"
            for i, r in enumerate(results)
        )
        payload = {
            "model": model,
            "messages": [
                {"role": "system", "content": system},
                {"role": "user", "content": f"Passages:\n{context}\n\nQuestion: {question}"},
            ],
            "stream": False,
            "options": {"temperature": 0.1, "num_predict": num_predict},
        }
        req = urllib.request.Request(
            f"{host}/api/chat",
            data=json.dumps(payload).encode("utf-8"),
            headers={"Content-Type": "application/json"},
        )
        try:
            with urllib.request.urlopen(req, timeout=timeout) as resp:
                body = json.loads(resp.read().decode("utf-8"))
            text = body.get("message", {}).get("content", "").strip()
            return text or extractive_answer(question, results)
        except (urllib.error.URLError, TimeoutError, ValueError, KeyError):
            # Ollama unreachable / model missing / malformed response -> fall back.
            return extractive_answer(question, results)

    return generate


def make_gemini_generator(
    model: str = "gemini-2.5-flash",
    api_key: Optional[str] = None,
    temperature: float = 0.1,
    max_output_tokens: int = 512,
) -> AnswerGenerator:
    """Build an AnswerGenerator backed by Google Gemini (free via AI Studio).

    Needs the `google-genai` package and a Gemini API key. The key is read from
    the GEMINI_API_KEY environment variable when `api_key` isn't passed. On any
    failure (package missing, no key, bad key, network/rate-limit error) it
    falls back to the extractive answer so the bot always returns something.

    `model` is a parameter on purpose: free-tier model names change, so a swap
    is a one-line edit rather than a code hunt.
    """
    import os

    system = load_system_prompt()

    # Build the client once, at creation time. If this fails, return a generator
    # that always falls back -- the bot still runs, just without LLM phrasing.
    try:
        from google import genai
        from google.genai import types

        key = api_key or os.environ.get("GEMINI_API_KEY")
        if not key:
            raise RuntimeError("GEMINI_API_KEY not set and no api_key passed.")
        client = genai.Client(api_key=key)
    except Exception:
        def disabled(question: str, results: List[RetrievalResult]) -> str:
            return extractive_answer(question, results)

        return disabled

    # Answer cache: avoid re-spending API quota on questions already answered.
    # Keyed by a hash of (model, question, retrieved sources) so the cache
    # correctly misses when retrieval changes. Lives next to this file.
    import hashlib
    import json as _json
    _cache_path = Path(__file__).resolve().parent.parent / "evaluation" / "answer_cache.json"

    def _load_cache() -> dict:
        try:
            return _json.loads(_cache_path.read_text(encoding="utf-8"))
        except Exception:
            return {}

    def _cache_key(question: str, results: List[RetrievalResult]) -> str:
        srcs = "|".join(r.passage.source for r in results)
        raw = f"{model}::{question}::{srcs}"
        return hashlib.sha256(raw.encode("utf-8")).hexdigest()

    def generate(question: str, results: List[RetrievalResult]) -> str:
        # 1. Cache hit -> return saved answer, zero API cost.
        key = _cache_key(question, results)
        cache = _load_cache()
        if key in cache:
            return cache[key]

        context = "\n\n".join(
            f"[{i + 1}] (source: {r.passage.source}) {r.passage.text}"
            for i, r in enumerate(results)
        )
        prompt = f"Passages:\n{context}\n\nQuestion: {question}"
        # Build config. For Gemini 2.5 "thinking" models, an unbounded thinking
        # budget can consume the whole output allowance and return EMPTY .text
        # (which would silently fall back to extractive). Disable thinking so the
        # tokens go to the visible answer.
        cfg_kwargs = dict(
            system_instruction=system,
            temperature=temperature,
            max_output_tokens=max_output_tokens,
        )
        try:
            cfg_kwargs["thinking_config"] = types.ThinkingConfig(thinking_budget=0)
        except Exception:
            pass  # older SDK without ThinkingConfig -> ignore
        try:
            response = client.models.generate_content(
                model=model,
                contents=prompt,
                config=types.GenerateContentConfig(**cfg_kwargs),
            )
            text = (response.text or "").strip()
            answer = text or extractive_answer(question, results)
            # 2. Only cache real LLM answers (not fallbacks), so a failed call
            #    isn't frozen into the cache.
            if text:
                cache[key] = answer
                try:
                    _cache_path.write_text(_json.dumps(cache, indent=2, ensure_ascii=False), encoding="utf-8")
                except Exception:
                    pass
            return answer
        except Exception:
            # Bad key / rate limit / network / model gone -> fall back.
            return extractive_answer(question, results)

    return generate


class Phase1Bot:
    """Retrieval + relevance guard + (pluggable) answer generation."""

    NOT_FOUND = (
        "I couldn't find that in the help articles. "
        "Please contact support for help with this."
    )

    def __init__(
        self,
        docs_path: str = "docs",
        min_semantic_score: float = 0.25,
        generate_answer: AnswerGenerator = extractive_answer,
        chunk_size: int = 250,
        chunk_overlap_ratio: float = 0.10,
        chunk_strategy: str = "fixed",
        semantic_threshold: float = 0.55,
        semantic_min_words: int = 40,
        use_reranker: bool = True,
        rerank_candidates: int = 20,
        rerank_model: str = "cross-encoder/ms-marco-MiniLM-L-6-v2",
    ):
        self.retriever = HybridRetriever(
            docs_path=docs_path,
            chunk_size=chunk_size,
            chunk_overlap_ratio=chunk_overlap_ratio,
            chunk_strategy=chunk_strategy,
            semantic_threshold=semantic_threshold,
            semantic_min_words=semantic_min_words,
            use_reranker=use_reranker,
            rerank_candidates=rerank_candidates,
            rerank_model=rerank_model,
        )
        self.min_semantic_score = min_semantic_score
        self.generate_answer = generate_answer

    def build_index(self) -> None:
        self.retriever.build_index()

    def answer(self, question: str, top_k: int = 3) -> dict:
        results = self.retriever.search(question, top_k=top_k)

        # Relevance guard: refuse rather than risk a confident wrong answer.
        # We gate on the bi-encoder cosine (bounded 0-1, stable across queries)
        # even when reranking is on: the cross-encoder reorders *which* chunk is
        # best, but its raw logits are unbounded and need separate tuning, so
        # cosine stays the "is this relevant at all?" signal. After reranking,
        # results[0] is the top chunk by cross-encoder score, so we check the
        # max cosine across the returned set rather than results[0] alone.
        best_semantic = max((r.semantic_score for r in results), default=0.0)
        if not results or best_semantic < self.min_semantic_score:
            return {"question": question, "answer": self.NOT_FOUND, "sources": [], "grounded": False}

        answer_text = self.generate_answer(question, results)
        sources = [{"title": r.passage.title, "source": r.passage.source} for r in results]
        return {"question": question, "answer": answer_text, "sources": sources, "grounded": True}