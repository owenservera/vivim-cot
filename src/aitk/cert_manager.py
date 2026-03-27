"""
AITK Certificate Manager - Unified Certificate Handling

Single source of truth: ~/.mitmproxy/
This is where mitmproxy stores its certificates by default.

No duplicate certificates, no confusion.
"""

import argparse
import base64
import contextlib
import logging
import os
import shutil
import subprocess
import sys
import tempfile
import threading
import time
import uuid
from pathlib import Path
from typing import Any

logger = logging.getLogger("aitk.certmanager")

MITMPROXY_CERT_DIR = Path.home() / ".mitmproxy"


def get_cert_dir() -> Path:
    """Get the mitmproxy certificate directory (~/.mitmproxy/)."""
    return MITMPROXY_CERT_DIR


def get_cert_pem_path() -> Path:
    """Get path to CA certificate in PEM format."""
    return MITMPROXY_CERT_DIR / "mitmproxy-ca-cert.pem"


def get_cert_cer_path() -> Path:
    """Get path to CA certificate in DER format (for Windows)."""
    return MITMPROXY_CERT_DIR / "mitmproxy-ca-cert.cer"


def get_cert_p12_path() -> Path:
    """Get path to CA certificate in PKCS#12 format."""
    return MITMPROXY_CERT_DIR / "mitmproxy-ca-cert.p12"


def get_ca_key_path() -> Path:
    """Get path to CA private key."""
    return MITMPROXY_CERT_DIR / "mitmproxy-ca.pem"


class CertificateManager:
    """
    Manages CA certificate installation.

    All certificates are stored in ~/.mitmproxy/ (mitmproxy's default).
    """

    def __init__(self):
        self.cert_dir = get_cert_dir()
        self.cert_pem = get_cert_pem_path()
        self.cert_cer = get_cert_cer_path()
        self.cert_p12 = get_cert_p12_path()
        self.ca_key = get_ca_key_path()

    def exists(self) -> bool:
        """Check if CA certificate exists."""
        return self.cert_pem.exists() or self.ca_key.exists()

    def ensure_exists(self) -> bool:
        """
        Ensure CA certificate exists by generating if needed.

        This runs mitmproxy briefly to generate certificates.
        """
        if self.exists():
            return True

        logger.info("Generating mitmproxy CA certificate...")
        self.cert_dir.mkdir(parents=True, exist_ok=True)

        try:
            result = subprocess.run(
                [
                    sys.executable,
                    "-m",
                    "mitmproxy.tools.main",
                    "--set",
                    f"confdir={self.cert_dir}",
                    "-p",
                    "0",
                    "-q",
                ],
                capture_output=True,
                timeout=10,
            )
            if self.exists():
                logger.info(f"Generated CA certificate in {self.cert_dir}")
                return True
            else:
                logger.error(f"Failed to generate certificate: {result.stderr.decode()}")
                return False
        except subprocess.TimeoutExpired:
            return self.exists()
        except Exception:
            logger.exception("Failed to generate CA cert")
            return False

    def ensure_cer_exists(self) -> bool:
        """Ensure DER format certificate exists (convert from PEM if needed)."""
        if self.cert_cer.exists():
            return True

        if not self.cert_pem.exists() and not self.ensure_exists():
            return False

        try:
            # Read PEM and extract base64 content
            pem_data = self.cert_pem.read_text(encoding="utf-8")
            lines = pem_data.strip().split("\n")
            b64_data = "".join(line for line in lines if not line.startswith("-----"))

            der_data = base64.b64decode(b64_data)
            self.cert_cer.write_bytes(der_data)
            logger.info(f"Created DER certificate from PEM: {self.cert_cer}")
            return True

        except Exception:
            logger.exception("Failed to create DER certificate")
            return False

    def is_installed(self) -> bool:
        """Check if certificate is installed in Windows Root store."""
        if sys.platform != "win32" or not shutil.which("certutil"):
            return True if sys.platform != "win32" else False

        try:
            result = subprocess.run(
                ["certutil", "-store", "Root"],
                capture_output=True,
                timeout=10,
            )
            return "mitmproxy" in result.stdout.decode(errors="replace").lower()
        except Exception:
            return False

    def get_installed_cert_hash(self) -> str | None:
        """Get the SHA1 hash of the installed mitmproxy certificate."""
        if sys.platform != "win32" or not shutil.which("certutil"):
            return None

        try:
            result = subprocess.run(
                ["certutil", "-store", "Root"],
                capture_output=True,
                timeout=10,
            )

            lines = result.stdout.decode(errors="replace").split("\n")
            in_mitmproxy_block = False
            cert_hash = None

            for _i, line in enumerate(lines):
                # Look for mitmproxy in Issuer or Subject
                if "mitmproxy" in line.lower():
                    in_mitmproxy_block = True
                    continue

                if in_mitmproxy_block:
                    # Look for the hash within the next few lines
                    if "Cert Hash" in line and "sha1)" in line.lower():
                        parts = line.split("sha1)")
                        if len(parts) > 1:
                            cert_hash = parts[1].strip()
                            break
                    # If we hit the next certificate marker, stop looking
                    if "================ Certificate" in line:
                        break

            return cert_hash

        except Exception:
            return None

    def get_current_cert_hash(self) -> str | None:
        """Get the SHA1 hash of the current mitmproxy certificate."""
        if not self.cert_pem.exists() or not shutil.which("certutil"):
            return None

        try:
            result = subprocess.run(
                ["certutil", "-hashfile", str(self.cert_pem), "SHA1"],
                capture_output=True,
                timeout=10,
            )

            lines = result.stdout.decode(errors="replace").strip().split("\n")
            for line in lines:
                clean_line = line.replace(" ", "").strip()
                if len(clean_line) == 40 and all(c in "0123456789abcdefABCDEF" for c in clean_line):
                    return clean_line
            return None
        except Exception:
            return None

    def install_to_windows_store(self) -> tuple[bool, str]:
        """
        Install certificate to Windows Trusted Root AND Intermediate CA stores.

        For proper MITM proxy functionality, the certificate must be installed in:
        1. Root (Trusted Root Certification Authorities)
        2. CA (Intermediate Certification Authorities)

        Returns (success, message)
        """
        if sys.platform != "win32":
            return True, "Not Windows - no installation needed"

        if not self.ensure_cer_exists():
            return False, "Failed to create DER certificate"

        # Get the PEM hash before installation
        pem_hash = self.get_current_cert_hash()
        logger.info(f"Installing certificate with hash: {pem_hash}")

        try:
            # First, try to remove any existing mitmproxy certs to avoid duplicates
            subprocess.run(
                ["certutil", "-delstore", "Root", "mitmproxy"],
                capture_output=True,
                timeout=10,
            )
            subprocess.run(
                ["certutil", "-delstore", "CA", "mitmproxy"],
                capture_output=True,
                timeout=10,
            )

            # Install to Root store (Trusted Root Certification Authorities)
            result_root = subprocess.run(
                ["certutil", "-addstore", "-f", "Root", str(self.cert_cer)],
                capture_output=True,
                text=True,
                timeout=30,
            )

            # Install to CA store (Intermediate Certification Authorities)
            result_ca = subprocess.run(
                ["certutil", "-addstore", "-f", "CA", str(self.cert_cer)],
                capture_output=True,
                text=True,
                timeout=30,
            )

            if result_root.returncode == 0 or result_ca.returncode == 0:
                # Verify the installed cert matches
                time.sleep(0.5)  # Small delay for Windows to update store
                installed_hash = self.get_installed_cert_hash()
                logger.info(f"Installed certificate hash: {installed_hash}")

                if pem_hash and installed_hash:
                    # Compare hashes (normalize format)
                    pem_normalized = pem_hash.lower().replace(":", "").replace(" ", "")
                    installed_normalized = installed_hash.lower().replace(":", "").replace(" ", "")

                    if pem_normalized == installed_normalized:
                        logger.info("Certificate hash verification PASSED")
                        return True, "Certificate installed successfully (hash verified)"
                    else:
                        logger.warning(f"Hash mismatch: PEM={pem_hash}, Installed={installed_hash}")
                        return False, f"Hash mismatch - PEM: {pem_hash[:16]}..., Store: {installed_hash[:16]}..."

                logger.info("Certificate installed (hash verification skipped)")
                return True, "Certificate installed successfully"

            if "already exists" in result_root.stderr.lower() or "already exists" in result_root.stdout.lower():
                return True, "Certificate already installed"

            logger.warning(f"Installation failed: {result_root.stderr}")
            return False, f"Installation failed: {result_root.stderr}"

        except FileNotFoundError:
            return False, "certutil not found"
        except Exception as e:
            return False, str(e)

    def install_with_elevation(self) -> tuple[bool, str]:
        """
        Install certificate with administrator elevation to ALL required stores.

        Installs to:
        - Root/LocalMachine
        - CA/LocalMachine
        - Root/CurrentUser
        - CA/CurrentUser

        Returns (success, message)
        """
        if sys.platform != "win32":
            return True, "Not Windows - no installation needed"

        if not self.ensure_cer_exists():
            return False, "Failed to create DER certificate"

        try:
            fd, batch_path = tempfile.mkstemp(prefix="aitk_install_cert_elevated_", suffix=".bat")
            os.close(fd)
            batch_file = Path(batch_path)

            # Comprehensive installation to all stores
            batch_content = f'''@echo off
echo Installing AITK Certificate to all Windows stores...
echo.

REM Install to Local Machine stores (requires admin)
echo Installing to Root\\LocalMachine...
certutil -addstore -f "Root" "{self.cert_cer}"
echo.

echo Installing to CA\\LocalMachine...
certutil -addstore -f "CA" "{self.cert_cer}"
echo.

REM Install to Current User stores
echo Installing to Root\\CurrentUser...
certutil -addstore -user -f "Root" "{self.cert_cer}"
echo.

echo Installing to CA\\CurrentUser...
certutil -addstore -user -f "CA" "{self.cert_cer}"
echo.

echo Certificate installation complete!
echo.
echo IMPORTANT: Close ALL browser windows completely and restart.
echo.
pause
exit /b 0
'''
            batch_file.write_text(batch_content)

            # Start with elevation
            subprocess.Popen(
                [
                    "powershell",
                    "-Command",
                    f"Start-Process cmd -ArgumentList '/c','{batch_file}' -Verb RunAs -Wait",
                ],
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
            )

            # Don't wait for completion (user needs to interact with UAC)
            # Just check if process started successfully

            time.sleep(2)  # Give it time to show UAC prompt

            # Clean up batch file after delay
            def cleanup():
                time.sleep(30)
                with contextlib.suppress(BaseException):
                    batch_file.unlink()

            threading.Thread(target=cleanup, daemon=True).start()

            return True, "Certificate installation started (UAC prompt shown)"

        except Exception as e:
            return False, f"Elevation failed: {str(e)}"

    def install_to_python_certifi(self) -> bool:
        """Install certificate to Python's certifi bundle."""
        try:
            try:
                import certifi
            except ImportError:
                logger.warning("certifi package not installed. Skipping Python cert bundle update.")
                return False

            certifi_path = Path(certifi.where())

            cert_content = certifi_path.read_text(encoding="utf-8", errors="replace")
            if "mitmproxy" in cert_content:
                logger.info("Certificate already in certifi")
                return True

            mitm_cert = self.cert_pem.read_text(encoding="utf-8", errors="replace")
            with open(certifi_path, "a", encoding="utf-8") as f:
                f.write("\n\n# AITK: mitmproxy CA certificate\n")
                f.write(mitm_cert)

            logger.info(f"Added certificate to certifi: {certifi_path}")
            return True

        except Exception as e:
            logger.warning(f"Could not update certifi: {e}")
            return False

    def set_environment_variables(self) -> bool:
        """Set SSL environment variables for current session."""
        if not self.cert_pem.exists():
            return False

        cert_path = str(self.cert_pem.absolute())

        os.environ["SSL_CERT_FILE"] = cert_path
        os.environ["REQUESTS_CA_BUNDLE"] = cert_path
        os.environ["CURL_CA_BUNDLE"] = cert_path
        os.environ["NODE_EXTRA_CA_CERTS"] = cert_path

        logger.info("Set SSL environment variables")
        return True

    def install_all(self) -> dict[str, Any]:
        """
        Install certificate to all relevant locations.

        Returns status dict for each method.
        """
        results = {
            "windows_store": False,
            "python_certifi": False,
            "env_variables": False,
            "message": "",
            "cert_dir": str(self.cert_dir),
        }

        if not self.ensure_exists():
            results["message"] = "Failed to generate certificate"
            return results

        if sys.platform == "win32":
            success, msg = self.install_to_windows_store()
            results["windows_store"] = success
            if not success:
                results["message"] = msg

        results["python_certifi"] = self.install_to_python_certifi()
        results["env_variables"] = self.set_environment_variables()

        results["success"] = (
            results["windows_store"] or results["python_certifi"] or sys.platform != "win32"
        )

        if results["windows_store"]:
            results["message"] = "Certificate installed successfully"
        elif results["python_certifi"]:
            results["message"] = "Certificate added to Python (browser may still show warning)"
        elif sys.platform != "win32":
            results["message"] = "Certificate configured"
        else:
            results["message"] = "Certificate installation failed - try running as Administrator"

        return results

    def uninstall(self) -> bool:
        """Remove certificate from Windows store."""
        if sys.platform != "win32":
            return True

        try:
            subprocess.run(
                ["certutil", "-delstore", "Root", "mitmproxy"],
                capture_output=True,
            )
            logger.info("Removed certificate from Windows store")
            return True
        except Exception as e:
            logger.warning(f"Could not remove certificate: {e}")
            return False

    def status(self) -> dict[str, Any]:
        """Get comprehensive certificate status."""
        return {
            "cert_dir": str(self.cert_dir),
            "pem_exists": self.cert_pem.exists(),
            "cer_exists": self.cert_cer.exists(),
            "p12_exists": self.cert_p12.exists(),
            "key_exists": self.ca_key.exists(),
            "installed_in_store": self.is_installed() if sys.platform == "win32" else True,
            "cert_hash": self.get_current_cert_hash(),
            "installed_hash": self.get_installed_cert_hash(),
        }


def ensure_certificates() -> dict[str, Any]:
    """
    Ensure certificates are installed, install if needed.
    Returns status dict.
    """
    manager = CertificateManager()

    if manager.is_installed():
        return {
            "success": True,
            "already_installed": True,
            "message": "Certificate already installed",
            "cert_dir": str(manager.cert_dir),
        }

    return manager.install_all()


def main():
    """CLI entry point."""
    parser = argparse.ArgumentParser(description="AITK Certificate Manager")
    parser.add_argument("--check", action="store_true", help="Check if installed")
    parser.add_argument("--install", action="store_true", help="Install certificate")
    parser.add_argument("--uninstall", action="store_true", help="Uninstall certificate")
    parser.add_argument("--status", action="store_true", help="Show detailed status")
    parser.add_argument("--auto", action="store_true", help="Auto-install if needed")

    args = parser.parse_args()

    manager = CertificateManager()

    if args.check:
        installed = manager.is_installed()
        print(f"Certificate installed: {'Yes' if installed else 'No'}")
        return 0 if installed else 1

    if args.install:
        print("Installing certificate...")
        results = manager.install_all()

        print(f"\nCertificate directory: {results['cert_dir']}")
        if sys.platform == "win32":
            print(f"  Windows Store: {'OK' if results['windows_store'] else 'FAILED'}")
        print(f"  Python certifi: {'OK' if results['python_certifi'] else 'FAILED'}")
        print(f"  Env variables: {'OK' if results['env_variables'] else 'FAILED'}")
        print(f"\n{results['message']}")

        return 0 if results["success"] else 1

    if args.uninstall:
        print("Uninstalling certificate...")
        success = manager.uninstall()
        print("Done" if success else "Failed")
        return 0 if success else 1

    if args.auto:
        print("Checking certificates...")
        results = ensure_certificates()

        if results.get("already_installed"):
            print("Certificate already installed")
        elif results["success"]:
            print(f"Certificate installed: {results['message']}")
        else:
            print(f"Warning: {results['message']}")

        return 0 if results["success"] else 1

    if args.status:
        status = manager.status()
        print("AITK Certificate Status")
        print("=" * 50)
        print(f"Certificate directory: {status['cert_dir']}")
        print(f"PEM certificate: {'exists' if status['pem_exists'] else 'missing'}")
        print(f"DER certificate: {'exists' if status['cer_exists'] else 'missing'}")
        print(f"PKCS#12 cert:    {'exists' if status['p12_exists'] else 'missing'}")
        print(f"CA private key:  {'exists' if status['key_exists'] else 'missing'}")
        if sys.platform == "win32":
            print(f"In Windows store: {'Yes' if status['installed_in_store'] else 'No'}")
        if status["cert_hash"]:
            print(f"Certificate hash: {status['cert_hash']}")
        return 0

    print("AITK Certificate Manager")
    print("=" * 50)
    print(f"Certificate directory: {manager.cert_dir}")
    print(f"PEM exists: {manager.cert_pem.exists()}")
    print(f"Installed in Windows: {'Yes' if manager.is_installed() else 'No'}")
    print()
    print("Commands:")
    print("  --check      Check if certificate is installed")
    print("  --install    Install certificate")
    print("  --uninstall  Remove certificate")
    print("  --status     Show detailed status")
    print("  --auto       Auto-install if needed")

    return 0


if __name__ == "__main__":
    sys.exit(main())
