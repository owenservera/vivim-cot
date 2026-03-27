"""
Windows Certificate Installer

Thin wrapper around cert_manager for backward compatibility.
All certificates are now stored in ~/.mitmproxy/
"""

from .cert_manager import (
    CertificateManager,
)

logger = __import__("logging").getLogger("aitk.cert_installer")


class CertificateInstaller(CertificateManager):
    """
    Legacy wrapper for backward compatibility.

    All certificate operations now use ~/.mitmproxy/
    """

    def __init__(self, ca_cert_path=None):
        if ca_cert_path is not None:
            import warnings

            warnings.warn(
                "ca_cert_path is ignored. All certificates use ~/.mitmproxy/", DeprecationWarning, stacklevel=2
            )
        super().__init__()

    def _get_install_dir(self):
        return self.cert_dir


def install_certs() -> bool:
    """Install all certificates."""
    manager = CertificateManager()
    results = manager.install_all()
    return results.get("success", False)


def uninstall_certs() -> bool:
    """Uninstall certificates."""
    manager = CertificateManager()
    return manager.uninstall()
