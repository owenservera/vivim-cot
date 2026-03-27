"""
Platform-specific paths and utilities for AITK.

Windows uses %LOCALAPPDATA% for user data.
Linux/macOS use ~/.aitk.
"""

import os
import sys
from pathlib import Path


def get_data_dir() -> Path:
    """Get platform-specific data directory for user data."""
    if sys.platform == "win32":
        # Windows: %LOCALAPPDATA%\aitk
        local_app_data = os.environ.get("LOCALAPPDATA")
        if not local_app_data:
            # Fallback to user profile if LOCALAPPDATA not set
            local_app_data = os.path.join(os.environ.get("USERPROFILE", ""), "AppData", "Local")
        return Path(local_app_data) / "aitk"
    else:
        # Linux/macOS: ~/.aitk
        return Path.home() / ".aitk"


def get_config_dir() -> Path:
    """Get platform-specific config directory."""
    return get_data_dir()


def get_vault_db_path() -> Path:
    """Get path to vault SQLite database."""
    return get_data_dir() / "vault.db"


def get_log_dir() -> Path:
    """Get platform-specific log directory."""
    log_dir = get_data_dir() / "logs"
    log_dir.mkdir(parents=True, exist_ok=True)
    return log_dir


def get_ca_cert_path() -> Path:
    """Get path to CA certificate file (stored in ~/.mitmproxy/)."""
    from pathlib import Path

    return Path.home() / ".mitmproxy" / "mitmproxy-ca-cert.pem"


def get_config_file_path() -> Path:
    """Get path to config file."""
    return get_config_dir() / "config.json"


def get_install_dir() -> Path:
    """
    Get installation directory.

    On Windows, this is typically C:\\aitk\\ or where the script is running from.
    On Linux, this is /opt/aitk or ~/.local/share/aitk.
    """
    if sys.platform == "win32":
        if getattr(sys, "frozen", False):
            return Path(sys.executable).parent
        else:
            script_dir = Path(__file__).resolve().parent
            while script_dir.name not in ("", "src") and script_dir.parent != script_dir:
                if (script_dir / "pyproject.toml").exists():
                    return script_dir
                script_dir = script_dir.parent
            return script_dir
    else:
        return (
            Path("/opt/aitk").exists()
            and Path("/opt/aitk")
            or Path.home() / ".local" / "share" / "aitk"
        )


def get_win_divert_path() -> Path:
    """Get path to WinDivert driver files (Windows only)."""
    install_dir = get_install_dir()
    return install_dir / "bin"


def is_admin() -> bool:
    """Check if running with administrative privileges."""
    if sys.platform != "win32":
        return os.getuid() == 0
    else:
        try:
            import ctypes

            return ctypes.windll.shell32.IsUserAnAdmin() != 0
        except Exception:
            return False


def ensure_admin():
    """Re-launch script with admin privileges if not already admin (Windows only)."""
    if sys.platform != "win32" or is_admin():
        return

    import ctypes

    # Get script path
    script = sys.argv[0]
    params = " ".join(sys.argv[1:])

    # Request elevation
    ctypes.windll.shell32.ShellExecuteW(
        None,
        "runas",
        sys.executable,
        f'"{script}" {params}',
        None,
        1,
    )
    sys.exit(0)
