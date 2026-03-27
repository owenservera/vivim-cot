"""
AITK Capture - Traffic interception
MVP: mitmproxy-based capture for Windows proxy mode
"""

import asyncio
import logging
import sys
import threading
import time
from datetime import datetime, timezone
from pathlib import Path

src_path = Path(__file__).parent.parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

logger = logging.getLogger("aitk.capture")
logger.setLevel(logging.DEBUG)

_log_file = Path(__file__).resolve().parent.parent.parent / "aitk_capture.log"
try:
    file_handler = logging.FileHandler(_log_file, mode="a", encoding="utf-8")
    file_handler.setLevel(logging.DEBUG)
    file_handler.setFormatter(logging.Formatter("%(asctime)s %(levelname)s %(name)s: %(message)s"))
    logger.addHandler(file_handler)
    logger.info("=" * 50)
    logger.info("AITK Capture addon starting...")
    logger.info(f"Log file: {_log_file}")
except Exception as e:
    import traceback

    print(f"[AITK] Failed to setup logging: {e}")
    traceback.print_exc()

try:
    import mitmproxy.http
    from mitmproxy import ctx

    MITMPROXY_AVAILABLE = True
    logger.info("mitmproxy imports successful")
except ImportError as e:
    MITMPROXY_AVAILABLE = False
    logger.error(f"mitmproxy not available: {e}")

try:
    from aitk.classifier import AITrafficClassifier, ClassificationResult
    from aitk.classifier_webui import WebUIClassifier
    from aitk.vault import Vault

    try:
        from aitk.events import get_event_bus, TrafficEvent

        EVENT_BUS_AVAILABLE = True
        logger.info("Event bus available for real-time events")
    except ImportError:
        EVENT_BUS_AVAILABLE = False
        logger.warning("Event bus not available, real-time events disabled")

    logger.info("AITK imports successful")
except ImportError as e:
    logger.error(f"AITK import failed: {e}")
    import traceback

    logger.error(traceback.format_exc())
    raise


class UniversalAICapture:
    def __init__(self):
        self.classifier = AITrafficClassifier()
        self.webui_classifier = WebUIClassifier()
        self.vault = Vault()
        self._lock = threading.Lock()
        self._pending = {}
        logger.info("Universal AI Capture active - all providers and web UIs covered")

    def tls_clienthello(self, data):
        if not MITMPROXY_AVAILABLE:
            return

        host = data.client_hello.sni
        if not host:
            return

        api_domains = self.classifier.KNOWN_DOMAINS.keys()

        web_domain_keywords = set()
        for pattern in getattr(self.webui_classifier, "WEB_UI_PATTERNS", []):
            web_domain_keywords.update(pattern.get("hosts", []))

        host_lower = host.lower()
        is_known = any(d.lower() in host_lower for d in api_domains)

        if not is_known:
            is_known = any(kw in host_lower for kw in web_domain_keywords)

        if not is_known:
            data.ignore_connection = True
            logger.debug(f"[TLS] Bypassing non-AI domain: {host}")
        else:
            logger.debug(f"[TLS] Intercepting AI domain: {host}")

    def websocket_message(self, flow):
        if not MITMPROXY_AVAILABLE or not flow.websocket.messages:
            return

        msg = flow.websocket.messages[-1]

        if msg.is_text and len(msg.content) > 10:
            text = msg.content
            logger.info(f"WebSocket {flow.request.host}: {text[:80]}...")

            is_from_client = msg.from_client
            prompt_text = text if is_from_client else ""
            response_text = "" if is_from_client else text

            provider = self.classifier.KNOWN_DOMAINS.get(flow.request.host, "WebSocket-AI")

            self.vault.store_conversation(
                request_host=flow.request.host,
                request_url=flow.request.path + " [WebSocket]",
                request_method="WSS",
                request_headers=dict(flow.request.headers),
                request_body=b"",
                response_status=101,
                response_headers=dict(flow.response.headers),
                response_body=b"",
                prompt_text=prompt_text,
                response_text=response_text,
                provider=provider,
                model="WSS-Stream",
                confidence=0.8,
                signals=["websocket_frame"],
                is_streaming=True,
            )

    def request(self, flow):
        if not MITMPROXY_AVAILABLE:
            return

        if flow.request.method != "POST":
            return

        ct = flow.request.headers.get("content-type", "")
        if ct and "json" not in ct and "text" not in ct:
            return

        if flow.request.headers.get("X-AITK-Internal") == "true":
            logger.debug("Skipping internal AI backend call")
            return

        flow._aitk_start_time = time.time()

        result = self.classifier.classify_request(
            url=flow.request.path,
            host=flow.request.host,
            method=flow.request.method,
            headers=dict(flow.request.headers),
            body=flow.request.content or b"",
        )

        logger.info(f"Request: {flow.request.method} {flow.request.host}{flow.request.path}")
        logger.info(
            f"  is_ai={result.is_ai}, confidence={result.confidence:.0%}, signals={result.signals[:5]}"
        )
        logger.info(f"  extracted_text length: {len(result.extracted_text)}")

        webui_result = None
        if not result.is_ai:
            webui_result = self.webui_classifier.classify(
                host=flow.request.host,
                path=flow.request.path,
                method=flow.request.method,
                headers=dict(flow.request.headers),
                body=flow.request.content or b"",
            )

        if result.is_ai:
            with self._lock:
                self._pending[flow.id] = result
            provider = result.provider_hint or flow.request.host
            logger.info(
                f"AI REQUEST (API): {provider} | conf={result.confidence:.0%} | model={result.model_hint or '?'}"
            )
        elif webui_result and webui_result.is_ai:
            with self._lock:
                self._pending[flow.id] = webui_result
            logger.info(
                f"AI REQUEST (WebUI): {webui_result.provider} | conf={webui_result.confidence:.0%}"
            )

    def responseheaders(self, flow):
        if not MITMPROXY_AVAILABLE:
            return

        with self._lock:
            req_result = self._pending.get(flow.id)

        if not req_result:
            return

        is_sse = hasattr(
            flow.response, "headers"
        ) and "text/event-stream" in flow.response.headers.get("content-type", "")
        is_webui = hasattr(req_result, "provider") and "-Web" in getattr(req_result, "provider", "")
        should_stream = is_sse or (not is_webui)

        if should_stream:
            flow._aitk_captured_chunks = []

            def capture_stream(chunks):
                for chunk in chunks:
                    flow._aitk_captured_chunks.append(chunk)
                    yield chunk

            flow.response.stream = capture_stream
            logger.debug(f"Streaming enabled for {flow.request.host} to preserve UX.")

    def response(self, flow):
        if not MITMPROXY_AVAILABLE:
            return

        with self._lock:
            req_result = self._pending.pop(flow.id, None)

        logger.info(f"Response for flow {flow.id}: req_result={req_result is not None}")

        if req_result is None:
            return

        is_webui = hasattr(req_result, "provider") and "-Web" in req_result.provider

        if is_webui:
            ct = flow.response.headers.get("content-type", "")
            is_streaming = "text/event-stream" in ct
            resp_body = (
                b"".join(getattr(flow, "_aitk_captured_chunks", []))
                if hasattr(flow, "_aitk_captured_chunks")
                else (flow.response.content or b"")
            )
            response_text = self.webui_classifier.classify_response(
                host=flow.request.host,
                headers=dict(flow.response.headers),
                body=resp_body,
                is_streaming=is_streaming,
            )
            provider = req_result.provider
            model = None
            confidence = req_result.confidence
            signals = req_result.signals
        else:
            resp_body = (
                b"".join(getattr(flow, "_aitk_captured_chunks", []))
                if hasattr(flow, "_aitk_captured_chunks")
                else (flow.response.content or b"")
            )
            resp_result = self.classifier.classify_response(
                status_code=flow.response.status_code,
                headers=dict(flow.response.headers),
                body=resp_body,
                request_was_ai=True,
            )
            response_text = resp_result.extracted_text
            provider = (
                req_result.provider_hint
                or self.classifier.KNOWN_DOMAINS.get(flow.request.host, "")
                or flow.request.host
            )
            model = req_result.model_hint or resp_result.model_hint
            confidence = max(req_result.confidence, resp_result.confidence)
            signals = req_result.signals + resp_result.signals

        conv_id = self.vault.store_conversation(
            request_host=flow.request.host,
            request_url=flow.request.path,
            request_method=flow.request.method,
            request_headers=dict(flow.request.headers),
            request_body=flow.request.content or b"",
            response_status=flow.response.status_code,
            response_headers=dict(flow.response.headers),
            response_body=b"".join(getattr(flow, "_aitk_captured_chunks", []))
            if hasattr(flow, "_aitk_captured_chunks")
            else (flow.response.content or b""),
            prompt_text=req_result.extracted_text if not is_webui else req_result.prompt_text,
            response_text=response_text,
            provider=provider,
            model=model,
            confidence=confidence,
            signals=signals,
            is_streaming=req_result.is_streaming if not is_webui else False,
        )

        resp_preview = response_text[:80].replace("\n", " ")
        logger.info(f"Stored: {provider} | Response: {resp_preview}...")

        if EVENT_BUS_AVAILABLE:
            try:
                start_time = getattr(flow, "_aitk_start_time", time.time())
                duration_ms = int((time.time() - start_time) * 1000)

                event = TrafficEvent(
                    id=conv_id,
                    timestamp=datetime.now(timezone.utc).isoformat(),
                    request_host=flow.request.host,
                    request_method=flow.request.method,
                    request_path=flow.request.path,
                    request_size=len(flow.request.content or b""),
                    response_size=len(response_text),
                    duration_ms=duration_ms,
                    provider=provider,
                    provider_confidence=confidence,
                    model=model or "",
                    confidence=confidence,
                    is_ai_traffic=True,
                    is_streaming=req_result.is_streaming if not is_webui else False,
                    signals=signals,
                )
                event_bus = get_event_bus()
                loop = asyncio.get_event_loop()
                if loop.is_running():
                    asyncio.create_task(event_bus.emit(event))
                else:
                    loop.run_until_complete(event_bus.emit(event))
            except Exception as e:
                logger.warning(f"Failed to emit traffic event: {e}")


addons = [UniversalAICapture()]
