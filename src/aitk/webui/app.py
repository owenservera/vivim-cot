"""
AITK Web UI - Control Panel for AI Traffic Capture

A modern web interface for monitoring and controlling AITK.

Usage:
    py -m src.aitk.webui.app
"""

import sys
from pathlib import Path

# Ensure src is in path
src_path = Path(__file__).parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

import logging
import os
import asyncio
import subprocess
import threading
import time
import webbrowser

import uvicorn
from fastapi import FastAPI, HTTPException, WebSocket, WebSocketDisconnect
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import HTMLResponse

from aitk import Vault, settings
from aitk.cert_manager import CertificateManager
from aitk.classifier import AITrafficClassifier
from aitk.providers.litellm_sync import LiteLLMProviderSync

# Configure logging
logging.basicConfig(level=logging.INFO)
logger = logging.getLogger("aitk.webui")

# Create FastAPI app
app = FastAPI(
    title="AITK Control Panel",
    description="AI Traffic Data Sovereignty Toolkit - Web Interface",
    version="2.0.0",
)

# Add CORS middleware
app.add_middleware(
    CORSMiddleware,
    allow_origins=["*"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


# Global state
class CaptureState:
    def __init__(self):
        self.is_running = False
        self.proxy_pid: int | None = None
        self.start_time: float | None = None
        self.process: subprocess.Popen | None = None
        self.watchdog_thread: threading.Thread | None = None
        self.watchdog_stop_event = threading.Event()


state = CaptureState()


def _watchdog_loop():
    """Background thread that monitors mitmdump process."""
    while not state.watchdog_stop_event.is_set():
        if state.is_running and state.process:
            # Check if process is still running
            if state.process.poll() is not None:
                # Process has exited
                logger.warning(
                    f"mitmdump process exited unexpectedly (code: {state.process.returncode})"
                )
                state.is_running = False
                state.proxy_pid = None
                # Restore system proxy
                _set_system_proxy(False)
                break
        state.watchdog_stop_event.wait(2.0)  # Check every 2 seconds


#
# API Endpoints
#


@app.get("/api/status")
def get_status():
    """Get current capture status."""
    import socket

    # Check if proxy port is listening
    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    result = sock.connect_ex((settings.capture.proxy_host, settings.capture.proxy_port))
    sock.close()

    is_listening = result == 0

    # Get vault stats
    vault = Vault()
    stats = vault.stats()

    # Check certificate
    cert_mgr = CertificateManager()
    cert_installed = cert_mgr.is_installed()

    return {
        "capture_running": is_listening,
        "proxy_host": settings.capture.proxy_host,
        "proxy_port": settings.capture.proxy_port,
        "vault_path": str(vault.db_path),
        "stats": stats,
        "provider_count": AITrafficClassifier.get_provider_count(),
        "certificate_installed": cert_installed,
        "certificate_warning": not cert_installed,
    }


@app.get("/api/certificates/check")
def check_certificates():
    """Check certificate installation status."""
    cert_mgr = CertificateManager()
    installed = cert_mgr.is_installed()
    pem_hash = cert_mgr.get_current_cert_hash()
    store_hash = cert_mgr.get_installed_cert_hash()

    # Check if hashes match
    hashes_match = False
    if pem_hash and store_hash:
        h1 = pem_hash.lower().replace(":", "").replace(" ", "")
        h2 = store_hash.lower().replace(":", "").replace(" ", "")
        hashes_match = h1 == h2

    return {
        "installed": installed,
        "pem_exists": cert_mgr.cert_pem.exists(),
        "cer_exists": cert_mgr.cert_cer.exists(),
        "pem_hash": pem_hash,
        "store_hash": store_hash,
        "hashes_match": hashes_match,
        "message": "Certificate installed and verified"
        if installed and hashes_match
        else (
            "Certificate installed but hash mismatch"
            if installed
            else "Certificate needs installation"
        ),
    }


@app.post("/api/certificates/install")
def install_certificates():
    """Install certificates automatically with elevation."""
    from aitk.cert_manager import CertificateManager

    cert_mgr = CertificateManager()

    # Ensure certificates exist
    if not cert_mgr.ensure_exists():
        return {"success": False, "message": "Failed to generate certificates"}

    # Install with elevation
    success, message = cert_mgr.install_with_elevation()

    return {
        "success": success,
        "message": message,
        "requires_browser_restart": success,
    }


@app.post("/api/certificates/reset")
def reset_certificates():
    """
    Complete certificate reset - removes ALL mitmproxy certificates
    and regenerates fresh ones. User can then reinstall from scratch.
    """

    from aitk.cert_manager import CertificateManager

    logger.info("Starting complete certificate reset...")

    try:
        cert_mgr = CertificateManager()

        # Step 1: Remove from all Windows stores
        stores_to_clean = [
            ("Root", "LocalMachine"),
            ("CA", "LocalMachine"),
            ("Root", "CurrentUser"),
            ("CA", "CurrentUser"),
        ]

        removed_count = 0
        for store_name, location in stores_to_clean:
            try:
                if location == "LocalMachine":
                    subprocess.run(
                        ["certutil", "-delstore", store_name, "mitmproxy"],
                        capture_output=True,
                        timeout=10,
                    )
                else:
                    subprocess.run(
                        ["certutil", "-delstore", "-user", store_name, "mitmproxy"],
                        capture_output=True,
                        timeout=10,
                    )
                removed_count += 1
                logger.info(f"Removed from {store_name}\\{location}")
            except Exception as e:
                logger.warning(f"Could not remove from {store_name}\\{location}: {e}")

        # Step 2: Delete certificate files
        deleted_files = []
        cert_files = [
            cert_mgr.cert_pem,
            cert_mgr.cert_cer,
            cert_mgr.cert_p12,
            cert_mgr.ca_key,
        ]

        for cert_file in cert_files:
            if cert_file.exists():
                try:
                    cert_file.unlink()
                    deleted_files.append(cert_file.name)
                    logger.info(f"Deleted: {cert_file}")
                except Exception as e:
                    logger.warning(f"Could not delete {cert_file}: {e}")

        # Step 3: Generate fresh certificates
        logger.info("Generating fresh certificates...")
        cert_mgr.ensure_exists()

        # Verify new certificates were generated
        new_certs_exist = cert_mgr.cert_pem.exists() or cert_mgr.ca_key.exists()

        return {
            "success": True,
            "message": "Certificate reset complete. Please install new certificates.",
            "stores_cleaned": removed_count,
            "files_deleted": deleted_files,
            "new_certs_generated": new_certs_exist,
            "next_step": "install",
        }

    except Exception as e:
        logger.error(f"Certificate reset failed: {e}")
        return {
            "success": False,
            "message": f"Reset failed: {str(e)}",
            "next_step": "manual",
        }


@app.post("/api/certificates/uninstall")
def uninstall_certificates():
    """Remove certificates from all Windows stores (keeps files)."""
    from aitk.cert_manager import CertificateManager

    logger.info("Uninstalling certificates from all stores...")

    try:
        CertificateManager()

        # Remove from all stores
        stores_cleaned = []

        # Try different removal methods
        for store in ["Root", "CA"]:
            result = subprocess.run(
                ["certutil", "-delstore", store, "mitmproxy"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                stores_cleaned.append(f"{store}\\LocalMachine")

            result = subprocess.run(
                ["certutil", "-delstore", "-user", store, "mitmproxy"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            if result.returncode == 0:
                stores_cleaned.append(f"{store}\\CurrentUser")

        return {
            "success": True,
            "message": f"Certificate uninstalled from {len(stores_cleaned)} stores",
            "stores_cleaned": stores_cleaned,
            "files_preserved": True,
            "next_step": "install_or_regenerate",
        }

    except Exception as e:
        logger.error(f"Certificate uninstall failed: {e}")
        return {
            "success": False,
            "message": f"Uninstall failed: {str(e)}",
        }


@app.post("/api/start")
def start_capture():
    """Start AI traffic capture."""
    global state

    if state.is_running:
        raise HTTPException(status_code=400, detail="Capture already running")

    try:
        # Start mitmdump
        addon_path = Path(__file__).parent.parent / "capture" / "proxy.py"
        env = {**dict(os.environ), "PYTHONPATH": str(src_path)}

        proc = subprocess.Popen(
            [
                "mitmdump.exe",
                "-s",
                str(addon_path),
                "--set",
                "ssl_insecure=true",
                "-p",
                str(settings.capture.proxy_port),
            ],
            env=env,
            stdout=subprocess.PIPE,
            stderr=subprocess.STDOUT,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0,
        )

        state.process = proc
        state.proxy_pid = proc.pid
        state.is_running = True
        state.start_time = time.time()

        # Start watchdog thread
        state.watchdog_stop_event.clear()
        state.watchdog_thread = threading.Thread(target=_watchdog_loop, daemon=True)
        state.watchdog_thread.start()

        # Set system proxy
        _set_system_proxy(True)

        logger.info(f"Capture started (PID: {proc.pid})")

        return {"status": "started", "pid": proc.pid}

    except Exception as e:
        logger.error(f"Failed to start capture: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/stop")
def stop_capture():
    """Stop AI traffic capture."""
    global state

    if not state.is_running:
        raise HTTPException(status_code=400, detail="Capture not running")

    try:
        # Stop watchdog
        state.watchdog_stop_event.set()
        if state.watchdog_thread:
            state.watchdog_thread.join(timeout=3.0)
            state.watchdog_thread = None

        # Kill mitmdump
        if state.proxy_pid:
            try:
                subprocess.run(
                    ["taskkill", "/F", "/PID", str(state.proxy_pid)],
                    capture_output=True,
                    timeout=5,
                )
            except subprocess.TimeoutExpired:
                logger.warning(f"Timeout killing mitmdump process {state.proxy_pid}")
            except Exception as e:
                logger.warning(f"Error killing mitmdump: {e}")

        # Restore system proxy
        _set_system_proxy(False)

        state.is_running = False
        state.proxy_pid = None
        state.start_time = None
        state.process = None

        logger.info("Capture stopped")

        return {"status": "stopped"}

    except Exception as e:
        logger.error(f"Failed to stop capture: {e}")
        raise HTTPException(status_code=500, detail=str(e))


@app.get("/api/conversations")
def get_conversations(limit: int = 50, offset: int = 0):
    """Get recent conversations."""
    vault = Vault()
    rows = vault.recent(limit + offset)

    # Apply offset
    rows = rows[offset : offset + limit]

    return {
        "total": vault.stats()["total_conversations"],
        "conversations": rows,
        "limit": limit,
        "offset": offset,
    }


@app.get("/api/conversations/{conv_id}")
def get_conversation(conv_id: str):
    """Get full conversation details."""
    vault = Vault()
    conv = vault.get_conversation(conv_id)

    if not conv:
        raise HTTPException(status_code=404, detail="Conversation not found")

    return conv


@app.get("/api/search")
def search_conversations(q: str, limit: int = 50):
    """Search conversations."""
    vault = Vault()
    results = vault.search(q, limit)

    return {
        "query": q,
        "total": len(results),
        "results": results,
    }


@app.get("/api/providers")
def get_providers():
    """Get known AI providers."""
    providers = {}
    for domain, label in AITrafficClassifier.KNOWN_DOMAINS.items():
        if label not in providers:
            providers[label] = []
        providers[label].append(domain)

    return {
        "total_domains": len(AITrafficClassifier.KNOWN_DOMAINS),
        "providers": [
            {"name": name, "domains": domains, "count": len(domains)}
            for name, domains in sorted(providers.items(), key=lambda x: -len(x[1]))
        ],
    }


@app.post("/api/providers/refresh")
def refresh_providers():
    """Refresh provider list from LiteLLM."""
    try:
        sync = LiteLLMProviderSync()
        count = sync.update_classifier_domains(force_refresh=True)

        return {
            "added": count,
            "total": AITrafficClassifier.get_provider_count(),
        }
    except Exception as e:
        raise HTTPException(status_code=500, detail=str(e))


@app.post("/api/kill")
def kill_server():
    import os
    import signal

    logger.info("Kill server requested")

    try:
        pid = os.getpid()

        import platform

        if platform.system() == "Windows":
            os.kill(pid, signal.SIGTERM)
        else:
            os.kill(pid, signal.SIGTERM)

        return {"success": True, "message": "Server stopping..."}
    except Exception as e:
        logger.error(f"Failed to stop server: {e}")
        return {"success": False, "detail": str(e)}


@app.get("/api/stats/by-provider")
def get_stats_by_provider():
    """Get statistics grouped by provider."""
    vault = Vault()
    providers = vault.get_providers_summary()

    return {"providers": providers}


@app.get("/api/stats/by-domain")
def get_stats_by_domain():
    """Get statistics grouped by domain."""
    vault = Vault()
    domains = vault.get_discovered_domains()

    return {"domains": domains}


@app.delete("/api/conversations")
def clear_conversations():
    """Clear all conversations (dangerous!)."""
    vault = Vault()
    vault.conn.execute("DELETE FROM conversations")
    vault.conn.execute("DELETE FROM domains")
    vault.conn.commit()

    return {"status": "cleared"}


#
# NEW: Enhanced System State Endpoints
#


@app.get("/api/state/system")
def get_system_state():
    """
    Get complete system state for debugging and monitoring.
    Returns full snapshot of all system components.
    """
    import socket

    vault = Vault()
    stats = vault.stats()

    proxy_state = _get_proxy_state()
    classifier_state = _get_classifier_state()
    cert_state = _get_certificate_state()
    db_state = _get_database_state(vault)
    sys_resources = _get_system_resources()

    uptime = 0
    if state.is_running and state.start_time:
        uptime = int(time.time() - state.start_time)

    return {
        "capture": {
            "is_running": state.is_running,
            "pid": state.proxy_pid,
            "uptime": uptime,
            "mode": "proxy",
            "start_time": time.strftime("%Y-%m-%dT%H:%M:%SZ", time.gmtime(state.start_time))
            if state.start_time
            else None,
        },
        "proxy": proxy_state,
        "classifier": classifier_state,
        "certificate": cert_state,
        "database": db_state,
        "system": sys_resources,
    }


def _get_proxy_state():
    """Get detailed proxy state."""
    import socket

    sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
    sock.settimeout(1)
    port = settings.capture.proxy_port
    host = settings.capture.proxy_host
    is_listening = sock.connect_ex((host, port)) == 0
    sock.close()

    mitmdump_status = "stopped"
    if state.is_running:
        if state.process and state.process.poll() is None:
            mitmdump_status = "running"
        else:
            mitmdump_status = "crashed"

    vault = Vault()
    vault_stats = vault.stats()
    return {
        "is_listening": is_listening,
        "port": port,
        "host": host,
        "active_connections": 0,
        "total_requests": vault_stats.get("total_conversations", 0),
        "rpm": 0.0,
        "mitmdump_status": mitmdump_status,
        "memory_mb": 0.0,
        "cpu_percent": 0.0,
        "last_error": None,
    }


def _get_classifier_state():
    """Get classifier state."""
    provider_count = AITrafficClassifier.get_provider_count()
    return {
        "is_loaded": provider_count > 0,
        "provider_count": provider_count,
        "last_refresh": None,
        "models_loaded": [],
        "confidence_threshold": 0.5,
        "queue_size": 0,
    }


def _get_certificate_state():
    """Get certificate state."""
    cert_mgr = CertificateManager()
    is_installed = cert_mgr.is_installed()
    pem_hash = cert_mgr.get_current_cert_hash()
    store_hash = cert_mgr.get_installed_cert_hash()
    hashes_match = False
    if pem_hash and store_hash:
        h1 = pem_hash.lower().replace(":", "").replace(" ", "")
        h2 = store_hash.lower().replace(":", "").replace(" ", "")
        hashes_match = h1 == h2

    return {
        "is_installed": is_installed,
        "expires_at": None,
        "hash_match": hashes_match,
        "pem_path": str(cert_mgr.cert_pem) if cert_mgr.cert_pem.exists() else None,
        "store_location": "Root" if is_installed else None,
        "days_until_expiry": None,
    }


def _get_database_state(vault):
    """Get database state."""
    db_path = vault.db_path
    size_mb = 0
    if db_path.exists():
        size_mb = db_path.stat().st_size / (1024 * 1024)

    return {
        "path": str(db_path),
        "size_mb": round(size_mb, 2),
        "conversation_count": vault.stats().get("total_conversations", 0),
        "is_healthy": True,
        "fts_working": True,
    }


def _get_system_resources():
    """Get system resource usage."""
    try:
        import psutil

        process = psutil.Process()
        return {
            "cpu_percent": process.cpu_percent(),
            "memory_percent": process.memory_percent(),
            "disk_usage_mb": 0,
        }
    except ImportError:
        return {
            "cpu_percent": 0.0,
            "memory_percent": 0.0,
            "disk_usage_mb": 0,
        }


@app.get("/api/providers/activity")
def get_providers_activity():
    """Get provider activity statistics."""
    vault = Vault()
    providers = vault.get_providers_summary()

    activity = []
    if isinstance(providers, dict):
        for provider_name, provider_data in providers.items():
            activity.append(
                {
                    "name": provider_name,
                    "domains": provider_data.get("domains", [])
                    if isinstance(provider_data, dict)
                    else [],
                    "requests_total": provider_data.get("count", 0)
                    if isinstance(provider_data, dict)
                    else 0,
                    "requests_last_hour": 0,
                    "requests_per_minute": 0.0,
                    "avg_response_time_ms": 0,
                    "avg_confidence": 0.0,
                    "last_seen": None,
                    "status": "healthy",
                    "models": [],
                    "error_count_1h": 0,
                }
            )
    elif isinstance(providers, list):
        for item in providers:
            name = item.get("provider", "Unknown") if isinstance(item, dict) else str(item)
            activity.append(
                {
                    "name": name,
                    "domains": [],
                    "requests_total": item.get("count", 0) if isinstance(item, dict) else 0,
                    "requests_last_hour": 0,
                    "requests_per_minute": 0.0,
                    "avg_response_time_ms": 0,
                    "avg_confidence": 0.0,
                    "last_seen": None,
                    "status": "healthy",
                    "models": [],
                    "error_count_1h": 0,
                }
            )

    return {"providers": activity}


@app.get("/api/diagnostics/health")
def get_diagnostics_health():
    """Get health check results from diagnostic engine."""
    from aitk.diagnostics import DiagnosticEngine

    engine = DiagnosticEngine()
    results = engine.run_all()

    overall = "healthy"
    critical_count = sum(1 for r in results if r.status == "fail" and r.severity == "critical")
    warn_count = sum(1 for r in results if r.status in ("fail", "warn"))

    if critical_count > 0:
        overall = "critical"
    elif warn_count > 0:
        overall = "degraded"

    return {
        "overall_status": overall,
        "checks": [
            {
                "test_name": r.test_name,
                "status": r.status,
                "message": r.message,
                "severity": r.severity,
                "fix_hint": r.fix_hint,
            }
            for r in results
        ],
    }


@app.post("/api/diagnostics/run")
def run_diagnostics():
    """Run diagnostics and return results."""
    return get_diagnostics_health()


@app.get("/api/debug/traffic/{traffic_id}")
def get_traffic_debug(traffic_id: str):
    """Get full debugging information for a captured traffic."""
    vault = Vault()
    conv = vault.get_conversation(traffic_id)

    if not conv:
        raise HTTPException(status_code=404, detail="Traffic not found")

    return {
        "id": conv.get("id"),
        "timestamp": conv.get("timestamp"),
        "request_host": conv.get("request_host"),
        "request_method": conv.get("request_method"),
        "request_path": conv.get("request_path"),
        "request_headers": conv.get("request_headers"),
        "request_body": conv.get("request_body"),
        "response_status": conv.get("response_status"),
        "response_headers": conv.get("response_headers"),
        "response_text": conv.get("response_text"),
        "provider": conv.get("provider"),
        "model": conv.get("model"),
        "confidence": conv.get("confidence"),
        "is_ai_traffic": conv.get("confidence", 0) > 0.5 if conv.get("confidence") else False,
    }


@app.websocket("/ws/events")
async def websocket_events(websocket: WebSocket):
    """WebSocket for real-time event streaming."""
    await websocket.accept()
    logger.info("WebSocket client connected")

    try:
        from aitk.events import get_event_bus

        event_bus = get_event_bus()
        await event_bus.start()
        event_queue = event_bus.subscribe()

        while True:
            try:
                event_json = await asyncio.wait_for(event_queue.get(), timeout=1.0)
                await websocket.send_text(event_json)
            except asyncio.TimeoutError:
                continue
    except ImportError:
        logger.warning("Event bus not available, sending ping only")
        try:
            while True:
                message = {"event": "ping", "data": {"timestamp": time.time()}}
                await websocket.send_json(message)
                await asyncio.sleep(5)
        except WebSocketDisconnect:
            pass
    except WebSocketDisconnect:
        logger.info("WebSocket client disconnected")
    except Exception as e:
        logger.error(f"WebSocket error: {e}")
    finally:
        try:
            event_bus.unsubscribe(event_queue)
        except Exception:
            pass


#
# Helper Functions
#


def _set_system_proxy(enable: bool):
    """Enable/disable system proxy."""
    import winreg

    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
            0,
            winreg.KEY_SET_VALUE,
        )

        if enable:
            winreg.SetValueEx(
                key,
                "ProxyEnable",
                0,
                winreg.REG_DWORD,
                1,
            )
            winreg.SetValueEx(
                key,
                "ProxyServer",
                0,
                winreg.REG_SZ,
                f"{settings.capture.proxy_host}:{settings.capture.proxy_port}",
            )
        else:
            winreg.SetValueEx(
                key,
                "ProxyEnable",
                0,
                winreg.REG_DWORD,
                0,
            )

        winreg.CloseKey(key)
    except Exception as e:
        logger.warning(f"Failed to set system proxy: {e}")


#
# HTML Frontend
#


@app.get("/", response_class=HTMLResponse)
async def get_frontend():
    """Serve the web interface."""
    from .frontend import FRONTEND_HTML

    return HTMLResponse(FRONTEND_HTML)


#
# Main Entry Point
#

import atexit
import contextlib


@atexit.register
def cleanup_on_exit():
    """Cleanup when server shuts down."""
    global state
    logger.info("Cleaning up on exit...")

    # Stop watchdog
    if state.watchdog_thread:
        state.watchdog_stop_event.set()
        state.watchdog_thread.join(timeout=2.0)

    # Kill mitmdump if running
    if state.is_running and state.proxy_pid:
        with contextlib.suppress(Exception):
            subprocess.run(
                ["taskkill", "/F", "/PID", str(state.proxy_pid)],
                capture_output=True,
                timeout=3,
            )
        _set_system_proxy(False)

    state.is_running = False
    state.proxy_pid = None
    state.process = None


def run_server(host: str = "127.0.0.1", port: int = 8080, open_browser: bool = True):
    """Run the web UI server."""

    def open_url():
        time.sleep(1.5)
        webbrowser.open(f"http://{host}:{port}")

    if open_browser:
        threading.Thread(target=open_url, daemon=True).start()

    print("=" * 60)
    print("  AITK Web Control Panel")
    print("=" * 60)
    print(f"  URL: http://{host}:{port}")
    print("  Press Ctrl+C to stop")
    print("=" * 60)

    uvicorn.run(app, host=host, port=port, log_level="info")


def main():
    import argparse

    parser = argparse.ArgumentParser(description="AITK Web Control Panel")
    parser.add_argument("--host", default="127.0.0.1", help="Host to bind to")
    parser.add_argument("--port", type=int, default=8080, help="Port to listen on")
    parser.add_argument("--no-browser", action="store_true", help="Don't open browser")

    args = parser.parse_args()

    run_server(
        host=args.host,
        port=args.port,
        open_browser=not args.no_browser,
    )


if __name__ == "__main__":
    main()
