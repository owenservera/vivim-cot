"""
AITK Diagnostic Engine

Comprehensive health checks for the capture pipeline.
Tests the entire chain: Proxy → TLS → Classifier → Vault
"""

import os
import socket
import sqlite3
import subprocess
from dataclasses import dataclass, field
from pathlib import Path

try:
    import winreg

    WINDOWS = True
except ImportError:
    WINDOWS = False


@dataclass
class DiagnosticResult:
    """Result of a diagnostic test."""

    test_name: str
    status: str  # 'pass', 'fail', 'warn', 'skip'
    message: str
    fix_hint: str
    details: dict = field(default_factory=dict)
    severity: str = "info"  # 'critical', 'high', 'medium', 'low', 'info'


class DiagnosticEngine:
    """Run comprehensive diagnostics on the AITK capture pipeline."""

    def __init__(self, vault_path: str | None = None):
        from .config import settings
        from .platform.paths import get_data_dir, get_install_dir

        self.install_dir = get_install_dir()
        self.data_dir = get_data_dir()
        self.vault_path = (
            vault_path or settings.storage.database_path or str(self.data_dir / "vault.db")
        )
        self.proxy_port = settings.capture.proxy_port
        self.results: list[DiagnosticResult] = []

    def run_all(self) -> list[DiagnosticResult]:
        """Run all diagnostic tests."""
        self.results = []

        self._test_proxy_process()
        self._test_proxy_port()
        self._test_system_proxy()
        self._test_ca_cert()
        self._test_env_vars()
        self._test_vault_db()
        self._test_fts_index()
        self._test_capture_data()
        self._test_firewall_rules()
        self._test_browser_policies()

        return self.results

    def _test_proxy_process(self):
        """Check if mitmproxy is running."""
        try:
            if WINDOWS:
                result = subprocess.run(
                    ["tasklist", "/FI", "IMAGENAME eq mitmproxy.exe"],
                    capture_output=True,
                    text=True,
                )
                if "mitmproxy.exe" in result.stdout:
                    self.results.append(
                        DiagnosticResult(
                            test_name="Proxy Process",
                            status="pass",
                            message="mitmproxy is running",
                            fix_hint="",
                            severity="critical",
                        )
                    )
                    return
            else:
                result = subprocess.run(
                    ["pgrep", "-f", "mitmdump"],
                    capture_output=True,
                    text=True,
                )
                if result.returncode == 0:
                    self.results.append(
                        DiagnosticResult(
                            test_name="Proxy Process",
                            status="pass",
                            message=f"mitmdump running (PIDs: {result.stdout.strip()})",
                            fix_hint="",
                            severity="critical",
                        )
                    )
                    return

            self.results.append(
                DiagnosticResult(
                    test_name="Proxy Process",
                    status="fail",
                    message="mitmproxy is NOT running",
                    fix_hint="Run: aitk start",
                    severity="critical",
                )
            )
        except Exception as e:
            self.results.append(
                DiagnosticResult(
                    test_name="Proxy Process",
                    status="fail",
                    message=f"Could not check proxy: {e}",
                    fix_hint="Run: aitk start",
                    severity="critical",
                )
            )

    def _test_proxy_port(self):
        """Check if proxy port is listening."""
        try:
            sock = socket.socket(socket.AF_INET, socket.SOCK_STREAM)
            sock.settimeout(2)
            result = sock.connect_ex(("127.0.0.1", self.proxy_port))
            sock.close()

            if result == 0:
                self.results.append(
                    DiagnosticResult(
                        test_name="Proxy Port",
                        status="pass",
                        message=f"Port {self.proxy_port} is listening",
                        fix_hint="",
                        severity="critical",
                    )
                )
            else:
                self.results.append(
                    DiagnosticResult(
                        test_name="Proxy Port",
                        status="fail",
                        message=f"Port {self.proxy_port} is NOT listening",
                        fix_hint="Check proxy logs for errors",
                        severity="critical",
                    )
                )
        except Exception as e:
            self.results.append(
                DiagnosticResult(
                    test_name="Proxy Port",
                    status="fail",
                    message=f"Port check failed: {e}",
                    fix_hint="Check proxy logs",
                    severity="critical",
                )
            )

    def _test_system_proxy(self):
        """Check Windows system proxy settings."""
        if not WINDOWS:
            self.results.append(
                DiagnosticResult(
                    test_name="System Proxy",
                    status="skip",
                    message="Not on Windows",
                    fix_hint="",
                    severity="info",
                )
            )
            return

        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
                0,
                winreg.KEY_READ,
            )
            proxy_enable, _ = winreg.QueryValueEx(key, "ProxyEnable")
            proxy_server, _ = winreg.QueryValueEx(key, "ProxyServer")
            winreg.CloseKey(key)

            if proxy_enable == 1 and f"127.0.0.1:{self.proxy_port}" in proxy_server:
                self.results.append(
                    DiagnosticResult(
                        test_name="System Proxy",
                        status="pass",
                        message=f"System proxy set to {proxy_server}",
                        fix_hint="",
                        severity="high",
                    )
                )
            else:
                self.results.append(
                    DiagnosticResult(
                        test_name="System Proxy",
                        status="warn",
                        message=f"System proxy not configured (Enable={proxy_enable})",
                        fix_hint="Run: aitk start to configure system proxy",
                        severity="high",
                    )
                )
        except Exception as e:
            self.results.append(
                DiagnosticResult(
                    test_name="System Proxy",
                    status="warn",
                    message=f"Could not check system proxy: {e}",
                    fix_hint="",
                    severity="low",
                )
            )

    def _test_ca_cert(self):
        """Check if CA certificate is installed."""
        if not WINDOWS:
            self.results.append(
                DiagnosticResult(
                    test_name="CA Certificate",
                    status="skip",
                    message="Not on Windows",
                    fix_hint="",
                    severity="info",
                )
            )
            return

        try:
            result = subprocess.run(
                ["certutil", "-store", "Root"],
                capture_output=True,
                text=True,
            )
            if "mitmproxy" in result.stdout.lower():
                self.results.append(
                    DiagnosticResult(
                        test_name="CA Certificate",
                        status="pass",
                        message="CA certificate found in Windows store",
                        fix_hint="",
                        severity="critical",
                    )
                )
            else:
                self.results.append(
                    DiagnosticResult(
                        test_name="CA Certificate",
                        status="fail",
                        message="CA certificate NOT in Windows store",
                        fix_hint="Run: python -m aitk.cert_installer",
                        severity="critical",
                    )
                )
        except Exception as e:
            self.results.append(
                DiagnosticResult(
                    test_name="CA Certificate",
                    status="fail",
                    message=f"Could not check certificate store: {e}",
                    fix_hint="",
                    severity="critical",
                )
            )

    def _test_env_vars(self):
        """Check CA certificate environment variables."""
        required_vars = ["REQUESTS_CA_BUNDLE", "SSL_CERT_FILE"]
        missing = []

        for var in required_vars:
            if var not in os.environ:
                missing.append(var)

        if not missing:
            self.results.append(
                DiagnosticResult(
                    test_name="CA Environment",
                    status="pass",
                    message="CA environment variables set",
                    fix_hint="",
                    severity="medium",
                )
            )
        else:
            self.results.append(
                DiagnosticResult(
                    test_name="CA Environment",
                    status="warn",
                    message=f"Missing env vars: {', '.join(missing)}",
                    fix_hint="Set: SSL_CERT_FILE and REQUESTS_CA_BUNDLE",
                    severity="medium",
                )
            )

    def _test_vault_db(self):
        """Check if vault database exists and is accessible."""
        vault_path = Path(self.vault_path)

        if not vault_path.exists():
            self.results.append(
                DiagnosticResult(
                    test_name="Vault Database",
                    status="warn",
                    message="Vault database does not exist yet",
                    fix_hint="Capture some AI traffic to create it",
                    severity="medium",
                )
            )
            return

        try:
            conn = sqlite3.connect(str(vault_path))
            conn.execute("SELECT COUNT(*) FROM conversations")
            conn.close()

            self.results.append(
                DiagnosticResult(
                    test_name="Vault Database",
                    status="pass",
                    message=f"Vault accessible at {vault_path}",
                    fix_hint="",
                    severity="medium",
                )
            )
        except Exception as e:
            self.results.append(
                DiagnosticResult(
                    test_name="Vault Database",
                    status="fail",
                    message=f"Vault error: {e}",
                    fix_hint="",
                    severity="high",
                )
            )

    def _test_fts_index(self):
        """Check if FTS index is working."""
        vault_path = Path(self.vault_path)

        if not vault_path.exists():
            return

        try:
            conn = sqlite3.connect(str(vault_path))
            conn.execute("INSERT INTO conversations_fts VALUES('test', 'test', 'test', 'test')")
            conn.execute("DELETE FROM conversations_fts WHERE prompt_text = 'test'")
            conn.close()

            self.results.append(
                DiagnosticResult(
                    test_name="FTS Index",
                    status="pass",
                    message="Full-text search index is working",
                    fix_hint="",
                    severity="medium",
                )
            )
        except Exception as e:
            self.results.append(
                DiagnosticResult(
                    test_name="FTS Index",
                    status="fail",
                    message=f"FTS error: {e}",
                    fix_hint="May need to rebuild index",
                    severity="high",
                )
            )

    def _test_capture_data(self):
        """Check if any AI traffic has been captured."""
        vault_path = Path(self.vault_path)

        if not vault_path.exists():
            return

        try:
            conn = sqlite3.connect(str(vault_path))
            cursor = conn.execute(
                "SELECT COUNT(*) as cnt, COUNT(DISTINCT provider) as providers FROM conversations"
            )
            row = cursor.fetchone()
            conn.close()

            if row[0] > 0:
                self.results.append(
                    DiagnosticResult(
                        test_name="Capture Data",
                        status="pass",
                        message=f"{row[0]} conversations from {row[1]} providers captured",
                        fix_hint="",
                        severity="info",
                    )
                )
            else:
                self.results.append(
                    DiagnosticResult(
                        test_name="Capture Data",
                        status="warn",
                        message="No AI traffic captured yet",
                        fix_hint="Make AI API calls or browse AI web interfaces",
                        severity="low",
                    )
                )
        except Exception:
            pass

    def _test_firewall_rules(self):
        """Check Windows firewall rules for QUIC blocking."""
        if not WINDOWS:
            self.results.append(
                DiagnosticResult(
                    test_name="Firewall Rules",
                    status="skip",
                    message="Not on Windows",
                    fix_hint="",
                    severity="info",
                )
            )
            return

        try:
            result = subprocess.run(
                ["netsh", "advfirewall", "firewall", "show", "rule", "name=all"],
                capture_output=True,
                text=True,
            )

            if "AITK" in result.stdout:
                self.results.append(
                    DiagnosticResult(
                        test_name="Firewall Rules",
                        status="pass",
                        message="AITK firewall rules found",
                        fix_hint="",
                        severity="medium",
                    )
                )
            else:
                self.results.append(
                    DiagnosticResult(
                        test_name="Firewall Rules",
                        status="warn",
                        message="No AITK firewall rules configured",
                        fix_hint="QUIC may bypass proxy",
                        severity="medium",
                    )
                )
        except Exception as e:
            self.results.append(
                DiagnosticResult(
                    test_name="Firewall Rules",
                    status="warn",
                    message=f"Could not check firewall: {e}",
                    fix_hint="",
                    severity="low",
                )
            )

    def _test_browser_policies(self):
        """Check browser policies for DoH/QUIC settings."""
        if not WINDOWS:
            self.results.append(
                DiagnosticResult(
                    test_name="Browser Policies",
                    status="skip",
                    message="Not on Windows",
                    fix_hint="",
                    severity="info",
                )
            )
            return

        try:
            key = winreg.OpenKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Policies\Google\Chrome",
                0,
                winreg.KEY_READ,
            )
            try:
                doh, _ = winreg.QueryValueEx(key, "DnsOverHttpsMode")
                quic, _ = winreg.QueryValueEx(key, "QuicAllowed")
                winreg.CloseKey(key)

                if doh == "off" and quic == 0:
                    self.results.append(
                        DiagnosticResult(
                            test_name="Browser Policies",
                            status="pass",
                            message="Chrome DoH/QUIC policies configured",
                            fix_hint="",
                            severity="medium",
                        )
                    )
                else:
                    self.results.append(
                        DiagnosticResult(
                            test_name="Browser Policies",
                            status="warn",
                            message=f"DoH={doh}, QuicAllowed={quic}",
                            fix_hint="Browser may bypass proxy via DoH/QUIC",
                            severity="medium",
                        )
                    )
            except FileNotFoundError:
                self.results.append(
                    DiagnosticResult(
                        test_name="Browser Policies",
                        status="warn",
                        message="Chrome policies not configured",
                        fix_hint="Run: python -m aitk.cert_installer",
                        severity="medium",
                    )
                )
        except Exception as e:
            self.results.append(
                DiagnosticResult(
                    test_name="Browser Policies",
                    status="warn",
                    message=f"Could not check policies: {e}",
                    fix_hint="",
                    severity="low",
                )
            )

    def run_targeted(self, target: str) -> list[DiagnosticResult]:
        """Run diagnostics for a specific provider or domain."""
        self.results = []

        vault_path = Path(self.vault_path)
        if not vault_path.exists():
            return self.results

        conn = sqlite3.connect(str(vault_path))

        if "." in target:
            query = "SELECT * FROM conversations WHERE request_host LIKE ?"
            params = (f"%{target}%",)
        else:
            query = "SELECT * FROM conversations WHERE provider LIKE ?"
            params = (f"%{target}%",)

        rows = conn.execute(query, params).fetchall()
        conn.close()

        if rows:
            self.results.append(
                DiagnosticResult(
                    test_name=f"Target: {target}",
                    status="pass",
                    message=f"Found {len(rows)} conversations",
                    fix_hint="",
                    severity="info",
                )
            )
        else:
            self.results.append(
                DiagnosticResult(
                    test_name=f"Target: {target}",
                    status="warn",
                    message=f"No conversations found for {target}",
                    fix_hint="Make requests to this provider and try again",
                    severity="low",
                )
            )

        return self.results


def run_diagnostics(vault_path: str | None = None) -> list[DiagnosticResult]:
    """Convenience function to run all diagnostics."""
    engine = DiagnosticEngine(vault_path)
    return engine.run_all()


def print_diagnostics(results: list[DiagnosticResult]):
    """Print diagnostic results in a formatted way."""
    from rich import print as rprint
    from rich.console import Console
    from rich.table import Table

    Console()

    table = Table(title="AITK Diagnostic Results")
    table.add_column("Test", style="cyan")
    table.add_column("Status", style="bold")
    table.add_column("Message", style="white")
    table.add_column("Fix", style="yellow")

    for r in results:
        status_style = {
            "pass": "green",
            "fail": "red",
            "warn": "yellow",
            "skip": "dim",
        }.get(r.status, "white")

        severity_marker = {
            "critical": "[!]",
            "high": "[H]",
            "medium": "[M]",
            "low": "[L]",
            "info": "[i]",
        }.get(r.severity, "[?]")

        table.add_row(
            f"{severity_marker} {r.test_name}",
            f"[{status_style}]{r.status.upper()}[/{status_style}]",
            r.message[:60],
            r.fix_hint[:40] if r.fix_hint else "-",
        )

    rprint(table)

    critical_count = sum(1 for r in results if r.status == "fail" and r.severity == "critical")
    if critical_count > 0:
        rprint(f"\n[red]WARNING: {critical_count} critical issues found![/red]")
