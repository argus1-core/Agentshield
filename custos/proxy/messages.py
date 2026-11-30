"""
Message helpers shared by the OpenAI and Anthropic endpoints (v3).

Handles plain-string content, OpenAI content parts ({"type": "text", "text": ...})
and Anthropic content blocks (text / tool_result with nested content).
"""
import json
from typing import Any, Callable, Dict, List, Optional, Tuple


def content_text(content: Any) -> str:
    """Flatten any message content shape into plain text."""
    if content is None:
        return ""
    if isinstance(content, str):
        return content
    if isinstance(content, list):
        return " ".join(t for t in (content_text(p) for p in content) if t)
    if isinstance(content, dict):
        if isinstance(content.get("text"), str):
            return content["text"]
        if "content" in content:  # anthropic tool_result
            return content_text(content["content"])
        return ""
    return str(content)


def responses_messages(body: Dict[str, Any]) -> List[Dict[str, Any]]:
    """View a Responses API ``input`` as chat-style messages (for text extraction and new-turn detection)."""
    inp = body.get("input")
    if isinstance(inp, str):
        return [{"role": "user", "content": inp}]
    out: List[Dict[str, Any]] = []
    for item in inp or []:
        if not isinstance(item, dict):
            continue
        t = item.get("type")
        if t == "function_call":
            out.append({"role": "assistant", "content": f"{item.get('name', '')} {item.get('arguments', '')}"})
        elif t == "function_call_output":
            out.append({"role": "tool", "content": item.get("output", "")})
        elif t == "reasoning":
            continue
        else:
            out.append({"role": item.get("role", "user"), "content": item.get("content", "")})
    return out


def redact_responses_input(body: Dict[str, Any], redact: Callable[[str], Tuple[str, int]]) -> int:
    inp = body.get("input")
    if isinstance(inp, str):
        body["input"], n = redact(inp)
        return n
    total = 0
    for item in inp or []:
        if not isinstance(item, dict):
            continue
        if "content" in item:
            item["content"], n = _redact_value(item["content"], redact)
            total += n
        if isinstance(item.get("output"), str):
            item["output"], n = redact(item["output"])
            total += n
    if isinstance(body.get("instructions"), str):
        body["instructions"], n = redact(body["instructions"])
        total += n
    return total


def messages_text(messages: List[Dict[str, Any]], system: Any = None) -> str:
    parts = [content_text(system)] if system else []
    parts += [content_text(m.get("content")) for m in messages if isinstance(m, dict)]
    return " ".join(p for p in parts if p)


def new_turn_text(messages: List[Dict[str, Any]], system: Any = None) -> str:
    """Text added since the last assistant message.

    Earlier turns were already inspected when they were new, so scanning only
    the fresh turn avoids permanently blocking a conversation that once quoted
    a suspicious phrase (and keeps scanning cheap for long agent histories).
    """
    last_assistant = -1
    for i, m in enumerate(messages):
        if isinstance(m, dict) and m.get("role") == "assistant":
            last_assistant = i
    fresh = messages[last_assistant + 1:]
    text = messages_text(fresh)
    if last_assistant == -1 and system:
        text = (content_text(system) + " " + text).strip()
    return text


def _redact_value(value: Any, redact: Callable[[str], Tuple[str, int]]) -> Tuple[Any, int]:
    if isinstance(value, str):
        return redact(value)
    if isinstance(value, list):
        total, out = 0, []
        for item in value:
            new, n = _redact_value(item, redact)
            out.append(new)
            total += n
        return out, total
    if isinstance(value, dict):
        total, out = 0, dict(value)
        if isinstance(out.get("text"), str):
            out["text"], n = redact(out["text"])
            total += n
        if "content" in out and out.get("type") == "tool_result":
            out["content"], n = _redact_value(out["content"], redact)
            total += n
        return out, total
    return value, 0


redact_value = _redact_value


def redact_messages(messages: List[Dict[str, Any]], redact: Callable[[str], Tuple[str, int]]) -> int:
    """Redact sensitive data in-place across all content shapes. Returns redaction count."""
    total = 0
    for m in messages:
        if isinstance(m, dict) and "content" in m:
            m["content"], n = _redact_value(m["content"], redact)
            total += n
    return total


class SSEUsageTracker:
    """Incrementally parses an SSE stream to recover token usage and output text.

    flavor="openai"    -> chat.completion.chunk events (usage on the final chunk if sent)
    flavor="anthropic" -> message_start / content_block_delta / message_delta events
    """

    def __init__(self, flavor: str = "openai"):
        self.flavor = flavor
        self._buf = ""
        self.prompt_tokens: Optional[int] = None
        self.completion_tokens: Optional[int] = None
        self.text_parts: List[str] = []
        self.reasoning_parts: List[str] = []
        self._tools: Dict[int, Dict[str, Any]] = {}

    @property
    def tool_calls(self) -> List[Dict[str, Any]]:
        """Tool calls assembled from streamed deltas: [{id, name, arguments}]."""
        return [{"id": t.get("id", ""), "name": t.get("name", ""), "arguments": t.get("args", "")}
                for _, t in sorted(self._tools.items())]

    @property
    def reasoning(self) -> str:
        return "".join(self.reasoning_parts)

    @property
    def text(self) -> str:
        return "".join(self.text_parts)

    def feed(self, chunk: bytes) -> None:
        self._buf += chunk.decode("utf-8", errors="ignore")
        while "\n" in self._buf:
            line, self._buf = self._buf.split("\n", 1)
            self._line(line.strip())

    def _line(self, line: str) -> None:
        if not line.startswith("data:"):
            return
        payload = line[5:].strip()
        if not payload or payload == "[DONE]":
            return
        try:
            ev = json.loads(payload)
        except ValueError:
            return
        if self.flavor == "anthropic":
            self._anthropic(ev)
        elif self.flavor == "responses":
            self._responses(ev)
        else:
            self._openai(ev)

    def _openai(self, ev: Dict[str, Any]) -> None:
        for ch in ev.get("choices") or []:
            delta = ch.get("delta") or {}
            if isinstance(delta.get("content"), str):
                self.text_parts.append(delta["content"])
            for key in ("reasoning_content", "reasoning"):
                if isinstance(delta.get(key), str):
                    self.reasoning_parts.append(delta[key])
            for tc in delta.get("tool_calls") or []:
                slot = self._tools.setdefault(tc.get("index", 0), {"args": ""})
                if tc.get("id"):
                    slot["id"] = tc["id"]
                fn = tc.get("function") or {}
                if fn.get("name"):
                    slot["name"] = fn["name"]
                if isinstance(fn.get("arguments"), str):
                    slot["args"] += fn["arguments"]
        usage = ev.get("usage")
        if isinstance(usage, dict):
            self.prompt_tokens = usage.get("prompt_tokens", self.prompt_tokens)
            self.completion_tokens = usage.get("completion_tokens", self.completion_tokens)

    def _anthropic(self, ev: Dict[str, Any]) -> None:
        t = ev.get("type")
        if t == "message_start":
            usage = (ev.get("message") or {}).get("usage") or {}
            self.prompt_tokens = (usage.get("input_tokens") or 0) + (usage.get("cache_read_input_tokens") or 0) + (usage.get("cache_creation_input_tokens") or 0)
            if usage.get("output_tokens") is not None:
                self.completion_tokens = usage["output_tokens"]
        elif t == "content_block_start":
            block = ev.get("content_block") or {}
            if block.get("type") == "tool_use":
                self._tools[ev.get("index", 0)] = {"id": block.get("id", ""), "name": block.get("name", ""), "args": ""}
        elif t == "content_block_delta":
            delta = ev.get("delta") or {}
            if isinstance(delta.get("text"), str):
                self.text_parts.append(delta["text"])
            if isinstance(delta.get("thinking"), str):
                self.reasoning_parts.append(delta["thinking"])
            if delta.get("type") == "input_json_delta" and ev.get("index", 0) in self._tools:
                self._tools[ev["index"]]["args"] += delta.get("partial_json", "")
        elif t == "message_delta":
            usage = ev.get("usage") or {}
            if usage.get("output_tokens") is not None:
                self.completion_tokens = usage["output_tokens"]

    def _responses(self, ev: Dict[str, Any]) -> None:
        t = ev.get("type", "")
        if t == "response.output_text.delta" and isinstance(ev.get("delta"), str):
            self.text_parts.append(ev["delta"])
        elif t in ("response.reasoning_summary_text.delta", "response.reasoning_text.delta") and isinstance(ev.get("delta"), str):
            self.reasoning_parts.append(ev["delta"])
        elif t == "response.output_item.added":
            item = ev.get("item") or {}
            if item.get("type") == "function_call":
                self._tools[ev.get("output_index", 0)] = {"id": item.get("call_id", item.get("id", "")),
                                                          "name": item.get("name", ""), "args": item.get("arguments", "") or ""}
        elif t == "response.function_call_arguments.delta" and ev.get("output_index", 0) in self._tools:
            self._tools[ev["output_index"]]["args"] += ev.get("delta", "")
        elif t in ("response.completed", "response.incomplete", "response.failed"):
            usage = (ev.get("response") or {}).get("usage") or {}
            if usage:
                self.prompt_tokens = usage.get("input_tokens", self.prompt_tokens)
                self.completion_tokens = usage.get("output_tokens", self.completion_tokens)

    def usage(self, prompt_text: str) -> Tuple[int, int]:
        """(prompt_tokens, completion_tokens), estimated at ~4 chars/token when not reported."""
        p = self.prompt_tokens if self.prompt_tokens is not None else max(len(prompt_text) // 4, 1)
        c = self.completion_tokens if self.completion_tokens is not None else max(len(self.text) // 4, 0)
        return int(p), int(c)
