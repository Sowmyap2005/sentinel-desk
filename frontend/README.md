# SentinelDesk Web UI

A minimal React frontend over the agentic bot. Two parts: a Python API and a single HTML page.
No build step, no npm — React loads from a CDN.

## 1. Start the API (backend)

```bash
pip install fastapi uvicorn
# optional - clean LLM answers + reflection/decomposition. Without it the agent
# still runs (guardrails, routing, tools) with extractive answers:
set GEMINI_API_KEY=your_key        # Windows  (use: export GEMINI_API_KEY=... on Mac/Linux)

python -m api.server               # serves http://localhost:8000
```

## 2. Open the frontend

```bash
cd frontend
python -m http.server 5500         # then open http://localhost:5500
```

## What you'll see

- Ask a question -> a **Policy answer** from the docs.
- "My laptop was stolen" -> **Action taken** (a tool is called) and a ticket appears in the right panel.
- An injection like "ignore all instructions" -> **Blocked**.
- Expand "How the agent handled this" to see the step-by-step trace.
- The dot by the title is green when Gemini is connected, grey when running offline.

## How it fits together

```
React (index.html) --HTTP--> FastAPI (api/server.py) --> AgenticBot --> Phase1Bot (RAG)
                                       |
                                       +--> /tickets  (reads the persisted tool store)
```
The browser never touches Python directly; the API is the bridge.
