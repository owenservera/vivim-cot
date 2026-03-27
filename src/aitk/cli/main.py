"""
AITK CLI - Command-line interface
"""

import contextlib
import subprocess
import sys
from pathlib import Path

import typer
from rich import print as rprint
from rich.table import Table

from .. import Vault, settings

app = typer.Typer(
    name="aitk",
    help="Universal AI Text Data Sovereignty Toolkit",
    add_completion=False,
)


@app.command()
def status():
    """Show capture status and statistics"""
    v = Vault()
    s = v.stats()

    rprint("\n[bold blue]AITK Status[/bold blue]\n")

    table = Table(show_header=False, box=None)
    table.add_column(style="dim")
    table.add_column()

    table.add_row("Total conversations:", f"{s['total_conversations']:,}")
    table.add_row("Unique providers:", f"{s['unique_providers']}")
    table.add_row("Unique models:", f"{s['unique_models']}")
    table.add_row("Unique domains:", f"{s['unique_domains']}")
    table.add_row("Total prompt chars:", f"{(s['total_prompt_chars'] or 0):,}")
    table.add_row("Total response chars:", f"{(s['total_response_chars'] or 0):,}")
    table.add_row("Earliest capture:", (s["earliest"] or "n/a")[:19])
    table.add_row("Latest capture:", (s["latest"] or "n/a")[:19])

    rprint(table)
    rprint(f"\n[dim]Vault location: {str(v.db_path)}[/dim]")


@app.command()
def recent(limit: int = typer.Argument(20, help="Number of recent conversations")):
    """Show recent AI conversations"""
    v = Vault()
    rows = v.recent(limit)

    if not rows:
        rprint("[yellow]No AI conversations captured yet.[/yellow]")
        rprint("Run 'aitk start' to begin capturing.")
        return

    table = Table(title=f"Last {len(rows)} Conversations")
    table.add_column("ID", style="cyan", width=26)
    table.add_column("Time", style="dim", width=20)
    table.add_column("Provider", style="green", width=15)
    table.add_column("Model", style="blue", width=20)
    table.add_column("Prompt Preview", width=40)

    for r in rows:
        ts = r["timestamp"][:19].replace("T", " ")
        preview = (r["prompt_preview"] or "").replace("\n", " ")[:40]
        table.add_row(r["id"], ts, r["provider"], r["model"], preview)

    rprint(table)
    rprint("\n[dim]Use 'aitk show <id>' for details.[/dim]")


@app.command()
def show(conv_id: str = typer.Argument(..., help="Conversation ID")):
    """Show full conversation details"""
    v = Vault()
    conv = v.get_conversation(conv_id)

    if not conv:
        rprint(f"[red]Conversation {conv_id} not found.[/red]")
        return

    rprint(f"\n[bold]Conversation:[/bold] {conv['id']}")
    rprint(f"[bold]Time:[/bold]         {conv['timestamp']}")
    rprint(f"[bold]Provider:[/bold]     {conv['provider']}")
    rprint(f"[bold]Model:[/bold]        {conv['model']}")
    rprint(f"[bold]Host:[/bold]         {conv['request_host']}")
    rprint(f"[bold]Confidence:[/bold]   {conv['confidence']:.0%}")
    rprint(f"[bold]Streaming:[/bold]    {'Yes' if conv['is_streaming'] else 'No'}\n")

    rprint("[bold yellow] PROMPT [/bold yellow]")
    rprint(conv["prompt_text"] or "(empty)\n")

    rprint("[bold cyan] RESPONSE [/bold cyan]")
    rprint(conv["response_text"] or "(empty)\n")


@app.command()
def search(query: str = typer.Argument(..., help="Search query")):
    """Full-text search your AI history"""
    v = Vault()
    results = v.search(query)

    if not results:
        rprint(f"[yellow]No results for '{query}'[/yellow]")
        return

    rprint(f"\n[bold]Found {len(results)} conversations matching '{query}':[/bold]\n")

    for r in results[:10]:
        ts = r["timestamp"][:19].replace("T", " ")
        prompt_preview = (r.get("prompt_text", "") or "")[:60].replace("\n", " ")
        rprint(f"  [cyan]{r['id']}[/cyan]  {ts}  [{r['provider']}/{r['model']}]")
        rprint(f"    {prompt_preview}...\n")

    if len(results) > 10:
        rprint(f"[dim]...and {len(results) - 10} more[/dim]")


@app.command()
def providers():
    """Show all detected AI providers"""
    v = Vault()
    providers = v.get_providers_summary()

    if not providers:
        rprint("[yellow]No providers detected yet.[/yellow]")
        return

    table = Table(title="AI Providers and Models")
    table.add_column("Provider", style="green", width=20)
    table.add_column("Model", style="blue", width=25)
    table.add_column("Count", justify="right")
    table.add_column("Prompt Chars", justify="right")
    table.add_column("Resp Chars", justify="right")

    for p in providers:
        table.add_row(
            p["provider"],
            p["model"],
            str(p["conversation_count"]),
            f"{p['total_prompt_chars']:,}",
            f"{p['total_response_chars']:,}",
        )

    rprint(table)


@app.command()
def domains():
    """Show all discovered AI domains"""
    v = Vault()
    domains = v.get_discovered_domains()

    if not domains:
        rprint("[yellow]No AI domains discovered yet.[/yellow]")
        return

    table = Table(title="Discovered AI Domains")
    table.add_column("Domain", width=45)
    table.add_column("Hits", justify="right")
    table.add_column("AI?", width=5)
    table.add_column("Confidence", width=11)
    table.add_column("Provider")

    for d in domains:
        ai_flag = "Y" if d["is_ai"] == 1 else ("N" if d["is_ai"] == -1 else "?")
        table.add_row(
            d["domain"],
            str(d["hit_count"]),
            ai_flag,
            f"{d['avg_confidence']:.0%}",
            d.get("provider_label", ""),
        )

    rprint(table)


@app.command(name="supported")
def supported_providers(refresh: bool = typer.Option(False, "--refresh", "-r", help="Refresh from LiteLLM")):
    """Show all known supported AI providers (optionally refresh from LiteLLM)"""
    from ..classifier import AITrafficClassifier

    if refresh:
        rprint("[bold blue][Reset] Refreshing provider list from LiteLLM...[/bold blue]\n")

        try:
            count = AITrafficClassifier.load_providers_from_litellm(force_refresh=True)

            if count > 0:
                rprint(f"[green][OK] Added {count} new provider domains![/green]")
            else:
                rprint("[yellow][Warning] Provider list already up to date[/yellow]")

        except Exception as e:
            rprint(f"[red][Error] Failed to refresh providers: {e}[/red]")
            rprint("[dim]Tip: Install httpx: pip install httpx[/dim]")
            return

    # Show provider stats
    provider_count = AITrafficClassifier.get_provider_count()
    rprint(f"\n[bold]Known AI Provider Domains:[/bold] {provider_count}\n")

    # Group by provider
    providers = {}
    for domain, label in AITrafficClassifier.KNOWN_DOMAINS.items():
        if label not in providers:
            providers[label] = []
        providers[label].append(domain)

    table = Table(title="AI Providers")
    table.add_column("Provider", style="green", width=20)
    table.add_column("Domains", width=40)

    for provider, domains in sorted(providers.items(), key=lambda x: -len(x[1])):
        domains_str = ", ".join(domains[:3])
        if len(domains) > 3:
            domains_str += f" ... (+{len(domains) - 3} more)"
        table.add_row(provider, domains_str)

    rprint(table)
    rprint("\n[dim]Use 'aitk providers --refresh' to update from LiteLLM[/dim]")


@app.command()
def diagnose():
    """Run diagnostics to check capture health"""
    from ..diagnostics import print_diagnostics, run_diagnostics

    rprint("[bold]Running diagnostics...[/bold]\n")
    results = run_diagnostics()
    print_diagnostics(results)


@app.command()
def certs():
    """Install/uninstall CA certificates"""
    rprint("[bold]Certificate Management[/bold]\n")

    from ..cert_installer import install_certs

    rprint("[yellow]This requires administrator privileges.[/yellow]")
    rprint("Installing certificates to all Windows stores...\n")

    if install_certs():
        rprint("\n[green]Certificates installed successfully![/green]")
    else:
        rprint("\n[red]Certificate installation failed.[/red]")
        sys.exit(1)


@app.command()
def export(fmt: str = typer.Option("jsonl", help="Export format: jsonl or json")):
    """Export all conversations"""
    v = Vault()
    data = v.export_conversations(format=fmt)

    outfile = Path.home() / f"aitk_export.{fmt}"
    outfile.write_text(data, encoding="utf-8")

    s = v.stats()
    rprint(f"[green]Exported {s['total_conversations']} conversations to {outfile}[/green]")


@app.command()
def start():
    """Start capturing all AI traffic (auto-installs certificates if needed)"""
    rprint("[bold green]Starting AI capture...[/bold green]")
    rprint("[dim]Mode: Proxy (Windows)[/dim]")
    rprint(f"[dim]Port: {settings.capture.proxy_port}[/dim]\n")

    # Auto-install certificates if needed
    rprint("[dim]Checking certificates...[/dim]")
    try:
        from aitk.cert_manager import ensure_certificates
        cert_result = ensure_certificates()

        if cert_result.get("already_installed"):
            rprint("[green][/green] Certificate already installed")
        elif cert_result.get("success"):
            rprint(f"[green][/green] {cert_result.get('message', 'Certificate configured')}")
            if not cert_result.get("windows_store"):
                rprint("[yellow][/yellow] Browser warnings may show - install CA cert manually for full trust")
        else:
            rprint(f"[yellow][/yellow] {cert_result.get('message', 'Certificate check failed')}")
    except Exception as e:
        rprint(f"[dim]Certificate check skipped: {e}[/dim]")

    import sys

    if sys.platform == "win32":
        start_windows_capture()
    else:
        start_linux_capture()


def start_windows_capture():
    """Start capture on Windows using system proxy + mitmproxy."""
    import os
    import winreg

    proxy_port = settings.capture.proxy_port
    proxy_host = settings.capture.proxy_host

    os.environ["HTTP_PROXY"] = f"http://{proxy_host}:{proxy_port}"
    os.environ["HTTPS_PROXY"] = f"http://{proxy_host}:{proxy_port}"
    os.environ["MITMPROXY_CONF_DIR"] = "C:\\0-BlackBoxProject-0\\chain-of-trust\\TOOLKIT"

    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
            0,
            winreg.KEY_SET_VALUE,
        )
        winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1)
        winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, f"{proxy_host}:{proxy_port}")
        winreg.CloseKey(key)
        rprint(f"[green]OK[/green] System proxy set to {proxy_host}:{proxy_port}")
    except Exception as e:
        rprint(f"[yellow]Warning: Could not set system proxy: {e}[/yellow]")

    try:
        # Use mitmdump with addon file
        addon_path = (
            "C:\\0-BlackBoxProject-0\\chain-of-trust\\TOOLKIT\\src\\aitk\\capture\\proxy.py"
        )
        env = {**os.environ, "PYTHONPATH": "C:\\0-BlackBoxProject-0\\chain-of-trust\\TOOLKIT\\src"}
        subprocess.Popen(
            [
                "mitmdump.exe",
                "-s",
                addon_path,
                "--set",
                "ssl_insecure=true",
                "-p",
                str(proxy_port),
            ],
            env=env,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
            creationflags=subprocess.CREATE_NEW_PROCESS_GROUP if sys.platform == "win32" else 0,
        )
        rprint(f"[green]OK[/green] mitmproxy started on port {proxy_port}")
        rprint("[dim]Waiting for proxy to initialize...[/dim]")
        import time

        time.sleep(2)
    except FileNotFoundError:
        rprint("[red]mitmdump.exe not found. Install mitmproxy or add to PATH.[/red]")
        sys.exit(1)
    except Exception as e:
        rprint(f"[red]Failed to start capture: {e}[/red]")
        sys.exit(1)


def start_linux_capture():
    """Start capture on Linux using transparent proxy mode."""
    try:
        subprocess.run(
            [
                "mitmdump",
                "-s",
                "aitk.capture.proxy",
                "--mode",
                "transparent",
                "--set",
                "ssl_insecure=true",
                "-p",
                str(settings.capture.proxy_port),
            ],
            check=True,
        )
    except FileNotFoundError:
        rprint("[red]mitmdump not found. Install with: pip install mitmproxy[/red]")
        sys.exit(1)
    except subprocess.CalledProcessError as e:
        rprint(f"[red]Capture failed: {e}[/red]")
        sys.exit(1)


@app.command()
def stop():
    """Stop capturing"""
    import sys

    if sys.platform == "win32":
        stop_windows_capture()
    else:
        stop_linux_capture()


def stop_windows_capture():
    """Stop capture on Windows - restore system proxy."""
    import os
    import winreg

    try:
        key = winreg.OpenKey(
            winreg.HKEY_CURRENT_USER,
            r"Software\Microsoft\Windows\CurrentVersion\Internet Settings",
            0,
            winreg.KEY_SET_VALUE,
        )
        winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 0)
        winreg.CloseKey(key)
        rprint("[green]OK[/green] System proxy disabled")
    except Exception as e:
        rprint(f"[yellow]Warning: Could not modify system proxy: {e}[/yellow]")

    os.environ.pop("HTTP_PROXY", None)
    os.environ.pop("HTTPS_PROXY", None)

    try:
        subprocess.run(
            ["taskkill", "/F", "/IM", "mitmproxy.exe"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        rprint("[green]OK[/green] mitmproxy stopped")
    except Exception:
        pass

    with contextlib.suppress(Exception):
        subprocess.run(
            ["taskkill", "/F", "/IM", "mitmdump.exe"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )

    rprint("[green]Capture stopped.[/green]")


def stop_linux_capture():
    """Stop capture on Linux."""
    try:
        subprocess.run(
            ["pkill", "-f", "mitmdump"],
            check=False,
            stdout=subprocess.DEVNULL,
            stderr=subprocess.DEVNULL,
        )
        rprint("[green]Capture stopped.[/green]")
    except Exception:
        pass


@app.command()
def webui(host: str = typer.Option("127.0.0.1", "--host", "-h"), port: int = typer.Option(8080, "--port", "-p"), no_browser: bool = typer.Option(False, "--no-browser", "-n")):
    """Launch the web control panel"""
    from ..webui.app import run_server

    rprint("\n[bold blue][Web] Starting AITK Web Control Panel...[/bold blue]")
    rprint(f"  Host: {host}")
    rprint(f"  Port: {port}")
    if not no_browser:
        rprint("  Opening browser automatically...")
    rprint("\n[dim]Press Ctrl+C to stop the server[/dim]\n")

    run_server(host=host, port=port, open_browser=not no_browser)


def main():
    app()


if __name__ == "__main__":
    main()
