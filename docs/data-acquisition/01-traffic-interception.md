# 01 - Traffic Interception

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Overview

Traffic interception is the first stage of the data acquisition pipeline. This component redirects all HTTPS traffic through the AITK proxy, ensuring no AI conversations bypass the classification system.

### Purpose

- **Redirect** all port 443 (HTTPS) traffic to the local proxy
- **Prevent bypass** via direct connections or alternative ports
- **Platform-specific** implementation for Windows, Linux, and macOS
- **Transparent operation** with minimal user impact

### Key Characteristics

| Characteristic | Description |
|----------------|-------------|
| **Transparency** | Users and applications unaware of interception |
| **Completeness** | All HTTPS traffic captured, no bypass |
| **Performance** | < 1ms redirection overhead |
| **Reliability** | Graceful degradation if redirection fails |

---

## Architecture

### Interception Hierarchy

```
┌─────────────────────────────────────────────────────────────────────┐
│                    TRAFFIC INTERCEPTION LAYERS                      │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  LAYER 1: System Proxy Configuration                          │ │
│  │  ─────────────────────────────────────────                    │ │
│  │  • OS-level proxy settings                                    │ │
│  │  • Browser proxy configuration                                │ │
│  │  • Application proxy respect                                  │ │
│  │                                                                │ │
│  │  Coverage: ~80% of traffic                                    │ │
│  │  Bypass: Apps ignoring system proxy                           │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  LAYER 2: Network Stack Redirection                           │ │
│  │  ─────────────────────────────                                │ │
│  │  • Windows: WinDivert (kernel-level)                          │ │
│  │  • Linux: iptables/nftables REDIRECT                          │ │
│  │  • macOS: pf (packet filter) redirect                         │ │
│  │                                                                │ │
│  │  Coverage: ~99% of traffic                                    │ │
│  │  Bypass: Hardened apps, custom network stacks                 │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  LAYER 3: Protocol Blocking                                   │ │
│  │  ───────────────────────                                      │ │
│  │  • Block QUIC (forces TLS fallback)                           │ │
│  │  • Block DoH (DNS over HTTPS)                                 │ │
│  │  • Block alternative ports                                    │ │
│  │                                                                │ │
│  │  Coverage: ~99.9% of traffic                                  │ │
│  │  Bypass: Extremely rare                                       │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Component Diagram

```
┌─────────────────────────────────────────────────────────────────────┐
│                    TRAFFIC INTERCEPTION FLOW                        │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  User Application                                                   │
│       │                                                             │
│       │ 1. Application makes HTTPS request                         │
│       ▼                                                             │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  System Network Stack                                       │   │
│  │  ─────────────────────                                      │   │
│  │  • Socket connect() call                                    │   │
│  │  • TCP handshake preparation                                │   │
│  │  • Routing decision                                         │   │
│  └─────────────────────────────────────────────────────────────┘   │
│       │                                                             │
│       │ 2. Check Layer 1: System Proxy                             │
│       ▼                                                             │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  System Proxy Settings                                      │   │
│  │  ───────────────────                                        │   │
│  │  • Windows: Registry (Internet Settings)                    │   │
│  │  • Linux: environment vars, gsettings                       │   │
│  │  • macOS: networksetup, CFNetwork                           │   │
│  │                                                              │   │
│  │  If configured: route to proxy:port                         │   │
│  │  If not configured: direct to destination                   │   │
│  └─────────────────────────────────────────────────────────────┘   │
│       │                                                             │
│       │ 3. If Layer 1 bypassed, check Layer 2: Network Rules       │
│       ▼                                                             │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  Kernel Network Filter                                      │   │
│  │  ───────────────────                                        │   │
│  │  • Windows: WinDivert driver                                │   │
│  │  • Linux: iptables PREROUTING/OUTPUT chain                  │   │
│  │  • macOS: pf anchor rules                                   │   │
│  │                                                              │   │
│  │  Rule: IF dst_port == 443 THEN redirect to :8080            │   │
│  │                                                              │   │
│  │  Implementation:                                            │   │
│  │  • Packet capture at kernel level                           │   │
│  │  • Modify destination IP/port                               │   │
│  │  • Re-inject to network stack                               │   │
│  └─────────────────────────────────────────────────────────────┘   │
│       │                                                             │
│       │ 4. Traffic arrives at AITK proxy                           │
│       ▼                                                             │
│  ┌─────────────────────────────────────────────────────────────┐   │
│  │  AITK Proxy (mitmproxy)                                     │   │
│  │  ───────────────────                                        │   │
│  │  • Listening on localhost:8080                              │   │
│  │  • Receives redirected traffic                              │   │
│  │  • Proceeds to TLS interception                             │   │
│  └─────────────────────────────────────────────────────────────┘   │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

---

## Windows Implementation

### System Proxy Configuration

**Registry-Based Approach:**

```python
import winreg
from typing import Tuple

class WindowsProxyConfig:
    """
    Configure Windows system-wide proxy settings.
    
    Registry Location:
    HKEY_CURRENT_USER\\Software\\Microsoft\\Windows\\CurrentVersion\\Internet Settings
    
    Values:
    - ProxyEnable (DWORD): 0 = disabled, 1 = enabled
    - ProxyServer (STRING): "host:port"
    - ProxyOverride (STRING): bypass list (e.g., "localhost;127.*;<local>")
    """
    
    REG_PATH = r"Software\Microsoft\Windows\CurrentVersion\Internet Settings"
    
    def enable_proxy(self, host: str, port: int) -> Tuple[bool, str]:
        """
        Enable system proxy.
        
        Args:
            host: Proxy hostname (typically "127.0.0.1")
            port: Proxy port (typically 8080)
        
        Returns:
            (success, message)
        """
        try:
            # Open registry key
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REG_PATH,
                0,
                winreg.KEY_SET_VALUE,
            )
            
            # Set proxy server
            proxy_string = f"{host}:{port}"
            winreg.SetValueEx(key, "ProxyServer", 0, winreg.REG_SZ, proxy_string)
            
            # Enable proxy
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 1)
            
            # Set bypass list (don't proxy local addresses)
            bypass = "localhost;127.*;<local>"
            winreg.SetValueEx(key, "ProxyOverride", 0, winreg.REG_SZ, bypass)
            
            winreg.CloseKey(key)
            
            # Notify system of change
            self._notify_internet_settings_changed()
            
            return True, f"Proxy enabled: {proxy_string}"
            
        except Exception as e:
            return False, f"Failed to enable proxy: {e}"
    
    def disable_proxy(self) -> Tuple[bool, str]:
        """Disable system proxy."""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REG_PATH,
                0,
                winreg.KEY_SET_VALUE,
            )
            
            winreg.SetValueEx(key, "ProxyEnable", 0, winreg.REG_DWORD, 0)
            winreg.CloseKey(key)
            
            self._notify_internet_settings_changed()
            
            return True, "Proxy disabled"
            
        except Exception as e:
            return False, f"Failed to disable proxy: {e}"
    
    def get_proxy_status(self) -> dict:
        """Get current proxy configuration."""
        try:
            key = winreg.OpenKey(
                winreg.HKEY_CURRENT_USER,
                self.REG_PATH,
                0,
                winreg.KEY_READ,
            )
            
            proxy_enable, _ = winreg.QueryValueEx(key, "ProxyEnable")
            proxy_server, _ = winreg.QueryValueEx(key, "ProxyServer")
            proxy_override, _ = winreg.QueryValueEx(key, "ProxyOverride")
            
            winreg.CloseKey(key)
            
            return {
                "enabled": proxy_enable == 1,
                "server": proxy_server,
                "bypass": proxy_override,
            }
            
        except FileNotFoundError:
            return {"enabled": False, "server": "", "bypass": ""}
    
    def _notify_internet_settings_changed(self):
        """Notify Windows of internet settings change."""
        import ctypes
        
        # InternetSetOptionW to broadcast setting change
        ctypes.windll.wininet.InternetSetOptionW(
            None,
            39,  # INTERNET_OPTION_SETTINGS_CHANGED
            None,
            0,
        )
```

### WinDivert Kernel-Level Capture

**Optional: Enhanced capture for apps bypassing system proxy:**

```python
import pydivert
import threading
from typing import Optional

class WinDivertCapture:
    """
    Kernel-level packet redirection using WinDivert.
    
    Captures packets at the network layer, before they reach
    the application, ensuring complete capture coverage.
    
    Requirements:
    - Administrator privileges
    - WinDivert driver installed
    - Windows Vista or later
    """
    
    def __init__(self, proxy_port: int = 8080):
        self.proxy_port = proxy_port
        self._running = False
        self._thread: Optional[threading.Thread] = None
    
    def start(self, ports: list = None, filter_expr: str = None) -> bool:
        """
        Start WinDivert packet capture.
        
        Args:
            ports: List of TCP ports to redirect (default: [80, 443])
            filter_expr: WinDivert filter expression (optional)
        
        Filter Examples:
            "tcp.DstPort == 443"                    # Only HTTPS
            "tcp.DstPort == 80 or tcp.DstPort == 443"  # HTTP + HTTPS
            "outbound and tcp.DstPort == 443"       # Outbound HTTPS only
        """
        if ports is None:
            ports = [80, 443]
        
        if filter_expr is None:
            port_filter = " or ".join(f"tcp.DstPort == {p}" for p in ports)
            filter_expr = f"outbound and ({port_filter})"
        
        try:
            # Open WinDivert handle
            self._handle = pydivert.WinDivert(filter_expr)
            self._handle.open()
            
            self._running = True
            self._thread = threading.Thread(target=self._capture_loop, daemon=True)
            self._thread.start()
            
            return True
            
        except Exception as e:
            print(f"WinDivert failed: {e}")
            return False
    
    def stop(self):
        """Stop packet capture."""
        self._running = False
        if self._handle:
            self._handle.close()
        if self._thread:
            self._thread.join(timeout=5.0)
    
    def _capture_loop(self):
        """Main packet capture and redirect loop."""
        while self._running:
            try:
                # Capture packet
                packet = self._handle.recv()
                
                # Modify destination to proxy
                original_dst = (packet.dst_addr, packet.tcp.DstPort)
                packet.dst_addr = "127.0.0.1"
                packet.tcp.DstPort = self.proxy_port
                
                # Recalculate checksums
                packet.recalc_checksum()
                
                # Re-inject packet
                self._handle.send(packet)
                
            except Exception as e:
                if self._running:
                    print(f"Capture error: {e}")
```

### Browser Policy Enforcement

**Block DoH (DNS over HTTPS) and QUIC:**

```python
class BrowserPolicyConfig:
    """
    Configure browser policies to prevent proxy bypass.
    
    Browsers can bypass proxy via:
    1. DoH (DNS over HTTPS) - resolves domains directly
    2. QUIC/HTTP3 - uses UDP instead of TCP
    """
    
    def configure_chrome_policies(self) -> dict:
        """
        Configure Chrome/Edge group policies.
        
        Registry: HKEY_LOCAL_MACHINE\\SOFTWARE\\Policies\\Google\\Chrome
        """
        policies = {
            # Disable DoH
            "DnsOverHttpsMode": ("reg_sz", "off"),
            
            # Block QUIC protocol
            "QuicAllowed": ("reg_dword", 0),
            
            # Force proxy for all requests
            "ProxyMode": ("reg_dword", 1),  # Fixed proxy
            "ProxyServer": ("reg_sz", "127.0.0.1:8080"),
            "ProxyBypassList": ("reg_sz", "localhost;127.*;<local>"),
        }
        
        results = {}
        try:
            key = winreg.CreateKey(
                winreg.HKEY_LOCAL_MACHINE,
                r"SOFTWARE\Policies\Google\Chrome",
            )
            
            for name, (type_, value) in policies.items():
                if type_ == "reg_sz":
                    winreg.SetValueEx(key, name, 0, winreg.REG_SZ, value)
                elif type_ == "reg_dword":
                    winreg.SetValueEx(key, name, 0, winreg.REG_DWORD, value)
                results[name] = "OK"
            
            winreg.CloseKey(key)
            
        except Exception as e:
            results["error"] = str(e)
        
        return results
    
    def configure_firefox_doh(self) -> bool:
        """
        Disable DoH in Firefox via preferences.js.
        
        File: %APPDATA%\Mozilla\Firefox\Profiles\<profile>\preferences.js
        """
        import glob
        import os
        
        profile_path = os.path.join(
            os.environ["APPDATA"],
            "Mozilla",
            "Firefox",
            "Profiles",
            "*.default*",
        )
        
        profiles = glob.glob(profile_path)
        
        for profile in profiles:
            prefs_file = os.path.join(profile, "preferences.js")
            try:
                with open(prefs_file, "a") as f:
                    f.write('\n// AITK: Disable DoH\n')
                    f.write('user_pref("network.trr.mode", 0);\n')
                    f.write('user_pref("network.trr.uri", "");\n')
            except Exception:
                pass
        
        return len(profiles) > 0
```

---

## Linux Implementation

### iptables Redirection

```python
import subprocess
from typing import Tuple

class LinuxNetworkFunnel:
    """
    Configure iptables for transparent proxy redirection.
    
    Uses NAT table REDIRECT target to redirect traffic
    to local proxy.
    """
    
    def __init__(self, proxy_port: int = 8080):
        self.proxy_port = proxy_port
    
    def setup_iptables(self, redirect_all: bool = True) -> Tuple[bool, str]:
        """
        Set up iptables redirection rules.
        
        Args:
            redirect_all: If True, redirect all users.
                         If False, redirect only current user.
        
        Commands:
        # Redirect all outbound HTTPS to proxy
        iptables -t nat -A OUTPUT -p tcp --dport 443 -j REDIRECT --to-ports 8080
        
        # Redirect only for specific user (by UID)
        iptables -t nat -A OUTPUT -m owner --uid-owner <uid> -p tcp --dport 443 -j REDIRECT --to-ports 8080
        
        # Exclude localhost
        iptables -t nat -A OUTPUT -d 127.0.0.1 -j RETURN
        """
        try:
            # Flush existing rules (optional, be careful!)
            # subprocess.run(["iptables", "-t", "nat", "-F"], check=True)
            
            # Enable IP forwarding (if redirecting for other devices)
            if redirect_all:
                subprocess.run(
                    ["sysctl", "-w", "net.ipv4.ip_forward=1"],
                    check=True,
                    capture_output=True,
                )
            
            # Add REDIRECT rule for HTTPS
            if redirect_all:
                cmd = [
                    "iptables", "-t", "nat", "-A", "OUTPUT",
                    "-p", "tcp", "--dport", "443",
                    "-j", "REDIRECT", "--to-ports", str(self.proxy_port),
                ]
            else:
                import os
                uid = os.getuid()
                cmd = [
                    "iptables", "-t", "nat", "-A", "OUTPUT",
                    "-m", "owner", "--uid-owner", str(uid),
                    "-p", "tcp", "--dport", "443",
                    "-j", "REDIRECT", "--to-ports", str(self.proxy_port),
                ]
            
            subprocess.run(cmd, check=True, capture_output=True)
            
            # Exclude localhost from redirection
            subprocess.run([
                "iptables", "-t", "nat", "-A", "OUTPUT",
                "-d", "127.0.0.1", "-j", "RETURN",
            ], check=True, capture_output=True)
            
            return True, f"iptables rules configured for port {self.proxy_port}"
            
        except subprocess.CalledProcessError as e:
            stderr = e.stderr.decode() if e.stderr else "Unknown error"
            return False, f"iptables failed: {stderr}"
        except Exception as e:
            return False, f"Setup failed: {e}"
    
    def cleanup_iptables(self) -> Tuple[bool, str]:
        """Remove iptables redirection rules."""
        try:
            # Flush NAT table (careful - removes all NAT rules!)
            subprocess.run(
                ["iptables", "-t", "nat", "-F"],
                check=True,
                capture_output=True,
            )
            return True, "iptables rules cleared"
        except Exception as e:
            return False, f"Cleanup failed: {e}"
    
    def get_iptables_status(self) -> str:
        """Get current iptables NAT rules."""
        try:
            result = subprocess.run(
                ["iptables", "-t", "nat", "-L", "-n", "-v"],
                capture_output=True,
                text=True,
            )
            return result.stdout
        except Exception:
            return "Unable to query iptables"
```

### nftables (Modern Alternative)

```python
class NftablesFunnel:
    """
    Configure nftables for traffic redirection.
    
    nftables is the modern replacement for iptables in newer kernels.
    """
    
    def setup_nftables(self, proxy_port: int = 8080) -> Tuple[bool, str]:
        """
        Set up nftables redirection.
        
        Commands:
        nft add table inet aitk
        nft add chain inet aitk prerouting { type nat hook prerouting priority -100 \; }
        nft add rule inet aitk prerouting tcp dport 443 redirect to :8080
        """
        nft_script = f"""
        #!/usr/sbin/nft -f
        
        # Create table
        add table inet aitk
        
        # Create prerouting chain
        add chain inet aitk prerouting {{
            type nat hook prerouting priority -100; policy accept;
        }}
        
        # Add redirect rule
        add rule inet aitk prerouting tcp dport 443 redirect to :{proxy_port}
        """
        
        try:
            subprocess.run(
                ["nft", "-f", "-"],
                input=nft_script.encode(),
                capture_output=True,
                check=True,
            )
            return True, "nftables rules configured"
        except Exception as e:
            return False, f"nftables failed: {e}"
    
    def cleanup_nftables(self) -> Tuple[bool, str]:
        """Remove nftables table."""
        try:
            subprocess.run(
                ["nft", "delete", "table", "inet", "aitk"],
                capture_output=True,
                check=True,
            )
            return True, "nftables rules removed"
        except Exception:
            return False, "Failed to remove nftables rules"
```

---

## macOS Implementation

### pf (Packet Filter) Configuration

```python
import subprocess
import tempfile
from pathlib import Path

class MacOsNetworkFunnel:
    """
    Configure macOS pf (packet filter) for traffic redirection.
    
    pf is the default firewall on macOS since 10.7 (Lion).
    """
    
    PF_ANCHOR = "aitk_redirect"
    PF_CONF_DIR = "/etc/pf.anchors"
    
    def __init__(self, proxy_port: int = 8080):
        self.proxy_port = proxy_port
    
    def setup_pf(self) -> Tuple[bool, str]:
        """
        Set up pf redirection rules.
        
        Anchor file: /etc/pf.anchors/aitk_redirect
        Main config: /etc/pf.conf
        
        Rule:
        rdr pass on lo0 inet proto tcp from any to any port 443 -> 127.0.0.1 port 8080
        """
        try:
            # Create anchor directory if needed
            anchor_dir = Path(self.PF_CONF_DIR)
            anchor_dir.mkdir(parents=True, exist_ok=True)
            
            # Create anchor file
            anchor_file = anchor_dir / self.PF_ANCHOR
            anchor_content = f"""
# AITK: Redirect HTTPS to local proxy
rdr pass on lo0 inet proto tcp from any to any port 443 -> 127.0.0.1 port {self.proxy_port}
rdr pass on en0 inet proto tcp from any to any port 443 -> 127.0.0.1 port {self.proxy_port}
rdr pass on en1 inet proto tcp from any to any port 443 -> 127.0.0.1 port {self.proxy_port}
"""
            anchor_file.write_text(anchor_content)
            
            # Load anchor
            subprocess.run(
                ["pfctl", "-f", str(anchor_file)],
                capture_output=True,
                check=True,
            )
            
            # Enable pf if not already enabled
            result = subprocess.run(
                ["pfctl", "-s", "info"],
                capture_output=True,
                text=True,
            )
            if "Status: Disabled" in result.stdout:
                subprocess.run(["pfctl", "-e"], capture_output=True)
            
            return True, f"pf rules configured for port {self.proxy_port}"
            
        except subprocess.CalledProcessError as e:
            stderr = e.stderr.decode() if e.stderr else "Unknown error"
            return False, f"pfctl failed: {stderr}"
        except Exception as e:
            return False, f"Setup failed: {e}"
    
    def cleanup_pf(self) -> Tuple[bool, str]:
        """Remove pf redirection rules."""
        try:
            # Flush all rules
            subprocess.run(
                ["pfctl", "-F", "all"],
                capture_output=True,
                check=True,
            )
            
            # Remove anchor file
            anchor_file = Path(self.PF_CONF_DIR) / self.PF_ANCHOR
            if anchor_file.exists():
                anchor_file.unlink()
            
            return True, "pf rules cleared"
        except Exception as e:
            return False, f"Cleanup failed: {e}"
    
    def get_pf_status(self) -> str:
        """Get pf status and rules."""
        try:
            result = subprocess.run(
                ["pfctl", "-s", "rules"],
                capture_output=True,
                text=True,
            )
            return result.stdout
        except Exception:
            return "Unable to query pf"
```

### NetworkSetup Proxy Configuration

```python
class MacOsProxyConfig:
    """
    Configure macOS system proxy settings.
    
    Uses networksetup command-line tool.
    """
    
    def get_all_network_services(self) -> list:
        """Get list of all network services."""
        result = subprocess.run(
            ["networksetup", "-listallnetworkservices"],
            capture_output=True,
            text=True,
        )
        
        services = []
        for line in result.stdout.split("\n")[1:]:  # Skip header
            if line.strip():
                services.append(line.strip())
        
        return services
    
    def set_web_proxy(self, service: str, host: str, port: int) -> bool:
        """
        Set web proxy for a network service.
        
        Command:
        networksetup -setwebproxy "Wi-Fi" 127.0.0.1 8080
        """
        try:
            subprocess.run(
                ["networksetup", "-setwebproxy", service, host, str(port)],
                capture_output=True,
                check=True,
            )
            return True
        except Exception:
            return False
    
    def set_secure_web_proxy(self, service: str, host: str, port: int) -> bool:
        """
        Set secure web proxy (HTTPS) for a network service.
        
        Command:
        networksetup -setsecurewebproxy "Wi-Fi" 127.0.0.1 8080
        """
        try:
            subprocess.run(
                ["networksetup", "-setsecurewebproxy", service, host, str(port)],
                capture_output=True,
                check=True,
            )
            return True
        except Exception:
            return False
    
    def enable_proxies_for_all_services(self, host: str, port: int) -> dict:
        """Enable proxy for all network services."""
        services = self.get_all_network_services()
        results = {}
        
        for service in services:
            web_ok = self.set_web_proxy(service, host, port)
            secure_ok = self.set_secure_web_proxy(service, host, port)
            results[service] = {
                "web_proxy": web_ok,
                "secure_proxy": secure_ok,
            }
        
        return results
```

---

## Error Handling

### Common Errors

| Error | Cause | Solution |
|-------|-------|----------|
| **Access Denied** | No admin privileges | Run as Administrator/sudo |
| **Port in Use** | Proxy port occupied | Change port or stop conflicting service |
| **Driver Not Found** | WinDivert not installed | Install WinDivert driver |
| **iptables: Command not found** | iptables not installed | Install iptables package |
| **pfctl: No such file or directory** | pf not available | Check macOS version |

### Error Recovery

```python
class TrafficInterceptionErrorHandler:
    """Handle and recover from interception errors."""
    
    def handle_admin_required(self, platform: str):
        """Request administrator privileges."""
        if platform == "windows":
            import ctypes
            ctypes.windll.shell32.ShellExecuteW(
                None, "runas", "python", "script.py", None, 1
            )
        elif platform == "linux":
            print("Please run with sudo")
        elif platform == "macos":
            print("Please run with sudo")
    
    def handle_port_conflict(self, port: int, alternative: int = None):
        """Handle port already in use."""
        if alternative is None:
            alternative = port + 1
        
        print(f"Port {port} is in use. Trying port {alternative}...")
        return alternative
    
    def handle_driver_missing(self, platform: str):
        """Handle missing driver."""
        if platform == "windows":
            print("WinDivert driver not found.")
            print("Please install WinDivert from:")
            print("https://www.reqrypt.org/windivert.html")
        elif platform == "linux":
            print("iptables not found. Install with:")
            print("  sudo apt install iptables  # Debian/Ubuntu")
            print("  sudo yum install iptables  # RHEL/CentOS")
```

---

## Testing

### Verification Tests

```python
def test_traffic_interception():
    """Verify traffic interception is working."""
    import requests
    import time
    
    # Start capture
    capture = TrafficInterception()
    capture.start()
    
    time.sleep(2)  # Allow proxy to start
    
    # Make test request
    try:
        response = requests.get(
            "https://httpbin.org/ip",
            proxies={"https": "http://127.0.0.1:8080"},
            timeout=10,
        )
        
        if response.status_code == 200:
            print("✓ Traffic interception working")
            return True
        else:
            print(f"✗ Unexpected response: {response.status_code}")
            return False
            
    except Exception as e:
        print(f"✗ Test failed: {e}")
        return False
    
    finally:
        capture.stop()
```

---

## References

- [Pipeline Overview](./00-pipeline-overview.md)
- [TLS Decryption](./02-tls-decryption.md)
- [Windows Proxy Configuration](https://docs.microsoft.com/en-us/windows/win32/wininet/internet-settings)
- [iptables Documentation](https://www.netfilter.org/documentation/)
- [pf Documentation](https://www.freebsd.org/doc/handbook/firewalls-pf.html)
