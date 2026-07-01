"""Minimal HTTP API over the SentinelDesk agentic bot, for the React frontend.

Endpoints:
    GET  /health           -> { status, llm }            quick liveness + whether Gemini is on
    POST /ask  {question}  -> answer + route + tool + sources + trace
    GET  /tickets          -> the persisted action records (incidents, unlocks, etc.)

Run it:
    pip install fastapi uvicorn
    set GEMINI_API_KEY=...        (optional; without it the agent runs offline:
                                   guardrails + routing + tools work, answers are extractive)
    python -m api.server          # serves on http://localhost:8000
"""

from __future__ import annotations

import os
from typing import Optional

from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse
from pydantic import BaseModel

from src.phase1_bot import Phase1Bot, extractive_answer, make_gemini_generator
from src.agentic_bot import AgenticBot, list_tickets

app = FastAPI(title="SentinelDesk API")

app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_methods=["*"],
    allow_headers=["*"],
)

_FRONTEND_DIR = Path(__file__).resolve().parent.parent / "frontend"

_agent: Optional[AgenticBot] = None


def get_agent() -> AgenticBot:
    """Build the agent once, on first request."""
    global _agent
    if _agent is not None:
        return _agent

    key = os.environ.get("GEMINI_API_KEY")
    if key:
        generate = make_gemini_generator(api_key=key)
        from evaluation.llm_judge import build_gemini_judge, with_retry
        judge = build_gemini_judge(api_key=key)
        llm = with_retry(judge) if judge is not None else None
    else:
        generate = extractive_answer
        llm = None

    bot = Phase1Bot(docs_path="docs", generate_answer=generate)
    bot.build_index()
    _agent = AgenticBot(
        bot, llm=llm,
        use_input_guard=True, use_output_guard=True,
        use_manager_llm=bool(llm), use_decomposition=bool(llm), use_reflection=bool(llm),
    )
    return _agent


class AskRequest(BaseModel):
    question: str


@app.get("/health")
def health() -> dict:
    return {"status": "ok", "llm": bool(os.environ.get("GEMINI_API_KEY"))}


@app.get("/")
def index() -> FileResponse:
    """Serve the single-file React frontend so the whole app lives on one URL."""
    return FileResponse(_FRONTEND_DIR / "index.html")


@app.post("/ask")
def ask(req: AskRequest) -> dict:
    agent = get_agent()
    result = agent.answer(req.question)
    # De-duplicate sources for display.
    seen, sources = set(), []
    for s in result.sources:
        if s["source"] not in seen:
            seen.add(s["source"])
            sources.append(s["source"])
    return {
        "question": req.question,
        "answer": result.answer,
        "grounded": result.grounded,
        "route": result.route,
        "tool_called": result.tool_called,
        "sources": sources,
        "trace": result.trace,
    }


@app.get("/tickets")
def tickets() -> dict:
    """Return the persisted action records, newest first."""
    records = list_tickets()
    return {"tickets": list(reversed(records))}


if __name__ == "__main__":
    import uvicorn
    port = int(os.environ.get("PORT", 7860))
    uvicorn.run(app, host="0.0.0.0", port=port)
