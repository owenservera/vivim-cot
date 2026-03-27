"""
AITK - Universal AI Text Data Sovereignty Toolkit

A tool that captures ALL AI traffic through ANY provider
by detecting the STRUCTURE of AI conversations.
"""

__version__ = "2.0.0"

from .cert_installer import CertificateInstaller
from .classifier import AITrafficClassifier
from .classifier_webui import WebUIClassifier
from .config import settings
from .diagnostics import DiagnosticEngine
from .vault import Vault

__all__ = [
    "settings",
    "Vault",
    "AITrafficClassifier",
    "WebUIClassifier",
    "CertificateInstaller",
    "DiagnosticEngine",
    "__version__",
]
