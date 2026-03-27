"""
Universal AI Traffic Classifier

Detects AI API/web traffic by structural analysis, not provider lists.
"""

import json
import re
from dataclasses import dataclass


@dataclass
class ClassificationResult:
    """Result of AI traffic classification."""

    is_ai: bool
    confidence: float  # 0.0 - 1.0
    provider_hint: str  # best guess at provider
    direction: str  # 'request' or 'response'
    extracted_text: str  # actual human/AI text
    model_hint: str  # detected model name if any
    is_streaming: bool
    signals: list  # which signals fired
    is_complete: bool = True  # True if response fully captured, False if partial


class AITrafficClassifier:
    """
    Provider-agnostic AI traffic detector.

    Philosophy: Don't enumerate providers. Detect the SHAPE of AI.
    AI conversations have a universal fingerprint regardless of
    whether they're OpenAI, Qwen, Ernie, or something that
    doesn't exist yet.
    """

    # Structural signals (JSON body shape)
    # Fields that appear in AI requests across ALL providers globally
    REQUEST_FINGERPRINT_FIELDS = {
        # Primary signals (high confidence)
        "messages": 8,  # Universal: OpenAI, Anthropic, Qwen, Moonshot, DeepSeek, Zhipu...
        "max_tokens": 7,  # Nearly universal
        "temperature": 7,  # Nearly universal
        "top_p": 7,  # Nearly universal
        "stream": 5,  # Common
        "model": 4,  # Very common but also used by non-AI APIs
        # Secondary signals
        "frequency_penalty": 8,
        "presence_penalty": 8,
        "top_k": 6,
        "stop": 4,
        "system": 5,  # Anthropic style
        "prompt": 4,  # Completion style (also Ernie, some Qwen endpoints)
        # Chinese provider specific but still structural
        "enable_search": 6,  # Kimi/Moonshot
        "ref_content": 5,  # Kimi
        "penalty_score": 7,  # Ernie
        "disable_search": 6,  # Ernie
        "enable_citation": 6,  # Ernie
    }

    # Fields in AI responses across all providers
    RESPONSE_FINGERPRINT_FIELDS = {
        "choices": 8,
        "usage": 7,
        "prompt_tokens": 9,
        "completion_tokens": 10,  # Almost uniquely AI
        "total_tokens": 9,
        "finish_reason": 8,
        "delta": 6,  # Streaming
        "message": 3,  # Too common alone
        "content": 2,  # Too common alone
        "role": 5,
        "assistant": 6,  # Role value
        "result": 2,  # Ernie uses this for response text
        "is_truncated": 5,  # Ernie
        "need_clear_history": 7,  # Ernie
        "ban_round": 8,  # Ernie
        "sentence_id": 6,  # Ernie streaming
    }

    # URL path patterns that indicate AI endpoints
    URL_PATTERNS = [
        (r"/v\d+/chat/completions", 10),
        (r"/v\d+/completions", 8),
        (r"/v\d+/messages", 8),  # Anthropic
        (r"/chat/completions", 8),
        (r"/api/generate", 6),
        (r"/api/chat", 6),
        (r"/v\d+/chat", 6),
        (r"/rpc/2\.0/ai_custom/v\d+/", 9),  # Ernie
        (r"/api/paas/v\d+/chat/completions", 9),  # Moonshot
        (r"/compatible-mode/v\d+/", 8),  # Qwen compatible
        (r"/api/v\d+/chat/completions", 9),  # Zhipu/GLM
        (r"/text/generate", 7),
        (r"/generate/?$", 5),
        (r"/inference", 5),
        (r"/predict", 4),
        (r"/backend-api/conversation", 8),  # ChatGPT
        (r"/backend-api/lat/r", 8),  # ChatGPT alt
        (r"/api/organizations/.+/chat_conversations/.+/completion", 10),  # Claude
        (r"/api/append_message", 8),  # Claude
        (r"/_/BardChatUi/data/assistant", 8),  # Gemini
        (r"/app/_/ml", 6),  # Gemini
        (r"/api/v0/chat/", 7),  # DeepSeek
        (r"/api/chat/.+/completion", 8),  # Kimi
        (r"/chatglm/backend-api/", 7),  # ChatGLM
    ]

    # Domain patterns — NOT for detection (that's structural)
    # but for LABELING after detection
    KNOWN_DOMAINS = {
        "api.openai.com": "OpenAI",
        "api.anthropic.com": "Anthropic",
        "generativelanguage.googleapis.com": "Google",
        "api.claude.ai": "Anthropic",
        "dashscope.aliyuncs.com": "Qwen/Alibaba",
        "api.moonshot.cn": "Kimi/Moonshot",
        "aip.baidubce.com": "Ernie/Baidu",
        "open.bigmodel.cn": "Zhipu/GLM",
        "api.minimax.chat": "MiniMax",
        "api.deepseek.com": "DeepSeek",
        "api.yi.ai": "01.AI/Yi",
        "api.lingyiwanwu.com": "01.AI/Yi",
        "api.cohere.ai": "Cohere",
        "api.mistral.ai": "Mistral",
        "api.together.ai": "Together",
        "api.groq.com": "Groq",
        "api.perplexity.ai": "Perplexity",
        "api.fireworks.ai": "Fireworks",
        "api.replicate.com": "Replicate",
        "api-inference.huggingface.co": "HuggingFace",
        "api.x.ai": "xAI/Grok",
        "api.sambanova.ai": "SambaNova",
        "api.cerebras.ai": "Cerebras",
    }

    # Domain keywords that SUGGEST ai (weak signal)
    DOMAIN_AI_KEYWORDS = [
        "ai",
        "llm",
        "chat",
        "gpt",
        "model",
        "inference",
        "genai",
        "cognitive",
        "ml",
        "deeplearn",
        "neural",
    ]

    CONFIDENCE_THRESHOLD = 18  # Minimum score to classify as AI

    def __init__(self):
        self._compiled_url_patterns = [
            (re.compile(p, re.IGNORECASE), s) for p, s in self.URL_PATTERNS
        ]

    # MAIN CLASSIFICATION ENTRY POINT

    def classify_request(
        self, url: str, host: str, method: str, headers: dict, body: bytes
    ) -> ClassificationResult:
        """Classify an HTTP request as AI or not-AI."""

        signals = []
        score = 0

        # Signal 1: HTTP Method
        if method != "POST":
            return ClassificationResult(
                is_ai=False,
                confidence=0,
                provider_hint="",
                direction="request",
                extracted_text="",
                model_hint="",
                is_streaming=False,
                signals=["not POST"],
            )

        # Signal 2: Known domain (fast path)
        provider_hint = ""
        for domain, provider in self.KNOWN_DOMAINS.items():
            if domain in host:
                score += 15
                provider_hint = provider
                signals.append(f"known_domain:{provider}(+15)")
                break

        # Signal 3: Domain keyword heuristic
        if not provider_hint:
            host_lower = host.lower()
            for kw in self.DOMAIN_AI_KEYWORDS:
                if kw in host_lower:
                    score += 3
                    signals.append(f"domain_keyword:{kw}(+3)")
                    break

        # Signal 4: URL path pattern
        for pattern, pattern_score in self._compiled_url_patterns:
            if pattern.search(url):
                score += pattern_score
                signals.append(f"url_pattern:{pattern.pattern}(+{pattern_score})")
                break

        # Signal 5: Headers
        content_type = headers.get("content-type", "")
        if "application/json" in content_type:
            score += 2
            signals.append("json_content_type(+2)")

        accept = headers.get("accept", "")
        if "text/event-stream" in accept:
            score += 4
            signals.append("sse_accept(+4)")

        auth = headers.get("authorization", "")
        if auth.startswith("Bearer ") and len(auth) > 20:
            score += 3
            signals.append("bearer_auth(+3)")

        if "cookie" in headers and any(
            k in headers["cookie"].lower() for k in ["session", "token", "auth", "jwt"]
        ):
            score += 2
            signals.append("cookie_auth(+2)")

        if "x-api-key" in headers:
            score += 3
            signals.append("x-api-key_header(+3)")

        # Signal 6: Body structure analysis
        body_text, body_json = self._parse_body(body)
        is_streaming = False
        model_hint = ""
        extracted_text = ""

        if body_json and isinstance(body_json, dict):
            # Check for AI fingerprint fields
            for field_name, field_score in self.REQUEST_FINGERPRINT_FIELDS.items():
                if field_name in body_json:
                    score += field_score
                    signals.append(f"req_field:{field_name}(+{field_score})")

            # Deep structure check: messages array with role+content
            if "messages" in body_json and isinstance(body_json["messages"], list):
                msgs = body_json["messages"]
                if len(msgs) > 0:
                    first = msgs[0] if isinstance(msgs[0], dict) else {}
                    if "role" in first and "content" in first:
                        score += 10
                        signals.append("messages_with_role_content(+10)")
                        # Extract conversation text
                        extracted_text = self._extract_messages_text(msgs)

            # Extract prompt-style text
            elif "prompt" in body_json:
                extracted_text = str(body_json["prompt"])
            elif "query" in body_json:
                extracted_text = str(body_json["query"])
            elif "input" in body_json:
                if isinstance(body_json["input"], str):
                    extracted_text = body_json["input"]

            # Model detection
            if "model" in body_json:
                model_hint = str(body_json["model"])
                # Model name heuristics
                model_lower = model_hint.lower()
                ai_model_keywords = [
                    "gpt",
                    "claude",
                    "gemini",
                    "qwen",
                    "ernie",
                    "moonshot",
                    "glm",
                    "deepseek",
                    "yi-",
                    "llama",
                    "mistral",
                    "mixtral",
                    "command",
                    "embed",
                    "turbo",
                    "mini",
                    "preview",
                    "sonar",
                    "chatglm",
                    "abab",
                    "spark",
                    "hunyuan",
                ]
                for mk in ai_model_keywords:
                    if mk in model_lower:
                        score += 5
                        signals.append(f"model_keyword:{mk}(+5)")
                        break

            # Stream detection
            if body_json.get("stream") is True:
                is_streaming = True

        # Final classification
        confidence = min(score / 50.0, 1.0)  # Normalize to 0-1
        is_ai = score >= self.CONFIDENCE_THRESHOLD

        return ClassificationResult(
            is_ai=is_ai,
            confidence=confidence,
            provider_hint=provider_hint,
            direction="request",
            extracted_text=extracted_text,
            model_hint=model_hint,
            is_streaming=is_streaming,
            signals=signals,
            is_complete=True,
        )

    def classify_response(
        self, status_code: int, headers: dict, body: bytes, request_was_ai: bool
    ) -> ClassificationResult:
        """Classify an HTTP response. Much simpler if request was already classified."""

        signals = []
        score = 0

        if request_was_ai:
            score += 15
            signals.append("request_was_ai(+15)")

        content_type = headers.get("content-type", "")
        is_streaming = "text/event-stream" in content_type

        if is_streaming:
            score += 5
            signals.append("sse_response(+5)")

        body_text, body_json = self._parse_body(body)
        extracted_text = ""
        model_hint = ""
        is_complete = True

        if is_streaming:
            extracted_text = self._extract_sse_text(body_text)
            score += 5  # SSE with prior AI request is very likely AI
            signals.append("sse_content(+5)")

            # Detect incomplete SSE stream - should end with "[DONE]"
            if body_text:
                stripped = body_text.strip()
                if stripped and not stripped.endswith("[DONE]") and "data: " in stripped:
                    is_complete = False
                    signals.append("incomplete_sse(-)")
        elif body_json and isinstance(body_json, dict):
            for field_name, field_score in self.RESPONSE_FINGERPRINT_FIELDS.items():
                if self._deep_has_key(body_json, field_name):
                    score += field_score
                    signals.append(f"resp_field:{field_name}(+{field_score})")

            extracted_text = self._extract_response_text(body_json)
            model_hint = self._extract_response_model(body_json)

        confidence = min(score / 40.0, 1.0)
        is_ai = score >= 12 if request_was_ai else score >= self.CONFIDENCE_THRESHOLD

        return ClassificationResult(
            is_ai=is_ai,
            confidence=confidence,
            provider_hint="",
            direction="response",
            extracted_text=extracted_text,
            model_hint=model_hint,
            is_streaming=is_streaming,
            signals=signals,
            is_complete=is_complete,
        )

    # TEXT EXTRACTION (universal across providers)

    def _extract_messages_text(self, messages: list) -> str:
        """Extract readable text from a messages array (universal format)."""
        parts = []
        for msg in messages:
            if isinstance(msg, dict):
                role = msg.get("role", "unknown")
                content = msg.get("content", "")
                if isinstance(content, list):
                    # Multimodal - extract text parts only
                    text_parts = []
                    for part in content:
                        if isinstance(part, dict) and part.get("type") == "text":
                            text_parts.append(part.get("text", ""))
                    content = "\n".join(text_parts)
                parts.append(f"[{role}]: {content}")
        return "\n".join(parts)

    def _extract_response_text(self, data: dict) -> str:
        """Extract AI response text from various response formats."""
        # OpenAI / most providers format
        choices = data.get("choices", [])
        if choices and isinstance(choices, list):
            first = choices[0]
            if isinstance(first, dict):
                msg = first.get("message", {})
                if isinstance(msg, dict):
                    return msg.get("content", "")
                # Some providers put text directly
                return first.get("text", "")

        # Anthropic format
        content = data.get("content", [])
        if isinstance(content, list):
            texts = []
            for block in content:
                if isinstance(block, dict) and block.get("type") == "text":
                    texts.append(block.get("text", ""))
            if texts:
                return "\n".join(texts)

        # Ernie format
        if "result" in data and isinstance(data["result"], str):
            return data["result"]

        # Generic: look for longest string value
        return self._find_longest_string(data)

    def _extract_sse_text(self, raw: str) -> str:
        """Reconstruct full text from SSE stream."""
        full_text = []
        for line in raw.split("\n"):
            if line.startswith("data: "):
                data_str = line[6:].strip()
                if data_str == "[DONE]":
                    continue
                try:
                    data = json.loads(data_str)
                    # OpenAI streaming format
                    choices = data.get("choices", [])
                    if choices:
                        delta = choices[0].get("delta", {})
                        content = delta.get("content", "")
                        if content:
                            full_text.append(content)
                    # Ernie streaming
                    elif "result" in data:
                        full_text.append(data["result"])
                    # Anthropic streaming
                    elif data.get("type") == "content_block_delta":
                        delta = data.get("delta", {})
                        full_text.append(delta.get("text", ""))
                except json.JSONDecodeError:
                    continue
        return "".join(full_text)

    def _extract_response_model(self, data: dict) -> str:
        return data.get("model", "") or data.get("model_id", "")

    def _find_longest_string(self, obj, depth=0) -> str:
        """Recursively find the longest string in a JSON structure."""
        if depth > 5:
            return ""
        if isinstance(obj, str):
            return obj
        if isinstance(obj, dict):
            longest = ""
            for v in obj.values():
                candidate = self._find_longest_string(v, depth + 1)
                if len(candidate) > len(longest):
                    longest = candidate
            return longest
        if isinstance(obj, list):
            longest = ""
            for item in obj[:10]:  # Limit
                candidate = self._find_longest_string(item, depth + 1)
                if len(candidate) > len(longest):
                    longest = candidate
            return longest
        return ""

    def _deep_has_key(self, obj, key, depth=0) -> bool:
        if depth > 4:
            return False
        if isinstance(obj, dict):
            if key in obj:
                return True
            return any(self._deep_has_key(v, key, depth + 1) for v in obj.values())
        if isinstance(obj, list):
            return any(self._deep_has_key(item, key, depth + 1) for item in obj[:5])
        return False

    def _parse_body(self, body: bytes):
        """Safely parse body as text and JSON."""
        try:
            text = body.decode("utf-8", errors="replace")
        except Exception:
            return "", None
        try:
            return text, json.loads(text)
        except (json.JSONDecodeError, ValueError):
            return text, None

    @classmethod
    def load_providers_from_litellm(cls, force_refresh: bool = False) -> int:
        """
        Load provider domains from LiteLLM sync module.

        Args:
            force_refresh: Force refresh from LiteLLM API

        Returns:
            Number of new domains added

        Usage:
            classifier = AITrafficClassifier()
            count = classifier.load_providers_from_litellm()
            print(f"Added {count} new providers")
        """
        try:
            from aitk.providers.litellm_sync import LiteLLMProviderSync

            sync = LiteLLMProviderSync()
            return sync.update_classifier_domains(force_refresh=force_refresh)

        except ImportError:
            # LiteLLM sync module not available
            return 0
        except Exception as e:
            import logging
            logger = logging.getLogger("aitk.classifier")
            logger.warning(f"Failed to load providers from LiteLLM: {e}")
            return 0

    @classmethod
    def get_provider_count(cls) -> int:
        """Get number of known provider domains."""
        return len(cls.KNOWN_DOMAINS)
