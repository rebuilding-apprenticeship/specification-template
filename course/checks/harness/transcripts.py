"""Reading resillm transcripts.

resillm writes one JSON line per proxied request to <dir>/<session>.jsonl (internal/transcript in
the resillm repository). Each line has: timestamp, request_id, session, endpoint, model,
actual_model?, provider?, stream, status, latency_ms, cost_usd, retries, usage?, request, response.
`request` is the request body as sent (for Claude Code: the whole conversation so far); `response`
is the JSON response, or the assembled final message for a streamed one.

From that we count, per session:
  requests       every line (including count_tokens and retries the client made)
  agent_requests POST /v1/messages and /v1/chat/completions: one model call each
  prompts        distinct things a person typed: agent-loop requests (ones that offer tools) whose
                 newest user message carries text that isn't a tool result or a system reminder,
                 counted once per distinct text
  tool_calls     tool_use blocks (Anthropic) or tool_calls (OpenAI) in responses
  tokens, cost, errors, models, first and last timestamp
"""

from __future__ import annotations

import hashlib
import json
import re
from dataclasses import asdict, dataclass, field
from datetime import datetime
from pathlib import Path

REQUIRED_KEYS = {"timestamp", "request_id", "session", "endpoint", "stream", "status", "latency_ms", "cost_usd", "retries", "request", "response"}
AGENT_ENDPOINTS = {"/v1/messages", "/v1/chat/completions", "/v1/completions"}
REMINDER = re.compile(r"<system-reminder>.*?</system-reminder>", re.S)


class TranscriptError(ValueError):
    pass


@dataclass
class Session:
    session: str
    file: str
    requests: int = 0
    agent_requests: int = 0
    count_tokens: int = 0
    prompts: int = 0
    tool_calls: int = 0
    errors: int = 0
    retries: int = 0
    input_tokens: int = 0
    output_tokens: int = 0
    cache_write_tokens: int = 0
    cache_read_tokens: int = 0
    cost_usd: float = 0.0
    models: dict[str, int] = field(default_factory=dict)
    tools: dict[str, int] = field(default_factory=dict)
    start: str | None = None
    end: str | None = None
    malformed_lines: int = 0

    def as_dict(self) -> dict:
        d = asdict(self)
        d["cost_usd"] = round(self.cost_usd, 4)
        return d


def parse_time(value: str) -> datetime:
    # Go writes RFC 3339 with up to nine fractional digits; Python takes six.
    m = re.match(r"^(.*T\d\d:\d\d:\d\d)(\.\d+)?(Z|[+-]\d\d:\d\d)$", value)
    if not m:
        raise TranscriptError(f"timestamp {value!r} isn't RFC 3339")
    frac = (m.group(2) or ".0")[:7]
    return datetime.fromisoformat(m.group(1) + frac + m.group(3).replace("Z", "+00:00"))


def read_lines(path: Path) -> tuple[list[dict], int]:
    entries, bad = [], 0
    for raw in path.read_text(encoding="utf-8").splitlines():
        if not raw.strip():
            continue
        try:
            e = json.loads(raw)
        except json.JSONDecodeError:
            bad += 1
            continue
        if not isinstance(e, dict) or not REQUIRED_KEYS <= e.keys():
            bad += 1
            continue
        entries.append(e)
    return entries, bad


def _text_of(content) -> str:
    """The human-typed text of a user message: text blocks only, reminders removed."""
    if isinstance(content, str):
        return REMINDER.sub("", content).strip()
    if not isinstance(content, list):
        return ""
    if any(isinstance(b, dict) and b.get("type") == "tool_result" for b in content):
        return ""
    parts = [REMINDER.sub("", b.get("text", "")).strip() for b in content if isinstance(b, dict) and b.get("type") == "text"]
    return "\n".join(p for p in parts if p)


def newest_prompt(request) -> str:
    if not isinstance(request, dict):
        return ""
    messages = request.get("messages") or []
    if not messages or not isinstance(messages[-1], dict) or messages[-1].get("role") != "user":
        return ""
    return _text_of(messages[-1].get("content"))


def tool_calls(response) -> list[str]:
    if not isinstance(response, dict):
        return []
    names = [b.get("name", "?") for b in response.get("content") or [] if isinstance(b, dict) and b.get("type") == "tool_use"]
    for choice in response.get("choices") or []:
        for call in ((choice or {}).get("message") or {}).get("tool_calls") or []:
            names.append(((call or {}).get("function") or {}).get("name", "?"))
    return names


def summarise(path: Path) -> Session:
    entries, bad = read_lines(path)
    s = Session(session=path.stem, file=path.name, malformed_lines=bad)
    seen_prompts: set[str] = set()
    times = []
    for e in entries:
        s.requests += 1
        times.append(parse_time(e["timestamp"]))
        if e["endpoint"] == "/v1/messages/count_tokens":
            s.count_tokens += 1
        if e["endpoint"] in AGENT_ENDPOINTS:
            s.agent_requests += 1
            if e.get("model"):
                s.models[e["model"]] = s.models.get(e["model"], 0) + 1
            # Claude Code's side requests (titles, topic checks) carry no tools; only the agent loop counts
            req = e["request"] if isinstance(e["request"], dict) else {}
            prompt = newest_prompt(req) if (req.get("tools") or e["endpoint"] != "/v1/messages") else ""
            if prompt:
                h = hashlib.sha256(prompt.encode()).hexdigest()
                if h not in seen_prompts:
                    seen_prompts.add(h)
                    s.prompts += 1
            for name in tool_calls(e["response"]):
                s.tool_calls += 1
                s.tools[name] = s.tools.get(name, 0) + 1
        if int(e["status"]) >= 400:
            s.errors += 1
        s.retries += int(e.get("retries") or 0)
        s.cost_usd += float(e.get("cost_usd") or 0)
        u = e.get("usage") or {}
        s.input_tokens += int(u.get("input_tokens") or 0)
        s.output_tokens += int(u.get("output_tokens") or 0)
        s.cache_write_tokens += int(u.get("cache_creation_input_tokens") or 0)
        s.cache_read_tokens += int(u.get("cache_read_input_tokens") or 0)
    if times:
        s.start, s.end = min(times).isoformat(), max(times).isoformat()
    return s


def run_number(session: str, code: str) -> int | None:
    m = re.fullmatch(re.escape(code) + r"-r(\d+)", session, re.I)
    return int(m.group(1)) if m else None


def exercise_sessions(folder: Path, code: str) -> list[Session]:
    """Every <code>-rN.jsonl in folder, in run order."""
    if not folder.is_dir():
        return []
    found = [(run_number(p.stem, code), p) for p in folder.glob(f"{code}-r*.jsonl")]
    return [summarise(p) for n, p in sorted((n, p) for n, p in found if n is not None)]
