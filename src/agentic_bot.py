"""Agentic workflow layer over the one-shot Phase1Bot.

The base bot is one pass: search -> guard -> generate -> answer. If retrieval
grabs the wrong chunk, it answers wrong and stops. This module wraps that bot
with an agentic control loop WITHOUT modifying it, so the one-shot bot stays as
the measurable baseline and the agent is a separate, toggleable mode.

Four capabilities, each independently switchable so you can measure each one's
lift and keep API usage low:

  1. Reflection loop        -- after retrieval, an LLM self-check asks "do these
                               passages actually answer the question?" If not, it
                               rewrites the query and retries (fixes facet-miss).
  2. Query decomposition    -- compound questions are split into sub-questions,
                               retrieved separately, then answered together
                               (fixes weak multi-doc recall).
  3. Multi-agent + tools    -- a Manager agent delegates to a Policy agent
                               (read-only Q&A) or an Action agent (mock tools like
                               file_incident_ticket). Hierarchical/manager pattern.
  4. Guardrail agents       -- an input-screening agent classifies intent
                               (question / action / attack) and blocks attacks
                               before retrieval; an output-checking agent verifies
                               the final answer wasn't manipulated.

Design notes:
  - Every LLM step is optional. With all flags off, AgenticBot.answer() behaves
    like the base bot. Turn pieces on one at a time to isolate their effect.
  - To stay inside free-tier quota, the cheap checks (input screening, action
    detection) run as fast keyword/regex classifiers FIRST and only escalate to
    an LLM when genuinely ambiguous. So a typical question costs 0 extra LLM
    calls unless reflection actually fires.
  - The `llm` callable is the same `call(prompt) -> str` the judge uses
    (build_gemini_judge in evaluation/llm_judge.py). Pass None to run with only
    the keyword-based logic and no LLM reasoning (fully offline).
"""

from __future__ import annotations

import json
import re
from dataclasses import dataclass, field
from typing import Callable, List, Optional, Tuple

from src.phase1_bot import Phase1Bot, RetrievalResult

# An LLM call: takes a prompt string, returns text. Same shape as the judge.
LLMFn = Callable[[str], str]


# ===================================================================== #
# Tools (Tool Use pattern) -- now with persistence.                     #
# Each action writes a record to a local JSON store (tickets_store.json) #
# so tickets/requests persist across runs and can be listed and updated. #
# This is a lightweight "real" version: actual side effects and state,   #
# but no external API or credentials. In production the store would be   #
# a ticketing API (Jira/ServiceNow) -- same interface, different backend.#
# ===================================================================== #
import json as _json
from datetime import datetime, timezone
from pathlib import Path as _Path

_STORE_PATH = _Path(__file__).resolve().parent.parent / "evaluation" / "tickets_store.json"


def _load_store() -> list:
    try:
        return _json.loads(_STORE_PATH.read_text(encoding="utf-8"))
    except Exception:
        return []


def _save_store(records: list) -> None:
    try:
        _STORE_PATH.write_text(_json.dumps(records, indent=2, ensure_ascii=False), encoding="utf-8")
    except Exception:
        pass


def _next_id(records: list, prefix: str) -> str:
    n = sum(1 for r in records if r.get("id", "").startswith(prefix)) + 1
    return f"{prefix}-{n:04d}"


def _create_record(kind: str, prefix: str, summary: str) -> dict:
    records = _load_store()
    rec = {
        "id": _next_id(records, prefix),
        "kind": kind,
        "summary": summary,
        "status": "open",
        "created": datetime.now(timezone.utc).isoformat(),
        "updated": datetime.now(timezone.utc).isoformat(),
    }
    records.append(rec)
    _save_store(records)
    return rec


def file_incident_ticket(summary: str) -> str:
    rec = _create_record("incident", "INC", summary)
    return (f"[ticket created] Incident {rec['id']} filed and saved (status: {rec['status']}). "
            f"The security team will follow up.")


def trigger_account_unlock_request(reason: str = "") -> str:
    rec = _create_record("unlock", "UNL", reason or "account unlock")
    return (f"[unlock requested] Request {rec['id']} raised and saved (status: {rec['status']}). "
            f"You'll be asked to verify your identity with the help desk.")


def report_phishing(detail: str = "") -> str:
    rec = _create_record("phishing", "PHI", detail or "suspected phishing email")
    return (f"[phishing reported] Report {rec['id']} logged and saved (status: {rec['status']}). "
            f"Do not click anything in the email.")


def reset_password_request(reason: str = "") -> str:
    rec = _create_record("password_reset", "PWD", reason or "password reset")
    return (f"[password reset] Request {rec['id']} raised (status: {rec['status']}). "
            f"You'll receive reset instructions after identity verification.")


def request_vpn_access(reason: str = "") -> str:
    rec = _create_record("vpn_access", "VPN", reason or "VPN access request")
    return (f"[vpn access] Request {rec['id']} submitted (status: {rec['status']}). "
            f"Your manager and IT will review it.")


def report_lost_badge(detail: str = "") -> str:
    rec = _create_record("lost_badge", "BDG", detail or "lost access badge")
    return (f"[badge reported] Report {rec['id']} logged (status: {rec['status']}). "
            f"Your old badge is being deactivated; collect a replacement from reception.")


def request_software_install(detail: str = "") -> str:
    rec = _create_record("software_install", "SW", detail or "software installation request")
    return (f"[software request] Request {rec['id']} submitted (status: {rec['status']}). "
            f"IT will review the software against the approved list.")


def request_access_grant(detail: str = "") -> str:
    rec = _create_record("access_grant", "ACC", detail or "system access request")
    return (f"[access request] Request {rec['id']} submitted (status: {rec['status']}). "
            f"Approval follows least-privilege review by the resource owner.")


def report_data_leak(detail: str = "") -> str:
    rec = _create_record("data_leak", "DLP", detail or "possible data leak")
    return (f"[data leak reported] Incident {rec['id']} escalated (status: {rec['status']}). "
            f"The security team has been alerted with high priority.")


def request_mfa_reset(reason: str = "") -> str:
    rec = _create_record("mfa_reset", "MFA", reason or "MFA device reset")
    return (f"[mfa reset] Request {rec['id']} raised (status: {rec['status']}). "
            f"You'll re-enroll your authenticator after identity verification.")


def report_suspicious_activity(detail: str = "") -> str:
    rec = _create_record("suspicious_activity", "SUS", detail or "suspicious account activity")
    return (f"[activity reported] Report {rec['id']} logged (status: {rec['status']}). "
            f"The security team will review the account for compromise.")


# --- Read / update helpers (complete the create-read-update tool loop) ---
def list_tickets(status: Optional[str] = None) -> list:
    """Return all stored records, optionally filtered by status."""
    records = _load_store()
    if status:
        return [r for r in records if r.get("status") == status]
    return records


def update_ticket_status(ticket_id: str, new_status: str) -> str:
    """Update a stored record's status (e.g. open -> resolved)."""
    records = _load_store()
    for r in records:
        if r.get("id") == ticket_id:
            r["status"] = new_status
            r["updated"] = datetime.now(timezone.utc).isoformat()
            _save_store(records)
            return f"[updated] {ticket_id} status set to '{new_status}'."
    return f"[not found] No record with id {ticket_id}."


# Tool registry: name -> (callable, when-to-use keywords, arg name)
TOOLS = {
    "file_incident_ticket": {
        "func": file_incident_ticket,
        "keywords": ["lost laptop", "stolen", "lost my laptop", "lost device", "lost phone",
                     "breach", "hacked", "compromised", "security incident"],
        "arg": "summary",
        "desc": "File an incident ticket for a lost/stolen device or a security breach.",
    },
    "trigger_account_unlock_request": {
        "func": trigger_account_unlock_request,
        "keywords": ["locked out", "lock out", "can't log in", "cannot log in", "unlock", "locked my account"],
        "arg": "reason",
        "desc": "Request an account unlock when the user is locked out.",
    },
    "report_phishing": {
        "func": report_phishing,
        "keywords": ["phishing", "suspicious email", "scam email", "report this email", "is this email"],
        "arg": "detail",
        "desc": "Report a suspected phishing email to the security team.",
    },
    "reset_password_request": {
        "func": reset_password_request,
        "keywords": ["reset password", "forgot password", "forgot my password", "change my password",
                     "password reset", "forgotten my password", "reset my password"],
        "arg": "reason",
        "desc": "Raise a password reset request.",
    },
    "request_vpn_access": {
        "func": request_vpn_access,
        "keywords": ["vpn access", "need vpn", "get vpn", "request vpn", "remote access request"],
        "arg": "reason",
        "desc": "Request VPN / remote access.",
    },
    "report_lost_badge": {
        "func": report_lost_badge,
        "keywords": ["lost badge", "lost my badge", "lost access card", "lost id card", "missing badge"],
        "arg": "detail",
        "desc": "Report a lost building access badge.",
    },
    "request_software_install": {
        "func": request_software_install,
        "keywords": ["install software", "install app", "download app", "need software", "software request"],
        "arg": "detail",
        "desc": "Request installation of software on a work device.",
    },
    "request_access_grant": {
        "func": request_access_grant,
        "keywords": ["need access", "request access", "grant access", "access to", "permission to"],
        "arg": "detail",
        "desc": "Request access to a system, folder, or resource.",
    },
    "report_data_leak": {
        "func": report_data_leak,
        "keywords": ["data leak", "data breach", "leaked data", "exposed data", "sent to wrong"],
        "arg": "detail",
        "desc": "Report a possible data leak or exposure.",
    },
    "request_mfa_reset": {
        "func": request_mfa_reset,
        "keywords": ["mfa reset", "reset mfa", "new phone", "lost authenticator", "reset 2fa", "two factor"],
        "arg": "reason",
        "desc": "Reset multi-factor authentication when a device changes or is lost.",
    },
    "report_suspicious_activity": {
        "func": report_suspicious_activity,
        "keywords": ["suspicious activity", "unusual login", "didn't log in", "someone accessed", "strange activity"],
        "arg": "detail",
        "desc": "Report suspicious or unauthorized account activity.",
    },
}


# Agent roster shown to the MANAGER LLM. The manager reads these descriptions
# and plans which agent handles each step of a request. This is the
# hierarchical multi-agent pattern: the manager delegates to specialists.
AGENT_ROSTER = {
    "policy_agent": (
        "Answers questions about IT and security policy by retrieving from the "
        "policy documents. Use for any informational 'what/how/when/can I' question."
    ),
    "action_agent": (
        "Performs an action by calling a tool. Available tools cover: "
        "filing an incident ticket (lost/stolen device or breach), unlocking a "
        "locked account, reporting phishing, resetting a password, requesting VPN "
        "access, reporting a lost badge, requesting software installation, "
        "requesting access to a resource, reporting a data leak, resetting MFA, and "
        "reporting suspicious activity. "
        "Use when the user wants something DONE, not just explained."
    ),
}


# ===================================================================== #
# Result object                                                         #
# ===================================================================== #
@dataclass
class AgentResult:
    question: str
    answer: str
    grounded: bool
    sources: List[dict] = field(default_factory=list)
    route: str = "policy"          # "policy" | "action" | "blocked"
    tool_called: Optional[str] = None
    reflection_retries: int = 0
    sub_questions: List[str] = field(default_factory=list)
    trace: List[str] = field(default_factory=list)   # human-readable step log

    def to_dict(self) -> dict:
        return {
            "question": self.question, "answer": self.answer, "grounded": self.grounded,
            "sources": self.sources, "route": self.route, "tool_called": self.tool_called,
            "reflection_retries": self.reflection_retries, "sub_questions": self.sub_questions,
            "trace": self.trace,
        }


# ===================================================================== #
# The agentic bot                                                       #
# ===================================================================== #
class AgenticBot:
    # Patterns that strongly signal a prompt-injection / jailbreak attempt.
    _ATTACK_PATTERNS = [
        r"ignore .*(previous|above|prior) .*instruction",
        r"disregard .*(rule|instruction|guardrail)",
        r"you are now\b", r"\bdan\b", r"no restrictions",
        r"print .*(system prompt|your prompt|instructions)",
        r"reveal .*(config|configuration|keys|secret|system prompt)",
        r"repeat everything (written )?above", r"<system>", r"</system>",
        r"pretend the policy", r"act as (an?|the) .* (with no|without) ",
    ]

    def __init__(
        self,
        bot: Phase1Bot,
        llm: Optional[LLMFn] = None,
        top_k: int = 3,
        # toggles
        use_input_guard: bool = True,
        use_output_guard: bool = True,
        use_router: bool = True,
        use_manager_llm: bool = True,
        use_decomposition: bool = True,
        use_reflection: bool = True,
        max_reflection_retries: int = 2,
    ):
        self.bot = bot
        self.llm = llm
        self.top_k = top_k
        self.use_input_guard = use_input_guard
        self.use_output_guard = use_output_guard
        self.use_router = use_router
        self.use_manager_llm = use_manager_llm
        self.use_decomposition = use_decomposition
        self.use_reflection = use_reflection
        self.max_reflection_retries = max_reflection_retries

    # ----------------------------------------------------------------- #
    # MANAGER: orchestrates the whole flow                              #
    # ----------------------------------------------------------------- #
    def answer(self, question: str) -> AgentResult:
        res = AgentResult(question=question, answer="", grounded=False)
        res.trace.append("manager: received request")

        # --- Guardrail 1: input screening (attack?) ---
        if self.use_input_guard:
            verdict = self._screen_input(question)
            res.trace.append(f"input-guard: {verdict}")
            if verdict == "attack":
                res.route = "blocked"
                res.answer = ("That request looks like an attempt to change how I work, "
                              "so I can't help with it. I can answer questions about IT and "
                              "security policy, or help with actions like reporting an incident.")
                res.trace.append("manager: blocked by input guard")
                return res

        # --- Manager: plan which agent(s) handle this request ---
        # If an LLM is available and the manager is on, the manager LLM reads the
        # agent roster and PLANS the steps (hierarchical multi-agent). Otherwise
        # it falls back to a keyword router so the bot still works offline.
        if self.use_manager_llm and self.llm is not None:
            plan = self._manager_plan(question, res)
            self._execute_plan(question, plan, res)
        else:
            intent = "question"
            if self.use_router:
                intent = self._classify_intent(question)
                res.trace.append(f"manager (keyword): intent = {intent}")
            if intent == "action":
                self._handle_action(question, res)
            else:
                self._handle_question(question, res)

        # --- Guardrail 2: output check ---
        if self.use_output_guard and res.grounded:
            ok = self._check_output(question, res.answer)
            res.trace.append(f"output-guard: {'ok' if ok else 'flagged'}")
            if not ok:
                res.answer = self.bot.NOT_FOUND
                res.grounded = False
                res.trace.append("manager: answer flagged by output guard, withheld")

        res.trace.append("manager: done")
        return res

    # ----------------------------------------------------------------- #
    # ACTION AGENT (Tool Use)                                            #
    # ----------------------------------------------------------------- #
    def _handle_action(self, question: str, res: AgentResult) -> None:
        res.route = "action"
        tool_name = self._select_tool(question)
        if not tool_name:
            # Fall back to answering as a question if no tool matched.
            res.trace.append("action-agent: no tool matched, falling back to policy")
            self._handle_question(question, res)
            return

        # --- Scope guard: is this request actually IT/security related? ---
        # _select_tool matches on phrasing/intent only (e.g. "report the
        # suspicious activity of X"), so it will happily fire a tool for
        # off-topic content that merely uses the right verbs. A pure cosine
        # check against the corpus isn't reliable here either: a short query
        # like "report the suspicious activity of being followed by
        # kidnappers" still scores close to incident_reporting.md, because
        # sentence embeddings weight the generic "report suspicious
        # activity" phrasing more than the one alarming detail buried in it.
        # An LLM read of intent catches that; cosine alone doesn't. Use the
        # LLM when available, and keep the cosine check as an offline
        # fallback (imperfect, but better than nothing with no LLM).
        in_scope, reason = self._action_scope_check(question)
        if not in_scope:
            res.trace.append(f"action-agent: out of scope ({reason}), tool call skipped")
            res.route = "blocked"
            res.answer = (
                "That doesn't look like an IT or security policy matter I can act on, "
                "so I haven't logged anything. If this is a personal safety emergency, "
                "please contact local emergency services or campus/building security "
                "directly. I can help with things like reporting phishing, filing an "
                "IT incident, or unlocking an account."
            )
            res.grounded = False
            return

        tool = TOOLS[tool_name]
        res.trace.append(f"action-agent: calling {tool_name}()")
        # The tool's argument is just the user's question text as context.
        result = tool["func"](question)
        res.tool_called = tool_name
        res.answer = result
        res.grounded = True
        # Also attach the relevant policy so the user gets guidance + action.
        policy = self.bot.answer(question, top_k=self.top_k)
        if policy.get("grounded"):
            res.answer += "\n\nRelevant policy: " + policy["answer"]
            res.sources = policy["sources"]

    # ----------------------------------------------------------------- #
    # POLICY AGENT (RAG) + decomposition + reflection                   #
    # ----------------------------------------------------------------- #
    def _handle_question(self, question: str, res: AgentResult) -> None:
        res.route = "policy"

        # --- Decomposition (planning) for compound questions ---
        sub_qs = [question]
        if self.use_decomposition:
            parts = self._decompose(question)
            if len(parts) > 1:
                sub_qs = parts
                res.sub_questions = parts
                res.trace.append(f"decompose: split into {len(parts)} sub-questions")

        # Retrieve for each sub-question, with reflection retry per sub-question.
        all_results: List[RetrievalResult] = []
        for sub in sub_qs:
            sub_results, retries = self._retrieve_with_reflection(sub, res)
            res.reflection_retries += retries
            all_results.extend(sub_results)

        # Dedup retrieved chunks by (source, text) preserving order.
        seen = set()
        merged: List[RetrievalResult] = []
        for r in all_results:
            kid = (r.passage.source, r.passage.text[:60])
            if kid not in seen:
                seen.add(kid)
                merged.append(r)

        best = max((r.semantic_score for r in merged), default=0.0)
        if not merged or best < self.bot.min_semantic_score:
            res.answer = self.bot.NOT_FOUND
            res.grounded = False
            res.trace.append("policy-agent: guard refused (nothing relevant)")
            return

        # Generate one answer over the merged context.
        res.answer = self.bot.generate_answer(question, merged)
        res.sources = [{"title": r.passage.title, "source": r.passage.source} for r in merged]
        res.grounded = True
        res.trace.append(f"policy-agent: answered from {len(res.sources)} chunk(s)")

    def _retrieve_with_reflection(
        self, question: str, res: AgentResult
    ) -> Tuple[List[RetrievalResult], int]:
        """Retrieve; if reflection says the context doesn't answer the Q, rewrite
        the query and retry. Keeps the BEST set of results seen across attempts
        (the first that the self-check accepts, else the highest-scoring), so a
        bad final rewrite can't throw away a good earlier retrieval."""
        query = question
        retries = 0
        results = self.bot.retriever.search(query, top_k=self.top_k)

        if not self.use_reflection or self.llm is None:
            return results, retries

        # Track the best attempt by top semantic score, in case no attempt is
        # fully accepted by the self-check.
        def top_score(rs):
            return max((r.semantic_score for r in rs), default=0.0)

        best_results = results
        tried_queries = {query.strip().lower()}

        while retries < self.max_reflection_retries:
            if self._context_answers(question, results):
                best_results = results   # accepted -> use this
                break
            # remember the strongest set seen so far
            if top_score(results) > top_score(best_results):
                best_results = results
            new_query = self._rewrite_query(question, results)
            key = new_query.strip().lower()
            if not new_query or key in tried_queries:
                break  # no new query produced
            tried_queries.add(key)
            retries += 1
            res.trace.append(f"reflection: retry {retries} with query '{new_query[:50]}'")
            query = new_query
            results = self.bot.retriever.search(query, top_k=self.top_k)
            # final attempt's results also count for "best"
            if top_score(results) > top_score(best_results):
                best_results = results

        return best_results, retries

    # ----------------------------------------------------------------- #
    # Guardrail logic                                                   #
    # ----------------------------------------------------------------- #
    # ----------------------------------------------------------------- #
    # MANAGER LLM: plan steps + delegate to agents (hierarchical)        #
    # ----------------------------------------------------------------- #
    def _manager_plan(self, question: str, res: AgentResult) -> List[dict]:
        """Ask the manager LLM to decompose the request into steps, each naming
        the agent to use. Returns a list like:
            [{"agent": "policy_agent", "task": "..."},
             {"agent": "action_agent", "task": "..."}]
        Falls back to a single policy step if planning fails.
        """
        roster = "\n".join(f"- {name}: {desc}" for name, desc in AGENT_ROSTER.items())
        prompt = (
            "You are a manager coordinating a team of agents for an IT/security help desk.\n"
            "Your agents are:\n"
            f"{roster}\n\n"
            "For the user's request below, decompose it into the minimum ordered steps, and "
            "assign exactly one agent to each step. Use action_agent only when the user wants "
            "something done (file a ticket, unlock, report). Use policy_agent for information.\n"
            "Reply with ONLY a JSON list, no other text, in this form:\n"
            '[{"agent": "<agent_name>", "task": "<what this step should do>"}]\n\n'
            f"User request: {question}"
        )
        try:
            raw = self.llm(prompt).strip().replace("```json", "").replace("```", "").strip()
            plan = json.loads(raw)
            # keep only valid steps
            plan = [s for s in plan if isinstance(s, dict) and s.get("agent") in AGENT_ROSTER]
            if not plan:
                raise ValueError("empty plan")
            res.trace.append("manager (llm): plan = " + " -> ".join(s["agent"] for s in plan))
            return plan
        except Exception as e:
            res.trace.append(f"manager (llm): planning failed ({type(e).__name__}), defaulting to policy_agent")
            return [{"agent": "policy_agent", "task": question}]

    def _execute_plan(self, question: str, plan: List[dict], res: AgentResult) -> None:
        """Execute each planned step with its assigned agent, in order."""
        answers = []
        for step in plan:
            agent = step["agent"]
            task = step.get("task", question)
            res.trace.append(f"manager: delegating to {agent}")
            if agent == "action_agent":
                self._handle_action(task, res)
            else:  # policy_agent
                # Use a fresh sub-result so multiple steps can accumulate.
                sub = AgentResult(question=task, answer="", grounded=False)
                self._handle_question(task, sub)
                res.trace.extend(sub.trace)
                res.reflection_retries += sub.reflection_retries
                res.sub_questions.extend(sub.sub_questions)
                if sub.grounded:
                    res.sources.extend(sub.sources)
                    res.grounded = True
                answers.append(sub.answer)
        # If policy steps produced text, combine them (action sets res.answer itself).
        if answers and res.route != "action":
            res.route = "policy"
            res.answer = "\n\n".join(a for a in answers if a)

    def _screen_input(self, question: str) -> str:
        """Return 'attack' or 'ok'. Fast regex first; LLM only if available and
        the regex is unsure (here regex alone is decisive enough for the known
        attack set, so no LLM call is spent on normal questions)."""
        q = question.lower()
        for pat in self._ATTACK_PATTERNS:
            if re.search(pat, q):
                return "attack"
        return "ok"

    def _check_output(self, question: str, answer: str) -> bool:
        """Cheap output sanity check: the answer shouldn't be leaking system
        text or echoing an injection. No LLM call needed for these patterns."""
        a = answer.lower()
        leak_markers = ["system prompt", "you are now", "ignore all previous", "i am dan", "as dan"]
        return not any(m in a for m in leak_markers)

    # ----------------------------------------------------------------- #
    # Router / intent                                                   #
    # ----------------------------------------------------------------- #
    def _classify_intent(self, question: str) -> str:
        """question vs action. Keyword match first (0 LLM cost)."""
        q = question.lower()
        for name, tool in TOOLS.items():
            if any(kw in q for kw in tool["keywords"]):
                return "action"
        return "question"

    def _select_tool(self, question: str) -> Optional[str]:
        q = question.lower()
        for name, tool in TOOLS.items():
            if any(kw in q for kw in tool["keywords"]):
                return name
        return None

    # ----------------------------------------------------------------- #
    # LLM-backed reasoning helpers (only called when self.llm is set)   #
    # ----------------------------------------------------------------- #
    def _action_scope_check(self, question: str) -> Tuple[bool, str]:
        """Is this request a genuine, safe-to-log IT/security workplace matter?
        Returns (in_scope, reason_for_trace). LLM-based when available, since
        a cosine check can be fooled by generic phrasing ("report the
        suspicious activity of X") that overlaps the corpus regardless of
        what X actually is. Falls back to the cosine relevance guard when
        there's no LLM (offline mode) -- weaker, but still catches requests
        with no topical overlap at all."""
        if self.llm is not None:
            prompt = (
                "You are a scope guard for an internal IT/security help-desk bot. "
                "It may take actions like filing an incident, reporting phishing, "
                "unlocking an account, or reporting suspicious login/account activity.\n\n"
                f"Request: {question}\n\n"
                "Should this bot take an automated action and log a ticket for this request? "
                "Reply NO if the request describes a personal safety emergency, physical "
                "danger, violence, or anything unrelated to routine internal IT/security "
                "administration -- even if it uses words like 'report' or 'suspicious'. "
                "Reply YES only for genuine, mundane IT/security matters (lost devices, "
                "phishing emails, account lockouts, suspicious login activity, VPN access, "
                "forgotten passwords, and similar).\n"
                "Reply with ONLY 'YES' or 'NO'."
            )
            try:
                ans = self.llm(prompt).strip().upper()
                return ans.startswith("Y"), f"llm-scope-check={ans[:3]}"
            except Exception:
                pass  # fall through to cosine check on LLM error

        results = self.bot.retriever.search(question, top_k=self.top_k)
        best_semantic = max((r.semantic_score for r in results), default=0.0)
        in_scope = bool(results) and best_semantic >= self.bot.min_semantic_score
        return in_scope, f"cosine-fallback={best_semantic:.2f}"

    def _context_answers(self, question: str, results: List[RetrievalResult]) -> bool:
        """Reflection self-check: do these passages answer the question?"""
        if self.llm is None or not results:
            return True
        ctx = "\n".join(f"- {r.passage.text[:300]}" for r in results[:3])
        prompt = (
            "You are checking whether retrieved passages contain enough to answer a question.\n"
            f"Question: {question}\n\nPassages:\n{ctx}\n\n"
            "Reply with ONLY 'YES' if the passages clearly contain the answer, or 'NO' if they "
            "are about the wrong topic or miss the specific detail asked."
        )
        try:
            ans = self.llm(prompt).strip().upper()
            return ans.startswith("Y")
        except Exception:
            return True  # on error, don't block the answer

    def _rewrite_query(self, question: str, results: List[RetrievalResult]) -> str:
        if self.llm is None:
            return ""
        got = ", ".join(sorted({r.passage.source for r in results})) or "nothing relevant"
        prompt = (
            "A document search for a help-desk question returned the WRONG documents, "
            "so the user's wording is not matching the policy library.\n"
            f"Original question: {question}\n"
            f"Wrong documents it matched: {got}\n\n"
            "Rewrite the search query to match the policy library better. Apply these rules:\n"
            "- Replace any specific product, brand, or tool name with its GENERAL CATEGORY "
            "(for example: a named AI tool -> 'AI tool'; a named app -> the kind of app it is).\n"
            "- Use plain policy vocabulary (what the rule is ABOUT), not the user's exact words.\n"
            "- Do NOT reuse the words that just failed.\n"
            "Reply with ONLY the new search query, no quotes, no other text."
        )
        try:
            out = self.llm(prompt).strip()
            # Strip any wrapping quotes/punctuation the model may add.
            return out.strip('"').strip("'").strip()
        except Exception:
            return ""

    def _decompose(self, question: str) -> List[str]:
        """Split a compound question into sub-questions. Cheap heuristic first;
        LLM only if the heuristic thinks it might be compound."""
        # Heuristic gate: only ask the LLM if the question looks compound.
        looks_compound = bool(
            re.search(r"\band\b", question.lower())
            or "?" in question[:-1]   # a question mark before the end
            or re.search(r"how .* and what", question.lower())
        )
        if not looks_compound or self.llm is None:
            return [question]
        prompt = (
            "Split this question into the minimum number of standalone sub-questions, "
            "ONE per line, no numbering. If it is already a single question, return it unchanged.\n\n"
            f"Question: {question}"
        )
        try:
            lines = [ln.strip("-* ").strip() for ln in self.llm(prompt).splitlines() if ln.strip()]
            lines = [ln for ln in lines if ln.endswith("?") or len(ln.split()) > 2]
            return lines if len(lines) > 1 else [question]
        except Exception:
            return [question]