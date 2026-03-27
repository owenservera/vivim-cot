"""
AITK Configuration Management

Windows-specific configuration loader that uses:
- %LOCALAPPDATA%\\aitk\\ for config directory
- Environment variables for overrides
- Platform-aware defaults
"""

import json
import os
from dataclasses import dataclass, field

from .platform.paths import get_config_dir, get_vault_db_path


@dataclass
class CaptureConfig:
    """Network capture configuration."""

    mode: str = "proxy"  # "proxy" or "windivert"
    proxy_port: int = 9876
    proxy_host: str = "127.0.0.1"
    windivert_enabled: bool = False
    windivert_ports: list[int] = field(default_factory=lambda: [80, 443])


@dataclass
class DetectionConfig:
    """AI traffic detection configuration."""

    confidence_threshold: float = 0.6


@dataclass
class StorageConfig:
    """Data storage configuration."""

    database_path: str | None = None
    max_age_days: int = 0
    max_size_mb: int = 0


@dataclass
class LoggingConfig:
    """Logging configuration."""

    level: str = "INFO"
    file: str | None = None
    max_size_mb: int = 10


@dataclass
class Config:
    """Main configuration container."""

    capture: CaptureConfig = field(default_factory=CaptureConfig)
    detection: DetectionConfig = field(default_factory=DetectionConfig)
    storage: StorageConfig = field(default_factory=StorageConfig)
    logging: LoggingConfig = field(default_factory=LoggingConfig)


def load_config() -> Config:
    """
    Load config from platform-specific config file, override with env vars.

    Windows: %LOCALAPPDATA%\\aitk\\config.json
    Linux/macOS: ~/.aitk/config.yaml
    """
    config_dir = get_config_dir()
    config_dir.mkdir(parents=True, exist_ok=True)

    # Platform-specific config file
    config_file = config_dir / "config.json" if os.name == "nt" else config_dir / "config.yaml"

    # Default config
    config_data = {}

    # Load from file if exists
    if config_file.exists():
        try:
            with open(config_file, encoding="utf-8") as f:
                if config_file.suffix == ".json":
                    config_data = json.load(f)
                else:
                    import yaml

                    config_data = yaml.safe_load(f) or {}
        except Exception as e:
            print(f"Warning: Could not load config file: {e}")

    # Override with environment variables
    # Capture settings
    if "AITK_CAPTURE_MODE" in os.environ:
        config_data.setdefault("capture", {})["mode"] = os.environ["AITK_CAPTURE_MODE"]

    if "AITK_PROXY_PORT" in os.environ:
        config_data.setdefault("capture", {})["proxy_port"] = int(os.environ["AITK_PROXY_PORT"])

    if "AITK_PROXY_HOST" in os.environ:
        config_data.setdefault("capture", {})["proxy_host"] = os.environ["AITK_PROXY_HOST"]

    if "AITK_WINDIVERT_ENABLED" in os.environ:
        config_data.setdefault("capture", {})["windivert_enabled"] = (
            os.environ["AITK_WINDIVERT_ENABLED"].lower() == "true"
        )

    # Detection settings
    if "AITK_CONFIDENCE_THRESHOLD" in os.environ:
        config_data.setdefault("detection", {})["confidence_threshold"] = float(
            os.environ["AITK_CONFIDENCE_THRESHOLD"]
        )

    # Storage settings
    if "AITK_DATABASE_PATH" in os.environ:
        config_data.setdefault("storage", {})["database_path"] = os.environ["AITK_DATABASE_PATH"]

    if "AITK_MAX_AGE_DAYS" in os.environ:
        config_data.setdefault("storage", {})["max_age_days"] = int(os.environ["AITK_MAX_AGE_DAYS"])

    if "AITK_MAX_SIZE_MB" in os.environ:
        config_data.setdefault("storage", {})["max_size_mb"] = int(os.environ["AITK_MAX_SIZE_MB"])

    # Logging settings
    if "AITK_LOG_LEVEL" in os.environ:
        config_data.setdefault("logging", {})["level"] = os.environ["AITK_LOG_LEVEL"]

    if "AITK_LOG_FILE" in os.environ:
        config_data.setdefault("logging", {})["file"] = os.environ["AITK_LOG_FILE"]

    if "AITK_LOG_MAX_SIZE_MB" in os.environ:
        config_data.setdefault("logging", {})["max_size_mb"] = int(
            os.environ["AITK_LOG_MAX_SIZE_MB"]
        )

    # Apply defaults for database path
    if config_data.get("storage", {}).get("database_path") is None:
        config_data.setdefault("storage", {})["database_path"] = str(get_vault_db_path())

    # Build dataclasses from dict
    return Config(
        capture=CaptureConfig(**config_data.get("capture", {})),
        detection=DetectionConfig(**config_data.get("detection", {})),
        storage=StorageConfig(**config_data.get("storage", {})),
        logging=LoggingConfig(**config_data.get("logging", {})),
    )


def save_config(config: Config):
    """Save configuration to platform-specific config file."""
    config_dir = get_config_dir()
    config_dir.mkdir(parents=True, exist_ok=True)

    config_file = config_dir / "config.json" if os.name == "nt" else config_dir / "config.yaml"

    # Convert config to dict
    config_dict = {
        "capture": {
            "mode": config.capture.mode,
            "proxy_port": config.capture.proxy_port,
            "proxy_host": config.capture.proxy_host,
            "windivert_enabled": config.capture.windivert_enabled,
            "windivert_ports": config.capture.windivert_ports,
        },
        "detection": {
            "confidence_threshold": config.detection.confidence_threshold,
        },
        "storage": {
            "database_path": config.storage.database_path,
            "max_age_days": config.storage.max_age_days,
            "max_size_mb": config.storage.max_size_mb,
        },
        "logging": {
            "level": config.logging.level,
            "file": config.logging.file,
            "max_size_mb": config.logging.max_size_mb,
        },
    }

    # Write to file
    with open(config_file, "w", encoding="utf-8") as f:
        if config_file.suffix == ".json":
            json.dump(config_dict, f, indent=2)
        else:
            import yaml

            yaml.dump(config_dict, f, default_flow_style=False)


# Singleton instance
settings = load_config()
