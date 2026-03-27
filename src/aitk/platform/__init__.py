"""
aitk.platform package for platform-specific utilities.
"""

from .paths import (
    ensure_admin,
    get_ca_cert_path,
    get_config_dir,
    get_config_file_path,
    get_data_dir,
    get_install_dir,
    get_log_dir,
    get_vault_db_path,
    get_win_divert_path,
    is_admin,
)

__all__ = [
    "get_data_dir",
    "get_config_dir",
    "get_vault_db_path",
    "get_log_dir",
    "get_ca_cert_path",
    "get_config_file_path",
    "get_install_dir",
    "get_win_divert_path",
    "is_admin",
    "ensure_admin",
]
