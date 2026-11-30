"""
Tool-call policies.

Agents act through tool calls the *model* emits (OpenAI ``tool_calls``,
Anthropic ``tool_use`` blocks, MCP ``tools/call``). Each call is flattened to
text ("<tool name> <argument values>") and matched against regex rules whose
action is ``allow``, ``ask`` (human approval) or ``block``.
"""
import json
import re
from dataclasses import dataclass, field
from typing import Any, Dict, List, Optional

ACTION_RANK = {"allow": 0, "ask": 1, "block": 2}


@dataclass
class ToolCall:
    id: str
    name: str
    arguments: Any
    index: int = 0

    @property
    def text(self) -> str:
        return f"{self.name} {flatten(self.arguments)}"

    def to_dict(self) -> Dict[str, Any]:
        return {"id": self.id, "name": self.name, "arguments": self.arguments}


@dataclass
class Verdict:
    action: str = "allow"
    rule_id: str = ""
    rule_name: str = ""
    match: str = ""
    call: Optional[ToolCall] = None
    others: List[Dict[str, Any]] = field(default_factory=list)


def flatten(value: Any) -> str:
    """Join every string/number inside a JSON value so regexes see raw commands (no JSON escaping)."""
    if isinstance(value, str):
        try:
            parsed = json.loads(value)
            if isinstance(parsed, (dict, list)):
                return flatten(parsed)
        except ValueError:
            pass
        return value
    if isinstance(value, dict):
        return " ".join(f"{k} {flatten(v)}" for k, v in value.items())
    if isinstance(value, list):
        return " ".join(flatten(v) for v in value)
    return "" if value is None else str(value)


class PolicyEngine:
    def __init__(self, rules: List[Dict[str, Any]]):
        self.rules = []
        for r in rules or []:
            if not r.get("enabled", True) or r.get("action") not in ACTION_RANK:
                continue
            try:
                self.rules.append((re.compile(r["pattern"], re.IGNORECASE | re.MULTILINE), r))
            except (re.error, KeyError, TypeError):
                continue

    def evaluate_call(self, call: ToolCall) -> Verdict:
        best = Verdict(call=call)
        text = call.text
        for rx, rule in self.rules:
            m = rx.search(text)
            if m and ACTION_RANK[rule["action"]] > ACTION_RANK[best.action]:
                best = Verdict(rule["action"], rule.get("id", ""), rule.get("name", ""), m.group(0)[:120], call)
        return best

    def evaluate(self, calls: List[ToolCall]) -> Verdict:
        """Most severe verdict across all tool calls in one model response."""
        worst = Verdict()
        hits = []
        for c in calls:
            v = self.evaluate_call(c)
            if v.action != "allow":
                hits.append({"tool": c.name, "action": v.action, "rule": v.rule_name})
            if ACTION_RANK[v.action] > ACTION_RANK[worst.action]:
                worst = v
        worst.others = hits
        return worst


# ---------------------------------------------------------------- extraction

def openai_tool_calls(data: Dict[str, Any]) -> List[ToolCall]:
    calls: List[ToolCall] = []
    for choice in data.get("choices") or []:
        msg = choice.get("message") or {}
        for i, tc in enumerate(msg.get("tool_calls") or []):
            fn = tc.get("function") or {}
            calls.append(ToolCall(tc.get("id", f"call_{i}"), fn.get("name", ""), fn.get("arguments", ""), i))
        fc = msg.get("function_call")
        if fc:
            calls.append(ToolCall("function_call", fc.get("name", ""), fc.get("arguments", "")))
    return calls


def anthropic_tool_calls(data: Dict[str, Any]) -> List[ToolCall]:
    return [ToolCall(b.get("id", ""), b.get("name", ""), b.get("input", {}), i)
            for i, b in enumerate(data.get("content") or []) if isinstance(b, dict) and b.get("type") == "tool_use"]


def reject_message(verdict: Verdict, reason: str = "rejected by a human reviewer") -> str:
    name = verdict.call.name if verdict.call else "tool"
    return (f"[AgentShield] The tool call `{name}` was {reason} (policy: {verdict.rule_name or 'manual'}). "
            "Do not retry this action. Tell the user what you intended to do and ask how they want to proceed.")


def rewrite_openai_rejected(data: Dict[str, Any], text: str) -> Dict[str, Any]:
    """Replace tool calls in a chat.completion with a plain assistant message."""
    out = json.loads(json.dumps(data))
    for choice in out.get("choices") or []:
        msg = choice.setdefault("message", {})
        msg.pop("tool_calls", None)
        msg.pop("function_call", None)
        msg["content"] = text
        choice["finish_reason"] = "stop"
    return out


def rewrite_anthropic_rejected(data: Dict[str, Any], text: str) -> Dict[str, Any]:
    out = json.loads(json.dumps(data))
    kept = [b for b in out.get("content") or [] if not (isinstance(b, dict) and b.get("type") == "tool_use")]
    out["content"] = kept + [{"type": "text", "text": text}]
    out["stop_reason"] = "end_turn"
    return out


def openai_sse_text(model: str, text: str) -> bytes:
    """A minimal, valid chat.completion.chunk stream carrying ``text``."""
    base = {"id": "chatcmpl-agentshield", "object": "chat.completion.chunk", "model": model}
    chunks = [
        dict(base, choices=[{"index": 0, "delta": {"role": "assistant", "content": text}, "finish_reason": None}]),
        dict(base, choices=[{"index": 0, "delta": {}, "finish_reason": "stop"}]),
    ]
    return b"".join(f"data: {json.dumps(c)}\n\n".encode() for c in chunks) + b"data: [DONE]\n\n"


def anthropic_sse_text(model: str, text: str) -> bytes:
    events = [
        ("message_start", {"type": "message_start", "message": {"id": "msg_agentshield", "type": "message", "role": "assistant",
                                                                 "model": model, "content": [], "stop_reason": None,
                                                                 "usage": {"input_tokens": 0, "output_tokens": 0}}}),
        ("content_block_start", {"type": "content_block_start", "index": 0, "content_block": {"type": "text", "text": ""}}),
        ("content_block_delta", {"type": "content_block_delta", "index": 0, "delta": {"type": "text_delta", "text": text}}),
        ("content_block_stop", {"type": "content_block_stop", "index": 0}),
        ("message_delta", {"type": "message_delta", "delta": {"stop_reason": "end_turn"}, "usage": {"output_tokens": 0}}),
        ("message_stop", {"type": "message_stop"}),
    ]
    return b"".join(f"event: {e}\ndata: {json.dumps(d)}\n\n".encode() for e, d in events)


# ---------------------------------------------------------------- OpenAI Responses API

def responses_tool_calls(data: Dict[str, Any]) -> List[ToolCall]:
    return [ToolCall(item.get("call_id") or item.get("id", ""), item.get("name", ""), item.get("arguments", ""), i)
            for i, item in enumerate(data.get("output") or []) if isinstance(item, dict) and item.get("type") == "function_call"]


def _responses_message(text: str) -> Dict[str, Any]:
    return {"id": "msg_agentshield", "type": "message", "role": "assistant", "status": "completed",
            "content": [{"type": "output_text", "text": text, "annotations": []}]}


def rewrite_responses_rejected(data: Dict[str, Any], text: str) -> Dict[str, Any]:
    out = json.loads(json.dumps(data))
    kept = [i for i in out.get("output") or [] if not (isinstance(i, dict) and i.get("type") == "function_call")]
    out["output"] = [i for i in kept if i.get("type") == "reasoning"] + [_responses_message(text)]
    out["output_text"] = text
    out["status"] = "completed"
    return out


def responses_sse_text(model: str, text: str) -> bytes:
    msg = _responses_message(text)
    base = {"id": "resp_agentshield", "object": "response", "model": model, "output": []}
    events = [
        ("response.created", {"response": dict(base, status="in_progress")}),
        ("response.output_item.added", {"output_index": 0, "item": dict(msg, status="in_progress", content=[])}),
        ("response.content_part.added", {"item_id": msg["id"], "output_index": 0, "content_index": 0,
                                         "part": {"type": "output_text", "text": "", "annotations": []}}),
        ("response.output_text.delta", {"item_id": msg["id"], "output_index": 0, "content_index": 0, "delta": text}),
        ("response.output_text.done", {"item_id": msg["id"], "output_index": 0, "content_index": 0, "text": text}),
        ("response.content_part.done", {"item_id": msg["id"], "output_index": 0, "content_index": 0, "part": msg["content"][0]}),
        ("response.output_item.done", {"output_index": 0, "item": msg}),
        ("response.completed", {"response": dict(base, status="completed", output=[msg],
                                                 usage={"input_tokens": 0, "output_tokens": 0, "total_tokens": 0})}),
    ]
    return b"".join(f"event: {e}\ndata: {json.dumps(dict(d, type=e, sequence_number=i))}\n\n".encode()
                    for i, (e, d) in enumerate(events))
