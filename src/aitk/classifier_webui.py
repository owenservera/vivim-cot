"""
Web UI AI Traffic Classifier

Detects AI web interface traffic (ChatGPT, Claude, Gemini web interfaces).
These have completely different body structures than the API.
"""

import json
import re
from dataclasses import dataclass


@dataclass
class WebUIMatch:
    """Result of Web UI classification."""

    is_ai: bool
    provider: str
    prompt_text: str
    response_text: str
    confidence: float
    conversation_id: str
    signals: list


class WebUIClassifier:
    """
    Detects and extracts text from AI web interface traffic.

    Key insight: Web UIs send conversation history to backend APIs
    that are DIFFERENT from the public developer APIs, but they still
    contain the user's text in recognizable structures.
    """

    WEB_UI_PATTERNS = [
        {
            "hosts": ["chatgpt.com", "chat.openai.com"],
            "paths": [
                r"/backend-api/conversation$",
                r"/backend-api/lat/r$",
            ],
            "extractor": "_extract_chatgpt",
            "provider": "ChatGPT-Web",
        },
        {
            "hosts": ["claude.ai"],
            "paths": [
                r"/api/organizations/.+/chat_conversations/.+/completion$",
                r"/api/append_message",
                r"/api/complete",
            ],
            "extractor": "_extract_claude_web",
            "provider": "Claude-Web",
        },
        {
            "hosts": ["gemini.google.com"],
            "paths": [
                r"/_/BardChatUi/data/assistant",
                r"/app/_/ml",
            ],
            "extractor": "_extract_gemini_web",
            "provider": "Gemini-Web",
        },
        {
            "hosts": ["chat.deepseek.com"],
            "paths": [
                r"/api/v0/chat/completion",
                r"/api/v0/chat/create_chat",
            ],
            "extractor": "_extract_deepseek_web",
            "provider": "DeepSeek-Web",
        },
        {
            "hosts": ["kimi.moonshot.cn"],
            "paths": [
                r"/api/chat/.+/completion",
                r"/api/chat$",
            ],
            "extractor": "_extract_kimi_web",
            "provider": "Kimi-Web",
        },
        {
            "hosts": ["yiyan.baidu.com", "chat.baidu.com"],
            "paths": [
                r"/eb/chat/completion",
                r"/eb/chat/new",
            ],
            "extractor": "_extract_ernie_web",
            "provider": "Ernie-Web",
        },
        {
            "hosts": ["tongyi.aliyun.com", "qianwen.aliyun.com"],
            "paths": [
                r"/dialog/conversation",
                r"/api/chat/send",
            ],
            "extractor": "_extract_qwen_web",
            "provider": "Qwen-Web",
        },
        {
            "hosts": ["chatglm.cn"],
            "paths": [
                r"/chatglm/backend-api/assistant",
                r"/chatglm/backend-api/v1/stream",
            ],
            "extractor": "_extract_chatglm_web",
            "provider": "ChatGLM-Web",
        },
        {
            "hosts": ["www.perplexity.ai", "perplexity.ai"],
            "paths": [
                r"/socket.io/",
            ],
            "extractor": "_extract_perplexity_web",
            "provider": "Perplexity-Web",
        },
        {
            "hosts": ["poe.com"],
            "paths": [
                r"/api/gql_POST",
                r"/api/send_message",
            ],
            "extractor": "_extract_poe_web",
            "provider": "Poe-Web",
        },
    ]

    def __init__(self):
        for pattern in self.WEB_UI_PATTERNS:
            pattern["_host_set"] = set(pattern["hosts"])
            pattern["_path_compiled"] = [re.compile(p, re.IGNORECASE) for p in pattern["paths"]]

    def classify(
        self, host: str, path: str, method: str, headers: dict, body: bytes
    ) -> WebUIMatch | None:
        """Check if this request is from a known AI web UI."""

        if method not in ("POST", "PUT", "PATCH"):
            return None

        host_clean = host.lower().split(":")[0]

        for pattern in self.WEB_UI_PATTERNS:
            if host_clean not in pattern["_host_set"]:
                continue

            for compiled_path in pattern["_path_compiled"]:
                if compiled_path.search(path):
                    extractor = getattr(self, pattern["extractor"], self._extract_generic_web)
                    prompt_text, conv_id = extractor(body, headers)

                    if prompt_text:
                        return WebUIMatch(
                            is_ai=True,
                            provider=pattern["provider"],
                            prompt_text=prompt_text,
                            response_text="",
                            confidence=0.95,
                            conversation_id=conv_id,
                            signals=[f"webui_match:{pattern['provider']}"],
                        )

        return self._detect_generic_webui(host_clean, path, headers, body)

    def classify_response(self, host: str, headers: dict, body: bytes, is_streaming: bool) -> str:
        """Extract response text from web UI response."""

        host_clean = host.lower().split(":")[0]

        if is_streaming:
            return self._extract_webui_stream(body, host_clean)

        return self._extract_webui_response_body(body, host_clean)

    def _extract_chatgpt(self, body: bytes, headers: dict) -> tuple[str, str]:
        """ChatGPT web uses a specific JSON structure."""
        try:
            data = json.loads(body)

            messages = data.get("messages", [])
            if messages:
                texts = []
                for msg in messages:
                    if isinstance(msg, dict):
                        content = msg.get("content", {})
                        if isinstance(content, dict):
                            parts = content.get("parts", [])
                            for part in parts:
                                if isinstance(part, str):
                                    texts.append(part)
                        elif isinstance(content, str):
                            texts.append(content)

                conv_id = data.get("conversation_id", "") or data.get("parent_message_id", "")
                return "\n".join(texts), conv_id

            prompt = data.get("prompt", "")
            if prompt:
                return prompt, data.get("conversation_id", "")

            action = data.get("action", "")
            if action in ("next", "continue", "variant"):
                for msg in data.get("messages", []):
                    if isinstance(msg, dict):
                        author = msg.get("author", {})
                        if isinstance(author, dict) and author.get("role") == "user":
                            content = msg.get("content", {})
                            if isinstance(content, dict):
                                parts = content.get("parts", [])
                                return (
                                    "\n".join(str(p) for p in parts if isinstance(p, str)),
                                    "",
                                )

        except (json.JSONDecodeError, Exception):
            pass

        return self._fallback_text_extract(body), ""

    def _extract_claude_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        """Claude web uses organization-scoped API."""
        try:
            data = json.loads(body)

            prompt = data.get("prompt", "")
            if prompt:
                return prompt, data.get("conversation_uuid", "")

            attachments = data.get("attachments", [])
            texts = []
            if prompt:
                texts.append(prompt)
            for att in attachments:
                if isinstance(att, dict):
                    extracted = att.get("extracted_content", "")
                    if extracted:
                        texts.append(f"[attachment]: {extracted}")

            return "\n".join(texts) if texts else "", data.get("conversation_uuid", "")

        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_deepseek_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        try:
            data = json.loads(body)
            prompt = data.get("prompt", "") or data.get("message", "")
            conv_id = data.get("chat_session_id", "") or data.get("chat_id", "")

            if not prompt:
                messages = data.get("messages", [])
                if messages:
                    last = messages[-1]
                    if isinstance(last, dict):
                        prompt = last.get("content", "")

            return prompt, conv_id
        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_kimi_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        try:
            data = json.loads(body)

            messages = data.get("messages", [])
            if messages:
                last = messages[-1] if messages else {}
                if isinstance(last, dict):
                    return last.get("content", ""), data.get("chat_id", "")

            return data.get("prompt", ""), data.get("chat_id", "")
        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_ernie_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        try:
            data = json.loads(body)
            text = data.get("text", "") or data.get("query", "") or data.get("prompt", "")
            session = data.get("sessionId", "") or data.get("session_id", "")
            return text, session
        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_qwen_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        try:
            data = json.loads(body)

            contents = data.get("contents", [])
            if contents:
                texts = []
                for c in contents:
                    if isinstance(c, dict):
                        texts.append(c.get("content", "") or c.get("text", ""))
                return "\n".join(texts), data.get("sessionId", "")

            prompt = data.get("prompt", "") or data.get("input", "")
            return prompt, data.get("sessionId", "")
        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_chatglm_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        try:
            data = json.loads(body)
            prompt = data.get("prompt", "") or data.get("query", "")
            conv_id = data.get("conversation_id", "")
            return prompt, conv_id
        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_gemini_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        try:
            text = body.decode("utf-8", errors="replace")

            matches = re.findall(r'"([^"]{10,500})"', text)
            if matches:
                prompt = max(matches, key=len)
                return prompt, ""
        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_perplexity_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        try:
            text = body.decode("utf-8", errors="replace")
            match = re.search(r"\d+(\[.+\])", text)
            if match:
                data = json.loads(match.group(1))
                if isinstance(data, list) and len(data) >= 2:
                    payload = data[1] if isinstance(data[1], dict) else {}
                    query = payload.get("query", "") or payload.get("text", "")
                    return query, payload.get("frontend_session_id", "")
        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_poe_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        try:
            data = json.loads(body)
            variables = data.get("variables", {})
            query_text = variables.get("query", "") or variables.get("message", "")

            if not query_text:
                gql = data.get("query", "")
                if "sendMessage" in str(gql) or "AddMessage" in str(gql):
                    query_text = variables.get("query", "") or variables.get(
                        "messageInput", {}
                    ).get("text", "")

            return query_text, variables.get("chatId", "")
        except Exception:
            pass
        return self._fallback_text_extract(body), ""

    def _extract_generic_web(self, body: bytes, headers: dict) -> tuple[str, str]:
        """Generic extractor for any web UI."""
        return self._fallback_text_extract(body), ""

    def _detect_generic_webui(
        self, host: str, path: str, headers: dict, body: bytes
    ) -> WebUIMatch | None:
        """Detect AI web UIs we don't explicitly know about."""

        score = 0
        signals = []

        web_path_keywords = [
            (r"/chat/", 3),
            (r"/conversation", 4),
            (r"/completion", 5),
            (r"/message", 3),
            (r"/generate", 4),
            (r"/stream", 3),
            (r"/send", 2),
            (r"/query", 2),
            (r"/ask", 3),
            (r"/dialog", 3),
            (r"/backend-api/", 5),
            (r"/api/chat", 4),
        ]
        for pattern, s in web_path_keywords:
            if re.search(pattern, path, re.IGNORECASE):
                score += s
                signals.append(f"path:{pattern}(+{s})")

        for kw in ["chat", "ai", "gpt", "assistant", "copilot", "bot"]:
            if kw in host:
                score += 3
                signals.append(f"host_keyword:{kw}(+3)")
                break

        try:
            data = json.loads(body)
            if isinstance(data, dict):
                chat_fields = {
                    "prompt",
                    "message",
                    "query",
                    "text",
                    "content",
                    "messages",
                    "input",
                    "conversation_id",
                    "chat_id",
                    "session_id",
                    "parent_message_id",
                }
                matched = chat_fields.intersection(data.keys())
                if matched:
                    score += len(matched) * 3
                    signals.append(f"body_fields:{matched}(+{len(matched) * 3})")

                prompt_text = (
                    data.get("prompt", "")
                    or data.get("message", "")
                    or data.get("query", "")
                    or data.get("text", "")
                    or data.get("input", "")
                )
                if isinstance(prompt_text, str) and len(prompt_text) > 5:
                    if score >= 8:
                        return WebUIMatch(
                            is_ai=True,
                            provider=f"Unknown-Web({host})",
                            prompt_text=prompt_text,
                            response_text="",
                            confidence=min(score / 20.0, 0.9),
                            conversation_id=str(
                                data.get("conversation_id", "")
                                or data.get("chat_id", "")
                                or data.get("session_id", "")
                            ),
                            signals=signals,
                        )
        except Exception:
            pass

        return None

    def _extract_webui_stream(self, body: bytes, host: str) -> str:
        """Extract text from web UI streaming response."""
        try:
            text = body.decode("utf-8", errors="replace")
        except Exception:
            return ""

        full_text = []

        for line in text.split("\n"):
            line = line.strip()

            if line.startswith("data: "):
                data_str = line[6:]
                if data_str in ("[DONE]", ""):
                    continue
                try:
                    data = json.loads(data_str)
                    if isinstance(data, dict):
                        for field in [
                            "content",
                            "text",
                            "result",
                            "message",
                            "delta",
                            "token",
                            "response",
                        ]:
                            val = data.get(field, "")
                            if isinstance(val, str) and val:
                                full_text.append(val)
                                break
                            elif isinstance(val, dict):
                                inner = val.get("content", "") or val.get("text", "")
                                if inner:
                                    full_text.append(inner)
                                    break

                        message = data.get("message", {})
                        if isinstance(message, dict):
                            content = message.get("content", {})
                            if isinstance(content, dict):
                                for part in content.get("parts", []):
                                    if isinstance(part, str):
                                        full_text.append(part)
                except (json.JSONDecodeError, Exception):
                    continue

        return "".join(full_text)

    def _extract_webui_response_body(self, body: bytes, host: str) -> str:
        """Extract text from non-streaming web UI response."""
        try:
            data = json.loads(body)
            if isinstance(data, dict):
                for field in [
                    "response",
                    "result",
                    "content",
                    "text",
                    "message",
                    "answer",
                    "reply",
                    "output",
                ]:
                    val = data.get(field)
                    if isinstance(val, str) and len(val) > 5:
                        return val
                    if isinstance(val, dict):
                        for inner_field in ["content", "text", "parts"]:
                            inner = val.get(inner_field)
                            if isinstance(inner, str):
                                return inner
                            if isinstance(inner, list):
                                return "\n".join(str(p) for p in inner if isinstance(p, str))

                message = data.get("message", {})
                if isinstance(message, dict):
                    content = message.get("content", {})
                    if isinstance(content, dict):
                        parts = content.get("parts", [])
                        return "\n".join(str(p) for p in parts if isinstance(p, str))
        except Exception:
            pass

        return self._fallback_text_extract(body)

    def _fallback_text_extract(self, body: bytes) -> str:
        """Last resort: find the longest readable string in the body."""
        try:
            text = body.decode("utf-8", errors="replace")
            try:
                data = json.loads(text)
                return self._find_longest_string(data)
            except Exception:
                pass
            if len(text) > 10 and text.isprintable():
                return text[:2000]
        except Exception:
            pass
        return ""

    def _find_longest_string(self, obj, depth=0) -> str:
        if depth > 6:
            return ""
        if isinstance(obj, str):
            return obj
        if isinstance(obj, dict):
            longest = ""
            for v in obj.values():
                c = self._find_longest_string(v, depth + 1)
                if len(c) > len(longest):
                    longest = c
            return longest
        if isinstance(obj, list):
            longest = ""
            for item in obj[:20]:
                c = self._find_longest_string(item, depth + 1)
                if len(c) > len(longest):
                    longest = c
            return longest
        return ""
