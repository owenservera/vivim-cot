"""
AITK Mock AI Server

Simulates AI API responses for testing capture without using real API keys.
Runs a local HTTP server that mimics OpenAI, Anthropic, and other AI APIs.

Usage:
    py -m src.aitk.mock_server           # Start mock server on port 9999
    py -m src.aitk.mock_server --port 8888  # Custom port
"""

import json
import sys
import threading
import time
from datetime import datetime
from http.server import BaseHTTPRequestHandler, HTTPServer
from pathlib import Path

# Add src to path
src_path = Path(__file__).parent.parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))


#
# Mock Responses
#

MOCK_RESPONSES = {
    "openai": {
        "id": "chatcmpl-mock123",
        "object": "chat.completion",
        "created": int(time.time()),
        "model": "gpt-4-mock",
        "choices": [
            {
                "index": 0,
                "message": {
                    "role": "assistant",
                    "content": "This is a MOCK AI response for testing AITK capture. No real API was called."
                },
                "finish_reason": "stop"
            }
        ],
        "usage": {
            "prompt_tokens": 10,
            "completion_tokens": 20,
            "total_tokens": 30
        }
    },
    "anthropic": {
        "id": "msg_mock123",
        "type": "message",
        "role": "assistant",
        "content": [{"type": "text", "text": "This is a MOCK Claude response for testing AITK capture."}],
        "model": "claude-3-mock",
        "stop_reason": "end_turn",
        "usage": {
            "input_tokens": 10,
            "output_tokens": 15
        }
    },
    "generic": {
        "result": "This is a MOCK generic AI response for testing AITK capture.",
        "model": "mock-model-v1",
        "usage": {"tokens": 25}
    }
}


#
# Request Handler
#

class MockAIHandler(BaseHTTPRequestHandler):
    """HTTP handler that simulates AI API responses."""

    # Track all requests for debugging
    request_log: list[dict] = []

    def log_message(self, format, *args):
        """Override to add timestamp."""
        timestamp = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
        print(f"  [{timestamp}] MockAI: {args[0]}")

    def do_POST(self):
        """Handle POST requests (AI API calls)."""
        content_length = int(self.headers.get('Content-Length', 0))
        body = self.rfile.read(content_length) if content_length > 0 else b''

        # Log the request
        request_info = {
            "timestamp": datetime.now().isoformat(),
            "path": self.path,
            "host": self.headers.get('Host', 'unknown'),
            "method": "POST",
            "headers": dict(self.headers),
            "body": body.decode('utf-8', errors='replace')[:500],
        }
        self.request_log.append(request_info)

        # Determine response type based on path
        response = self._get_response_for_path(self.path)

        # Send response
        self.send_response(200)
        self.send_header('Content-Type', 'application/json')
        self.send_header('X-Mock-Server', 'AITK-Test')
        self.end_headers()
        self.wfile.write(json.dumps(response, indent=2).encode('utf-8'))

        print(f"  [OK] Mock response sent ({len(response)} bytes)")

    def do_GET(self):
        """Handle GET requests (health check, etc.)."""
        if self.path == '/health':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps({
                "status": "healthy",
                "requests_received": len(self.request_log),
                "timestamp": datetime.now().isoformat()
            }).encode('utf-8'))
        elif self.path == '/logs':
            self.send_response(200)
            self.send_header('Content-Type', 'application/json')
            self.end_headers()
            self.wfile.write(json.dumps(self.request_log, indent=2).encode('utf-8'))
        else:
            self.send_response(404)
            self.end_headers()

    def _get_response_for_path(self, path: str) -> dict:
        """Select appropriate mock response based on path."""
        path_lower = path.lower()

        if 'anthropic' in path_lower or 'claude' in path_lower:
            return MOCK_RESPONSES['anthropic']
        elif 'ernie' in path_lower or 'baidu' in path_lower:
            return {"result": "Mock Ernie response", "status": "success"}
        elif 'qwen' in path_lower or 'dashscope' in path_lower:
            return {"output": {"text": "Mock Qwen response"}, "request_id": "mock-123"}
        elif 'deepseek' in path_lower:
            return {"choices": [{"message": {"content": "Mock DeepSeek response"}}], "id": "mock-ds"}
        else:
            # Default to OpenAI format (most common)
            return MOCK_RESPONSES['openai']


#
# Server Management
#

class MockServer:
    """Manages the mock AI server."""

    def __init__(self, port: int = 9999, host: str = '127.0.0.1'):
        self.port = port
        self.host = host
        self.server: HTTPServer = None
        self.thread: threading.Thread = None
        self.running = False

    def start(self):
        """Start the mock server in background thread."""
        try:
            self.server = HTTPServer((self.host, self.port), MockAIHandler)
            self.running = True

            self.thread = threading.Thread(target=self._serve, daemon=True)
            self.thread.start()

            print(f"\n{'='*60}")
            print("  [Theme] MOCK AI SERVER STARTED")
            print(f"{'='*60}")
            print(f"  URL: http://{self.host}:{self.port}")
            print("  Endpoints:")
            print("    POST /v1/chat/completions  → OpenAI-style response")
            print("    POST /v1/messages          → Anthropic-style response")
            print("    POST /*                    → Generic AI response")
            print("    GET  /health               → Health check")
            print("    GET  /logs                 → Request logs")
            print("\n  Use this in your tests:")
            print(f"    export OPENAI_BASE_URL=http://{self.host}:{self.port}/v1")
            print("    export OPENAI_API_KEY=mock-key-not-needed")
            print(f"{'='*60}\n")

            return True

        except OSError as e:
            if "address already in use" in str(e).lower():
                print(f"\n[Error] Port {self.port} is already in use")
                print(f"   Try: py -m src.aitk.mock_server --port {self.port + 1}\n")
            else:
                print(f"\n[Error] Failed to start server: {e}\n")
            return False

    def _serve(self):
        """Serve requests (runs in background thread)."""
        while self.running:
            self.server.handle_request()

    def stop(self):
        """Stop the server."""
        self.running = False
        if self.server:
            self.server.shutdown()
            self.server = None
        if self.thread:
            self.thread.join(timeout=5)
        print("\n[OK] Mock server stopped\n")

    def get_request_count(self) -> int:
        """Get number of requests received."""
        return len(MockAIHandler.request_log)

    def get_logs(self) -> list:
        """Get request logs."""
        return MockAIHandler.request_log.copy()


#
# Test Client
#

def send_test_requests(host: str, port: int):
    """Send test AI requests to verify capture."""
    import urllib.request

    base_url = f"http://{host}:{port}"
    test_cases = [
        {
            "name": "OpenAI-style",
            "url": f"{base_url}/v1/chat/completions",
            "body": {
                "model": "gpt-4",
                "messages": [{"role": "user", "content": "Hello from AITK test!"}]
            }
        },
        {
            "name": "Anthropic-style",
            "url": f"{base_url}/v1/messages",
            "body": {
                "model": "claude-3",
                "messages": [{"role": "user", "content": "Test Claude"}]
            }
        },
        {
            "name": "Generic AI",
            "url": f"{base_url}/api/generate",
            "body": {
                "prompt": "Test prompt",
                "max_tokens": 100
            }
        },
    ]

    print("\n[Upload] Sending test requests...\n")

    for test in test_cases:
        print(f"  → {test['name']}")
        try:
            data = json.dumps(test['body']).encode('utf-8')
            req = urllib.request.Request(
                test['url'],
                data=data,
                headers={"Content-Type": "application/json"}
            )
            resp = urllib.request.urlopen(req, timeout=5)
            result = json.loads(resp.read().decode())
            print(f"    [OK] Response received ({len(json.dumps(result))} bytes)")
        except Exception as e:
            print(f"    [Error] Failed: {e}")
        time.sleep(0.5)

    print()


#
# Main Entry Point
#

def main():
    import argparse

    parser = argparse.ArgumentParser(description="AITK Mock AI Server")
    parser.add_argument(
        "--port",
        type=int,
        default=9999,
        help="Port to listen on (default: 9999)"
    )
    parser.add_argument(
        "--host",
        type=str,
        default="127.0.0.1",
        help="Host to bind to (default: 127.0.0.1)"
    )
    parser.add_argument(
        "--test",
        action="store_true",
        help="Send test requests and exit"
    )
    args = parser.parse_args()

    server = MockServer(port=args.port, host=args.host)

    if args.test:
        # Just send test requests (server must already be running)
        send_test_requests(args.host, args.port)
        return

    # Start server
    if not server.start():
        sys.exit(1)

    # Keep running
    try:
        print("Press Ctrl+C to stop...\n")
        while server.running:
            time.sleep(1)
    except KeyboardInterrupt:
        pass
    finally:
        server.stop()


if __name__ == "__main__":
    main()
