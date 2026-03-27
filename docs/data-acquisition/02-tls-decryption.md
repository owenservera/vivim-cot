# 02 - TLS Decryption

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Overview

TLS decryption is the second stage of the data acquisition pipeline. This component decrypts HTTPS traffic using a local Certificate Authority (CA), allowing inspection of encrypted AI conversations before re-encrypting and forwarding them to the destination.

### Purpose

- **Decrypt** HTTPS traffic from user applications
- **Inspect** plain text HTTP requests and responses
- **Re-encrypt** traffic before forwarding to destination
- **Maintain trust** with locally-installed CA certificate

### Key Characteristics

| Characteristic | Description |
|----------------|-------------|
| **Transparency** | Applications see valid TLS connection |
| **Security** | Private key never leaves local machine |
| **Compatibility** | Supports TLS 1.0 - 1.3, HTTP/2 |
| **Performance** | 5-15ms decryption overhead |

---

## Architecture

### TLS Interception Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                      TLS INTERCEPTION FLOW                          │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  Client                          AITK Proxy                    Server
│    │                                 │                              │
│    │  1. ClientHello                 │                              │
│    │────────────────────────────────▶│                              │
│    │                                 │                              │
│    │  2. Generate fake cert          │                              │
│    │     (signed by mitmproxy CA)    │                              │
│    │                                 │                              │
│    │  3. ServerHello + Certificate   │                              │
│    │◀────────────────────────────────│                              │
│    │     (fake cert for target)      │                              │
│    │                                 │                              │
│    │  4. TLS Handshake               │                              │
│    │◀───────────────────────────────▶│                              │
│    │     (Client ↔ Proxy)            │                              │
│    │                                 │                              │
│    │                                 │  5. Separate TLS Handshake   │
│    │                                 │─────────────────────────────▶│
│    │                                 │     (Proxy ↔ Server)         │
│    │                                 │                              │
│    │  6. Encrypted Application Data  │                              │
│    │◀───────────────────────────────▶│                              │
│    │     (Client ↔ Proxy)            │     (Proxy ↔ Server)         │
│    │                                 │─────────────────────────────▶│
│    │                                 │                              │
│    │  7. Decrypted HTTP              │                              │
│    │                                 │──▶ Classifier                │
│    │                                 │                              │
│    │                                 │  8. Re-encrypted             │
│    │◀────────────────────────────────│                              │
│    │                                 │                              │
│    ▼                                 ▼                              ▼
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Certificate Chain

```
┌─────────────────────────────────────────────────────────────────────┐
│                     CERTIFICATE CHAIN OF TRUST                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Root: mitmproxy CA                                         │   │
│  │  ───────────────────                                        │   │
│  │  Subject: CN=mitmproxy                                      │   │
│  │  Issuer: CN=mitmproxy                                       │   │
│  │  Valid: 10 years                                            │   │
│  │  Location: ~/.mitmproxy/mitmproxy-ca-cert.pem               │   │
│  │  Trust: Installed in OS trust store                         │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              │ Signs                                │
│                              ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Leaf: Fake Certificate (per-domain)                        │   │
│  │  ─────────────────────────────                              │   │
│  │  Subject: CN=api.openai.com                                 │   │
│  │  Issuer: CN=mitmproxy                                       │   │
│  │  Valid: Match server cert validity                          │   │
│  │  Generated: On-the-fly for each domain                      │   │
│  │  Trust: Derived from mitmproxy CA trust                     │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              │ Presented to                         │
│                              ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Client Application                                         │   │
│  │  ─────────────────                                          │   │
│  │  • Validates cert chain                                     │   │
│  │  • Finds mitmproxy CA in trust store                        │   │
│  │  • Accepts as valid                                         │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Certificate Management

### CA Certificate Generation

**mitmproxy Auto-Generation:**

```python
"""
mitmproxy automatically generates CA certificate on first run.

Location:
- Linux/macOS: ~/.mitmproxy/mitmproxy-ca-cert.pem
- Windows: %USERPROFILE%\.mitmproxy\mitmproxy-ca-cert.pem

Files generated:
- mitmproxy-ca-cert.pem: CA certificate (PEM format)
- mitmproxy-ca-cert.cer: CA certificate (DER format, Windows)
- mitmproxy-ca-cert.p12: CA certificate (PKCS#12 format)
- mitmproxy-ca.pem: CA private key (PEM format)
"""

import subprocess
import sys
from pathlib import Path

def ensure_mitmproxy_certs(cert_dir: Path = None) -> bool:
    """
    Ensure mitmproxy CA certificates exist.
    
    If missing, run mitmproxy briefly to generate them.
    """
    if cert_dir is None:
        cert_dir = Path.home() / ".mitmproxy"
    
    cert_pem = cert_dir / "mitmproxy-ca-cert.pem"
    key_pem = cert_dir / "mitmproxy-ca.pem"
    
    # Check if already exist
    if cert_pem.exists() and key_pem.exists():
        return True
    
    # Create directory
    cert_dir.mkdir(parents=True, exist_ok=True)
    
    # Run mitmproxy briefly to generate certs
    try:
        result = subprocess.run(
            [
                sys.executable, "-m", "mitmproxy.tools.main",
                "--set", f"confdir={cert_dir}",
                "-p", "0",  # Port 0 = don't listen
                "-q",       # Quiet mode
            ],
            capture_output=True,
            timeout=10,
        )
        
        return cert_pem.exists() and key_pem.exists()
        
    except subprocess.TimeoutExpired:
        # Timeout is expected (mitmproxy runs until killed)
        return cert_pem.exists() and key_pem.exists()
    except Exception as e:
        print(f"Failed to generate certs: {e}")
        return False
```

### Certificate Installation (Windows)

```python
import subprocess
import base64
from pathlib import Path
from typing import Tuple

class WindowsCertificateInstaller:
    """
    Install CA certificate to Windows certificate stores.
    
    Required stores:
    1. Root (Trusted Root Certification Authorities)
    2. CA (Intermediate Certification Authorities)
    
    Installation to both stores ensures maximum compatibility.
    """
    
    def __init__(self, cert_dir: Path = None):
        self.cert_dir = cert_dir or Path.home() / ".mitmproxy"
        self.cert_pem = self.cert_dir / "mitmproxy-ca-cert.pem"
        self.cert_cer = self.cert_dir / "mitmproxy-ca-cert.cer"
    
    def ensure_der_certificate(self) -> bool:
        """
        Ensure DER format certificate exists.
        
        Windows certutil works with DER format, not PEM.
        Convert PEM to DER by extracting base64 content.
        """
        if self.cert_cer.exists():
            return True
        
        if not self.cert_pem.exists():
            return False
        
        try:
            # Read PEM file
            pem_data = self.cert_pem.read_text()
            
            # Extract base64 content (remove headers)
            lines = [
                line for line in pem_data.strip().split("\n")
                if not line.startswith("-----")
            ]
            b64_data = "".join(lines)
            
            # Decode base64 to binary DER
            der_data = base64.b64decode(b64_data)
            
            # Write DER file
            self.cert_cer.write_bytes(der_data)
            
            return True
            
        except Exception as e:
            print(f"Failed to create DER cert: {e}")
            return False
    
    def install_to_store(self, store_name: str) -> Tuple[bool, str]:
        """
        Install certificate to specified Windows certificate store.
        
        Args:
            store_name: Store name ("Root" or "CA")
        
        Command:
        certutil -addstore -f "Root" mitmproxy-ca-cert.cer
        
        Stores:
        - Root: Trusted Root Certification Authorities
        - CA: Intermediate Certification Authorities
        """
        if not self.ensure_der_certificate():
            return False, "DER certificate not found"
        
        try:
            result = subprocess.run(
                [
                    "certutil",
                    "-addstore",
                    "-f",       # Force overwrite
                    store_name,
                    str(self.cert_cer),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            
            if result.returncode == 0:
                return True, f"Installed to {store_name} store"
            
            # Check for "already exists" message
            if "already exists" in result.stderr.lower():
                return True, f"Certificate already in {store_name} store"
            
            return False, f"certutil failed: {result.stderr}"
            
        except FileNotFoundError:
            return False, "certutil not found"
        except Exception as e:
            return False, f"Installation failed: {e}"
    
    def install_to_all_stores(self) -> dict:
        """
        Install certificate to all required Windows stores.
        
        Returns status for each store.
        """
        results = {
            "root_local_machine": False,
            "ca_local_machine": False,
            "root_current_user": False,
            "ca_current_user": False,
        }
        
        # Local Machine stores (requires admin)
        results["root_local_machine"], msg1 = self.install_to_store("Root")
        results["ca_local_machine"], msg2 = self.install_to_store("CA")
        
        # Current User stores (no admin required)
        try:
            result_user_root = subprocess.run(
                [
                    "certutil",
                    "-addstore",
                    "-user",  # Current user store
                    "-f",
                    "Root",
                    str(self.cert_cer),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            results["root_current_user"] = result_user_root.returncode == 0
            
            result_user_ca = subprocess.run(
                [
                    "certutil",
                    "-addstore",
                    "-user",
                    "-f",
                    "CA",
                    str(self.cert_cer),
                ],
                capture_output=True,
                text=True,
                timeout=30,
            )
            results["ca_current_user"] = result_user_ca.returncode == 0
            
        except Exception:
            pass
        
        return results
    
    def is_installed(self) -> bool:
        """
        Check if certificate is installed in Root store.
        
        Command:
        certutil -store Root
        
        Searches for "mitmproxy" in certificate list.
        """
        try:
            result = subprocess.run(
                ["certutil", "-store", "Root"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            
            return "mitmproxy" in result.stdout.lower()
            
        except Exception:
            return False
    
    def get_installed_cert_hash(self) -> str:
        """
        Get SHA1 hash of installed mitmproxy certificate.
        
        Used to verify installed cert matches our file.
        """
        try:
            result = subprocess.run(
                ["certutil", "-store", "Root"],
                capture_output=True,
                text=True,
                timeout=10,
            )
            
            lines = result.stdout.split("\n")
            in_mitmproxy_block = False
            
            for i, line in enumerate(lines):
                if "mitmproxy" in line.lower():
                    in_mitmproxy_block = True
                    continue
                
                if in_mitmproxy_block:
                    if "Cert Hash" in line and "sha1)" in line.lower():
                        parts = line.split("sha1)")
                        if len(parts) > 1:
                            return parts[1].strip()
                    if "================ Certificate" in line:
                        break
            
            return ""
            
        except Exception:
            return ""
    
    def uninstall(self) -> bool:
        """
        Remove certificate from Windows stores.
        
        Command:
        certutil -delstore Root mitmproxy
        """
        stores = ["Root", "CA"]
        success = True
        
        for store in stores:
            try:
                subprocess.run(
                    ["certutil", "-delstore", store, "mitmproxy"],
                    capture_output=True,
                )
            except Exception:
                success = False
        
        return success
```

### Certificate Installation (Linux)

```python
import subprocess
from pathlib import Path
from typing import Tuple

class LinuxCertificateInstaller:
    """
    Install CA certificate to Linux trust stores.
    
    Distribution-specific paths and commands:
    - Debian/Ubuntu: /usr/local/share/ca-certificates/
    - RHEL/CentOS: /etc/pki/ca-trust/source/anchors/
    - Arch: /etc/ca-certificates/trust-source/anchors/
    """
    
    def __init__(self, cert_dir: Path = None):
        self.cert_dir = cert_dir or Path.home() / ".mitmproxy"
        self.cert_pem = self.cert_dir / "mitmproxy-ca-cert.pem"
    
    def install(self) -> Tuple[bool, str]:
        """Install certificate to system trust store."""
        if not self.cert_pem.exists():
            return False, "CA certificate not found"
        
        # Detect distribution
        distro = self._detect_distro()
        
        if distro == "debian":
            return self._install_debian()
        elif distro == "rhel":
            return self._install_rhel()
        elif distro == "arch":
            return self._install_arch()
        else:
            return False, f"Unsupported distribution: {distro}"
    
    def _detect_distro(self) -> str:
        """Detect Linux distribution."""
        try:
            with open("/etc/os-release") as f:
                content = f.read().lower()
            
            if "ubuntu" in content or "debian" in content:
                return "debian"
            elif "rhel" in content or "centos" in content or "fedora" in content:
                return "rhel"
            elif "arch" in content:
                return "arch"
            else:
                return "unknown"
        except Exception:
            return "unknown"
    
    def _install_debian(self) -> Tuple[bool, str]:
        """Install on Debian/Ubuntu."""
        try:
            import shutil
            
            # Copy cert to ca-certificates directory
            dest = Path("/usr/local/share/ca-certificates/mitmproxy.crt")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.cert_pem, dest)
            
            # Update CA certificates
            result = subprocess.run(
                ["update-ca-certificates"],
                capture_output=True,
                text=True,
            )
            
            if result.returncode == 0:
                return True, "Certificate installed (Debian/Ubuntu)"
            else:
                return False, f"update-ca-certificates failed: {result.stderr}"
                
        except Exception as e:
            return False, f"Installation failed: {e}"
    
    def _install_rhel(self) -> Tuple[bool, str]:
        """Install on RHEL/CentOS/Fedora."""
        try:
            import shutil
            
            # Copy cert to anchors directory
            dest = Path("/etc/pki/ca-trust/source/anchors/mitmproxy.pem")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.cert_pem, dest)
            
            # Update trust
            result = subprocess.run(
                ["update-ca-trust", "extract"],
                capture_output=True,
                text=True,
            )
            
            if result.returncode == 0:
                return True, "Certificate installed (RHEL/CentOS)"
            else:
                return False, f"update-ca-trust failed: {result.stderr}"
                
        except Exception as e:
            return False, f"Installation failed: {e}"
    
    def _install_arch(self) -> Tuple[bool, str]:
        """Install on Arch Linux."""
        try:
            import shutil
            
            # Copy cert to trust-source directory
            dest = Path("/etc/ca-certificates/trust-source/anchors/mitmproxy.pem")
            dest.parent.mkdir(parents=True, exist_ok=True)
            shutil.copy2(self.cert_pem, dest)
            
            # Update trust
            result = subprocess.run(
                ["trust", "extract-compat"],
                capture_output=True,
                text=True,
            )
            
            return True, "Certificate installed (Arch)"
            
        except Exception as e:
            return False, f"Installation failed: {e}"
    
    def is_installed(self) -> bool:
        """Check if certificate is in system trust store."""
        # Check common locations
        paths = [
            Path("/usr/local/share/ca-certificates/mitmproxy.crt"),
            Path("/etc/pki/ca-trust/source/anchors/mitmproxy.pem"),
            Path("/etc/ca-certificates/trust-source/anchors/mitmproxy.pem"),
        ]
        
        return any(p.exists() for p in paths)
```

---

## TLS Interception Configuration

### mitmproxy Options

```python
"""
Configure mitmproxy for optimal TLS interception.

Key options:
- ssl_insecure: Don't verify server certificates (for development)
- upstream_cert: Connect to upstream server to load cert information
- certs: Certificate configuration
"""

from mitmproxy import ctx, options

def configure_mitmproxy():
    """Configure mitmproxy options."""
    
    opts = options.Options()
    
    # Basic proxy settings
    opts.listen_port = 8080
    opts.listen_host = "127.0.0.1"
    
    # SSL/TLS settings
    opts.ssl_insecure = True      # Don't verify server certs
    opts.upstream_cert = True     # Load upstream cert info
    opts.verify_upstream_cert = False  # Don't verify upstream
    
    # Certificate settings
    opts.confdir = str(Path.home() / ".mitmproxy")
    
    # Performance settings
    opts.http2 = True             # Enable HTTP/2
    opts.websockets = True        # Enable WebSocket support
    
    # Logging
    opts.mode = "quiet"           # Reduce logging
    
    return opts
```

### Custom Certificate Generation

```python
"""
Generate custom certificates for specific domains.

Use case: Long-running tests, consistent cert fingerprints
"""

from cryptography import x509
from cryptography.x509.oid import NameOID
from cryptography.hazmat.primitives import hashes, serialization
from cryptography.hazmat.primitives.asymmetric import rsa
from datetime import datetime, timedelta
import ipaddress

def generate_domain_cert(
    domain: str,
    ca_cert: x509.Certificate,
    ca_key: rsa.RSAPrivateKey,
    validity_days: int = 365,
) -> tuple:
    """
    Generate a domain-specific certificate signed by CA.
    
    Args:
        domain: Domain name (e.g., "api.openai.com")
        ca_cert: CA certificate
        ca_key: CA private key
        validity_days: Certificate validity period
    
    Returns:
        (cert_pem, key_pem)
    """
    # Generate private key
    key = rsa.generate_private_key(
        public_exponent=65537,
        key_size=2048,
    )
    
    # Build certificate
    subject = issuer = x509.Name([
        x509.NameAttribute(NameOID.COUNTRY_NAME, "US"),
        x509.NameAttribute(NameOID.STATE_OR_PROVINCE_NAME, "CA"),
        x509.NameAttribute(NameOID.LOCALITY_NAME, "San Francisco"),
        x509.NameAttribute(NameOID.ORGANIZATION_NAME, "mitmproxy"),
        x509.NameAttribute(NameOID.COMMON_NAME, domain),
    ])
    
    cert = (
        x509.CertificateBuilder()
        .subject_name(subject)
        .issuer_name(issuer)
        .public_key(key.public_key())
        .serial_number(x509.random_serial_number())
        .not_valid_before(datetime.utcnow())
        .not_valid_after(datetime.utcnow() + timedelta(days=validity_days))
        .add_extension(
            x509.SubjectAlternativeName([x509.DNSName(domain)]),
            critical=False,
        )
        .add_extension(
            x509.BasicConstraints(ca=False, path_length=None),
            critical=True,
        )
        .sign(ca_key, hashes.SHA256())
    )
    
    # Serialize to PEM
    cert_pem = cert.public_bytes(serialization.Encoding.PEM)
    key_pem = key.private_bytes(
        encoding=serialization.Encoding.PEM,
        format=serialization.PrivateFormat.TraditionalOpenSSL,
        encryption_algorithm=serialization.NoEncryption(),
    )
    
    return cert_pem, key_pem
```

---

## Error Handling

### Common TLS Errors

| Error | Cause | Solution |
|-------|-------|----------|
| **Certificate Not Trusted** | CA not installed | Install CA to trust store |
| **Handshake Failed** | Protocol mismatch | Enable TLS 1.2+ |
| **Cipher Suite Error** | Unsupported cipher | Update OpenSSL |
| **HTTP/2 Error** | ALPN negotiation failed | Enable HTTP/2 in mitmproxy |
| **Certificate Expired** | Old CA certificate | Regenerate CA |

### Error Recovery

```python
class TLSInterceptionErrorHandler:
    """Handle TLS interception errors."""
    
    def handle_cert_not_trusted(self, domain: str):
        """Handle certificate trust errors."""
        print(f"Certificate for {domain} not trusted")
        print("Please install the CA certificate:")
        print("  aitk certs --install")
    
    def handle_handshake_failed(self, error: str):
        """Handle TLS handshake failures."""
        print(f"TLS handshake failed: {error}")
        print("Possible solutions:")
        print("  1. Update mitmproxy: pip install -U mitmproxy")
        print("  2. Enable ssl_insecure mode")
        print("  3. Check firewall/antivirus interference")
    
    def handle_http2_error(self):
        """Handle HTTP/2 negotiation failures."""
        print("HTTP/2 negotiation failed")
        print("Falling back to HTTP/1.1")
        # mitmproxy handles this automatically
```

---

## Security Considerations

### Trust Model

```
┌─────────────────────────────────────────────────────────────────────┐
│                      TLS INTERCEPTION SECURITY                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  TRUST BOUNDARIES:                                                  │
│                                                                     │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  TRUSTED: Local Machine                                     │   │
│  │  ─────────────────────────────                              │   │
│  │  • mitmproxy process                                        │   │
│  │  • CA private key (stored locally)                          │   │
│  │  • Generated certificates                                   │   │
│  │  • Decrypted traffic                                        │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              │ TLS                                  │
│                              ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  SEMI-TRUSTED: Network Path                                 │   │
│  │  ─────────────────────                                      │   │
│  │  • Re-encrypted traffic                                     │   │
│  │  • Standard TLS to server                                   │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                              │                                      │
│                              ▼                                      │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  EXTERNAL: AI Provider Servers                              │   │
│  │  ─────────────────────────────                              │   │
│  │  • Standard TLS termination                                 │   │
│  │  • No special trust requirements                            │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
│  SECURITY GUARANTEES:                                               │
│  • CA private key never leaves local machine                       │
│  • Decrypted traffic never leaves local machine                    │
│  • Generated certs only valid for MITM proxy                       │
│  • No persistent storage of decrypted data                         │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Best Practices

1. **Local Binding Only**: Proxy listens on 127.0.0.1 only
2. **No Remote Access**: Never expose proxy to network
3. **CA Protection**: Restrict access to CA private key
4. **Minimal Logging**: Don't log sensitive decrypted data
5. **Regular Rotation**: Regenerate CA periodically

---

## Testing

### Certificate Verification

```python
import ssl
import socket
from pathlib import Path

def test_certificate_installation():
    """Verify CA certificate is properly installed."""
    
    # Test 1: Check file exists
    cert_pem = Path.home() / ".mitmproxy/mitmproxy-ca-cert.pem"
    assert cert_pem.exists(), "CA certificate file missing"
    
    # Test 2: Check installed in store (Windows)
    import subprocess
    result = subprocess.run(
        ["certutil", "-store", "Root"],
        capture_output=True,
        text=True,
    )
    assert "mitmproxy" in result.stdout.lower(), "CA not in Windows store"
    
    # Test 3: Test HTTPS interception
    import requests
    
    # Configure proxy
    proxies = {"https": "http://127.0.0.1:8080"}
    
    # Make request
    response = requests.get(
        "https://httpbin.org/ip",
        proxies=proxies,
        timeout=10,
    )
    
    assert response.status_code == 200, "HTTPS request failed"
    
    print("✓ All certificate tests passed")
```

---

## References

- [Pipeline Overview](./00-pipeline-overview.md)
- [Traffic Interception](./01-traffic-interception.md)
- [Certificate Manager](../components/certificate-manager.md)
- [mitmproxy Documentation](https://docs.mitmproxy.org/)
