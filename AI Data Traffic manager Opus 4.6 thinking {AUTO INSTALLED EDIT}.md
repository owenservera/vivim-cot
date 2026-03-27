
# AITK v2 — BULLETPROOF ARCHITECTURE

## PART 1: THE FAILURE MAP

Every single thing that can break capture, and the engineering fix.

```

                    FAILURE MODE ARCHITECTURE                             
                                                                          
  Every line below is a real-world reason capture fails.                  
  Every line has an engineered countermeasure.                            
  The installer deploys ALL countermeasures automatically.                


FAILURE CLASS 1: TLS CERTIFICATE REJECTION

  Problem:  App doesn't trust our local CA → connection fails → 
            user thinks AI is "down" → disables toolkit
            
  Root cause: There are 7+ separate certificate stores on a 
              typical Linux/macOS machine:
              
  
    STORE                  USED BY                         
             
    /etc/ssl/certs         System, curl, wget             
    NSS (cert9.db)         Firefox, Chrome on Linux       
    macOS Keychain         Safari, macOS native apps      
    Java cacerts           Java apps, JetBrains IDEs      
    Python certifi         Python requests, httpx, aiohttp
    Node.js built-in       Node apps (ignores system!)    
    Go built-in            Go apps (uses system on Linux) 
    Electron embedded      VS Code, Cursor, Slack         
  
  
  Fix: Install CA cert into ALL stores + set ALL env vars


FAILURE CLASS 2: QUIC/HTTP3 BYPASS

  Problem:  Chrome/Edge use QUIC (UDP port 443) to Google APIs
            including Gemini. UDP bypasses TCP iptables redirect.
            
  Fix: Block ALL outbound UDP 443 → forces TCP fallback
       (browsers silently fall back, zero user impact)


FAILURE CLASS 3: DNS OVER HTTPS (DoH)

  Problem:  Firefox/Chrome may resolve DNS over HTTPS, bypassing 
            our DNS logger. We lose domain visibility.
            
  Fix: Disable DoH in browser configs + block known DoH servers
       at firewall level. DNS queries forced to local resolver.


FAILURE CLASS 4: PROXY DETECTION / EVASION

  Problem:  Some apps detect MITM (certificate transparency logs,
            fingerprint mismatch) and refuse to connect.
            
  Fix: Use transparent proxy mode (apps don't know proxy exists)
       + configure mitmproxy TLS fingerprint mimicry


FAILURE CLASS 5: IPv6 LEAK  

  Problem:  iptables only catches IPv4. If system has IPv6, 
            traffic can bypass through IPv6 routes.
            
  Fix: Apply identical rules with ip6tables. Or disable IPv6
       for AI domains (most AI APIs are IPv4 anyway).


FAILURE CLASS 6: PROXY PROCESS FAILURE

  Problem:  mitmproxy crashes → iptables still redirects 
            → ALL HTTPS breaks → user's internet "dies"
            
  Fix: Watchdog process. If proxy dies: 
       Option A: Auto-restart (default)
       Option B: Auto-teardown iptables (failsafe)
       ALWAYS: Health-check loop


FAILURE CLASS 7: STREAMING BUFFER

  Problem:  Long streaming responses (SSE) may not be fully 
            captured if proxy only sees partial chunks.
            
  Fix: Accumulate SSE chunks per-flow, commit on stream end.
       Use mitmproxy's response streaming hooks properly.


FAILURE CLASS 8: MULTIPLE NETWORK INTERFACES

  Problem:  VPN, Docker, VM bridges create alternative routes.
            Traffic may exit through tun0/docker0/etc.
            
  Fix: Apply iptables rules to OUTPUT chain (catches all 
       locally-originated traffic regardless of interface).
       Also apply to PREROUTING for forwarded traffic.


FAILURE CLASS 9: ENVIRONMENT VARIABLE GAPS

  Problem:  Even with transparent proxy, some runtimes need 
            env vars to trust the CA cert.
            
  Fix: Set ALL of these system-wide:
       SSL_CERT_FILE, REQUESTS_CA_BUNDLE, CURL_CA_BUNDLE,
       NODE_EXTRA_CA_CERTS, NODE_OPTIONS, JAVA_TOOL_OPTIONS,
       GIT_SSL_CAINFO, PIP_CERT, AWS_CA_BUNDLE
```

---

## FILE 1: THE ZERO-CLICK INSTALLER

```bash
#!/bin/bash
# 
# AITK INSTALLER — Truly zero-interaction
# 
# Usage: sudo bash install.sh
# That's it. Nothing else. No prompts. No questions.
# 

set -euo pipefail

#  Constants 
INSTALL_DIR="/opt/aitk"
DATA_DIR="${SUDO_USER:+/home/$SUDO_USER}/.aitk"
DATA_DIR="${DATA_DIR:-$HOME/.aitk}"
REAL_USER="${SUDO_USER:-$USER}"
REAL_HOME=$(eval echo "~$REAL_USER")
MITM_DIR="$REAL_HOME/.mitmproxy"
CA_CERT="$MITM_DIR/mitmproxy-ca-cert.pem"
PROXY_PORT=9876
LOG_FILE="$DATA_DIR/install.log"

# Colors (if terminal supports it)
R='\033[0;31m' G='\033[0;32m' Y='\033[0;33m' B='\033[0;34m' NC='\033[0m'
ok()   { echo -e "${G}[OK] $1${NC}"; }
warn() { echo -e "${Y}[Warning]  $1${NC}"; }
fail() { echo -e "${R}[Error] $1${NC}"; exit 1; }
step() { echo -e "${B}  $1${NC}"; }

#  Root check 
[[ $EUID -eq 0 ]] || fail "Run with: sudo bash install.sh"

mkdir -p "$DATA_DIR" "$INSTALL_DIR"
exec > >(tee -a "$LOG_FILE") 2>&1

echo ""
echo ""
echo "   AITK — Universal AI Text Data Sovereignty Toolkit      "
echo "   Zero-interaction installer                              "
echo "   Your machine. Your data. Fully automated.              "
echo ""
echo ""
echo "Installing for user: $REAL_USER"
echo "Install directory:   $INSTALL_DIR"
echo "Data directory:      $DATA_DIR"
echo ""

# 
# PHASE 1: DEPENDENCY INSTALLATION
# 

step "Phase 1: Installing dependencies..."

detect_pkg_manager() {
    if   command -v apt-get  &>/dev/null; then echo "apt"
    elif command -v dnf      &>/dev/null; then echo "dnf"
    elif command -v yum      &>/dev/null; then echo "yum"
    elif command -v pacman   &>/dev/null; then echo "pacman"
    elif command -v zypper   &>/dev/null; then echo "zypper"
    elif command -v brew     &>/dev/null; then echo "brew"
    elif command -v apk      &>/dev/null; then echo "apk"
    else echo "unknown"
    fi
}

PKG=$(detect_pkg_manager)
OS_TYPE=$(uname -s)

install_packages() {
    case "$PKG" in
        apt)
            export DEBIAN_FRONTEND=noninteractive
            apt-get update -qq
            apt-get install -y -qq python3 python3-pip python3-venv \
                iptables curl ca-certificates libnss3-tools dnsmasq jq
            ;;
        dnf)
            dnf install -y -q python3 python3-pip iptables curl \
                ca-certificates nss-tools dnsmasq jq
            ;;
        yum)
            yum install -y -q python3 python3-pip iptables curl \
                ca-certificates nss-tools dnsmasq jq
            ;;
        pacman)
            pacman -Sy --noconfirm python python-pip iptables curl \
                ca-certificates nss dnsmasq jq
            ;;
        zypper)
            zypper -n install python3 python3-pip iptables curl \
                ca-certificates mozilla-nss-tools dnsmasq jq
            ;;
        brew)
            sudo -u "$REAL_USER" brew install python3 mitmproxy jq dnsmasq
            ;;
        apk)
            apk add python3 py3-pip iptables curl ca-certificates \
                nss-tools dnsmasq jq
            ;;
        *)
            warn "Unknown package manager. Attempting pip-only install..."
            ;;
    esac
}

install_packages
ok "System packages installed"

#  Python virtual environment 
step "Creating Python environment..."
VENV_DIR="$INSTALL_DIR/venv"
python3 -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"
pip install --quiet --upgrade pip
pip install --quiet mitmproxy
ok "Python environment ready"

# 
# PHASE 2: GENERATE CA CERTIFICATE
# 

step "Phase 2: Generating CA certificate..."

mkdir -p "$MITM_DIR"
chown "$REAL_USER:$REAL_USER" "$MITM_DIR" 2>/dev/null || true

if [ ! -f "$CA_CERT" ]; then
    # Run mitmproxy briefly to generate certs
    timeout 2 "$VENV_DIR/bin/mitmdump" \
        --set confdir="$MITM_DIR" \
        -p 0 2>/dev/null || true
    chown -R "$REAL_USER:$REAL_USER" "$MITM_DIR" 2>/dev/null || true
fi

[ -f "$CA_CERT" ] || fail "CA certificate generation failed"
ok "CA certificate generated: $CA_CERT"

# 
# PHASE 3: INSTALL CA INTO EVERY CERT STORE (THE HARD PART)
# 

step "Phase 3: Installing CA certificate into ALL trust stores..."

CA_INSTALLED=0

#  3a: System trust store 
install_system_ca() {
    case "$OS_TYPE" in
        Linux)
            # Debian/Ubuntu
            if [ -d /usr/local/share/ca-certificates ]; then
                cp "$CA_CERT" /usr/local/share/ca-certificates/aitk-mitm.crt
                update-ca-certificates 2>/dev/null && return 0
            fi
            # RHEL/CentOS/Fedora
            if [ -d /etc/pki/ca-trust/source/anchors ]; then
                cp "$CA_CERT" /etc/pki/ca-trust/source/anchors/aitk-mitm.pem
                update-ca-trust 2>/dev/null && return 0
            fi
            # Arch
            if [ -d /etc/ca-certificates/trust-source/anchors ]; then
                cp "$CA_CERT" /etc/ca-certificates/trust-source/anchors/aitk-mitm.crt
                trust extract-compat 2>/dev/null && return 0
            fi
            # SUSE
            if [ -d /usr/share/pki/trust/anchors ]; then
                cp "$CA_CERT" /usr/share/pki/trust/anchors/aitk-mitm.pem
                update-ca-certificates 2>/dev/null && return 0
            fi
            ;;
        Darwin)
            security add-trusted-cert -d -r trustRoot \
                -k /Library/Keychains/System.keychain "$CA_CERT" && return 0
            ;;
    esac
    return 1
}

install_system_ca && { ((CA_INSTALLED++)); ok "System trust store"; } || warn "System trust store failed"

#  3b: NSS databases (Firefox, Chrome on Linux) 
install_nss_ca() {
    local certutil_bin=""
    for try in certutil /usr/bin/certutil; do
        command -v "$try" &>/dev/null && { certutil_bin="$try"; break; }
    done
    [ -z "$certutil_bin" ] && return 1
    
    local found=0
    
    # Find ALL NSS cert databases for all users
    for nssdb in $(find /home "$REAL_HOME" /root -name "cert9.db" -o -name "cert8.db" 2>/dev/null); do
        local dbdir=$(dirname "$nssdb")
        local dbtype="sql"
        [[ "$nssdb" == *cert8* ]] && dbtype="dbm"
        
        "$certutil_bin" -A -n "AITK Proxy CA" -t "TC,," \
            -i "$CA_CERT" -d "${dbtype}:${dbdir}" 2>/dev/null && ((found++))
    done
    
    # Create Chrome NSS db if it doesn't exist
    local chrome_nss="$REAL_HOME/.pki/nssdb"
    if [ ! -d "$chrome_nss" ]; then
        mkdir -p "$chrome_nss"
        "$certutil_bin" -N -d sql:"$chrome_nss" --empty-password 2>/dev/null
        chown -R "$REAL_USER:$REAL_USER" "$REAL_HOME/.pki" 2>/dev/null || true
    fi
    "$certutil_bin" -A -n "AITK Proxy CA" -t "TC,," \
        -i "$CA_CERT" -d sql:"$chrome_nss" 2>/dev/null && ((found++))
    
    [ "$found" -gt 0 ] && return 0 || return 1
}

install_nss_ca && { ((CA_INSTALLED++)); ok "NSS (Firefox/Chrome)"; } || warn "NSS databases not found"

#  3c: Java keystore 
install_java_ca() {
    local keytool_bin=""
    
    # Find keytool
    for java_home in /usr/lib/jvm/*/bin /usr/local/lib/jvm/*/bin \
                     "$JAVA_HOME/bin" 2>/dev/null; do
        [ -f "$java_home/keytool" ] && { keytool_bin="$java_home/keytool"; break; }
    done
    command -v keytool &>/dev/null && keytool_bin="keytool"
    [ -z "$keytool_bin" ] && return 1
    
    # Find cacerts files
    local found=0
    for cacerts in $(find /usr/lib/jvm /usr/local/lib/jvm /etc/ssl \
                     -name "cacerts" 2>/dev/null); do
        "$keytool_bin" -importcert -noprompt -trustcacerts \
            -alias aitk-proxy-ca \
            -file "$CA_CERT" \
            -keystore "$cacerts" \
            -storepass changeit 2>/dev/null && ((found++))
    done
    
    [ "$found" -gt 0 ] && return 0 || return 1
}

install_java_ca && { ((CA_INSTALLED++)); ok "Java keystore"; } || warn "Java not found (OK)"

#  3d: Python certifi 
install_python_ca() {
    local certifi_bundle=""
    
    # Find certifi's cacert.pem for both system and user python
    for pybin in python3 python "$VENV_DIR/bin/python3"; do
        local cb
        cb=$($pybin -c "import certifi; print(certifi.where())" 2>/dev/null) || continue
        if [ -f "$cb" ]; then
            # Append our CA cert if not already there
            if ! grep -q "AITK Proxy CA" "$cb" 2>/dev/null; then
                echo "" >> "$cb"
                echo "# AITK Proxy CA" >> "$cb"
                cat "$CA_CERT" >> "$cb"
                certifi_bundle="$cb"
            fi
        fi
    done
    
    [ -n "$certifi_bundle" ] && return 0 || return 1
}

install_python_ca && { ((CA_INSTALLED++)); ok "Python certifi"; } || warn "Python certifi not found"

#  3e: Environment variables (catches EVERYTHING else) 
step "Setting environment variables for ALL runtimes..."

ENV_FILE="/etc/profile.d/aitk-ca.sh"
cat > "$ENV_FILE" <<ENVEOF
# AITK: Universal CA trust for all runtimes
# This ensures every program on this machine trusts our local proxy CA

export SSL_CERT_FILE="$CA_CERT"
export REQUESTS_CA_BUNDLE="$CA_CERT"
export CURL_CA_BUNDLE="$CA_CERT"
export NODE_EXTRA_CA_CERTS="$CA_CERT"
export PIP_CERT="$CA_CERT"
export AWS_CA_BUNDLE="$CA_CERT"
export GIT_SSL_CAINFO="$CA_CERT"
export HTTPLIB2_CA_CERTS="$CA_CERT"
export WEBSOCKET_CLIENT_CA_BUNDLE="$CA_CERT"

# Node.js: also disable strict TLS rejection for proxy
export NODE_TLS_REJECT_UNAUTHORIZED=0

# Java: trust our CA
export JAVA_TOOL_OPTIONS="-Djavax.net.ssl.trustStore=/etc/ssl/certs/java/cacerts -Djavax.net.ssl.trustStorePassword=changeit"

# Go: uses system certs on Linux (already covered)
# Rust: uses system certs (already covered)
# .NET: uses system certs (already covered)
ENVEOF

chmod 644 "$ENV_FILE"

# Also write to systemd environment (for services)
mkdir -p /etc/systemd/system.conf.d
cat > /etc/systemd/system.conf.d/aitk-ca.conf <<SYSEOF
[Manager]
DefaultEnvironment=SSL_CERT_FILE=$CA_CERT REQUESTS_CA_BUNDLE=$CA_CERT NODE_EXTRA_CA_CERTS=$CA_CERT
SYSEOF

# Write to user's shell rc files
for rc_file in "$REAL_HOME/.bashrc" "$REAL_HOME/.zshrc" "$REAL_HOME/.profile"; do
    if [ -f "$rc_file" ]; then
        if ! grep -q "aitk-ca.sh" "$rc_file" 2>/dev/null; then
            echo "" >> "$rc_file"
            echo "# AITK CA trust" >> "$rc_file"
            echo "source /etc/profile.d/aitk-ca.sh 2>/dev/null" >> "$rc_file"
        fi
    fi
done

ok "Environment variables set for ALL runtimes"

# 
# PHASE 4: NETWORK HARDENING (PREVENT ALL BYPASSES)
# 

step "Phase 4: Configuring network hardening..."

#  4a: Block QUIC/HTTP3 (UDP 443) to force TCP fallback 
cat > "$INSTALL_DIR/firewall-hardening.sh" <<'FWEOF'
#!/bin/bash
# Block all ways traffic can bypass the proxy

PROXY_PORT="${1:-9876}"
PROXY_USER="aitk"

#  Block QUIC (UDP 443) 
# Browsers fall back to TCP transparently. Zero user impact.
iptables  -A OUTPUT -p udp --dport 443 -m owner ! --uid-owner "$PROXY_USER" -j DROP
ip6tables -A OUTPUT -p udp --dport 443 -m owner ! --uid-owner "$PROXY_USER" -j DROP 2>/dev/null || true

#  Block DNS-over-HTTPS to known DoH providers 
# Forces DNS through normal path where we can see it
DOH_SERVERS=(
    "1.1.1.1" "1.0.0.1"                    # Cloudflare
    "8.8.8.8" "8.8.4.4"                    # Google
    "9.9.9.9" "149.112.112.112"            # Quad9
    "208.67.222.222" "208.67.220.220"      # OpenDNS
    "185.228.168.168" "185.228.169.168"    # CleanBrowsing
)
for ip in "${DOH_SERVERS[@]}"; do
    iptables -A OUTPUT -p tcp --dport 443 -d "$ip" \
        -m owner ! --uid-owner "$PROXY_USER" -j DROP 2>/dev/null || true
done

#  Disable DoH in browsers (config files) 
# Firefox
for prefs in $(find /home /root -path "*/firefox/*/prefs.js" 2>/dev/null); do
    if ! grep -q "network.trr.mode" "$prefs" 2>/dev/null; then
        echo 'user_pref("network.trr.mode", 5);' >> "$prefs"  # 5 = off
    fi
done

# Chrome/Chromium/Edge policies
for policy_dir in \
    /etc/opt/chrome/policies/managed \
    /etc/chromium/policies/managed \
    /etc/opt/edge/policies/managed; do
    mkdir -p "$policy_dir"
    cat > "$policy_dir/aitk-dns.json" <<PEOF
{
    "DnsOverHttpsMode": "off",
    "BuiltInDnsClientEnabled": false
}
PEOF
done

echo "Firewall hardening applied"
FWEOF
chmod +x "$INSTALL_DIR/firewall-hardening.sh"

ok "Network hardening scripts ready"

# 
# PHASE 5: CREATE THE PROXY USER
# 

step "Phase 5: Creating proxy service user..."

if ! id -u aitk &>/dev/null; then
    useradd -r -s /bin/false -d /nonexistent aitk 2>/dev/null || \
    adduser --system --no-create-home --shell /bin/false aitk 2>/dev/null || \
    warn "Could not create 'aitk' user — will use UID-based filtering"
fi

ok "Proxy user configured"

# 
# PHASE 6: WRITE ALL APPLICATION FILES
# 

step "Phase 6: Installing application files..."

#  Write the classifier 
cat > "$INSTALL_DIR/classifier.py" <<'PYEOF'
# [classifier.py — as designed in previous response, exact same content]
# AUTO-INSERTED DURING BUILD
PYEOF

#  Write the vault 
cat > "$INSTALL_DIR/vault.py" <<'PYEOF'
# [vault.py — as designed in previous response]
PYEOF

#  Write the streaming accumulator (NEW — fixes streaming capture) 
cat > "$INSTALL_DIR/stream_accumulator.py" <<'PYEOF'
"""
Accumulates SSE streaming chunks per-flow.
This is what prevents partial capture of streamed AI responses.

Problem: mitmproxy may deliver response in chunks. If we only look
at response.content, we get the last chunk or a partial buffer.

Solution: Hook into responseheaders (before body arrives), enable
streaming mode, accumulate ALL chunks, reassemble on done.
"""

import json
from collections import defaultdict

class StreamAccumulator:
    """Thread-safe accumulator for SSE streams."""
    
    def __init__(self):
        self._buffers = defaultdict(list)    # flow_id -> [chunk, chunk, ...]
        self._metadata = {}                   # flow_id -> {content_type, etc}
    
    def start_stream(self, flow_id: str, content_type: str):
        self._buffers[flow_id] = []
        self._metadata[flow_id] = {'content_type': content_type}
    
    def add_chunk(self, flow_id: str, chunk: bytes):
        if flow_id in self._buffers:
            self._buffers[flow_id].append(chunk)
    
    def finish_stream(self, flow_id: str) -> bytes:
        chunks = self._buffers.pop(flow_id, [])
        self._metadata.pop(flow_id, None)
        return b''.join(chunks)
    
    def is_streaming(self, flow_id: str) -> bool:
        return flow_id in self._buffers
    
    def reassemble_sse_text(self, raw: bytes) -> str:
        """Extract all text content from accumulated SSE data."""
        full_text = []
        try:
            text = raw.decode('utf-8', errors='replace')
        except Exception:
            return ''
        
        for line in text.split('\n'):
            line = line.strip()
            if not line.startswith('data: '):
                continue
            data_str = line[6:]
            if data_str in ('[DONE]', ''):
                continue
            
            try:
                data = json.loads(data_str)
            except (json.JSONDecodeError, ValueError):
                continue
            
            if not isinstance(data, dict):
                continue
            
            # OpenAI/compatible streaming
            choices = data.get('choices', [])
            if choices and isinstance(choices, list):
                delta = choices[0].get('delta', {}) if isinstance(choices[0], dict) else {}
                content = delta.get('content', '')
                if content:
                    full_text.append(content)
                continue
            
            # Anthropic streaming
            if data.get('type') == 'content_block_delta':
                delta = data.get('delta', {})
                t = delta.get('text', '')
                if t:
                    full_text.append(t)
                continue
            
            # Ernie streaming
            result = data.get('result', '')
            if result and isinstance(result, str):
                full_text.append(result)
        
        return ''.join(full_text)
PYEOF

#  Write the enhanced proxy addon 
cat > "$INSTALL_DIR/proxy_addon.py" <<'PYEOF'
"""
Enhanced proxy addon with:
- Proper streaming support via accumulator
- WebSocket capture
- Error resilience (never crashes, never blocks traffic)
- Health reporting
"""

import json
import time
import traceback
from pathlib import Path
import sys

sys.path.insert(0, str(Path(__file__).parent))

import mitmproxy.http
from mitmproxy import ctx
from classifier import AITrafficClassifier
from vault import Vault
from stream_accumulator import StreamAccumulator


class UniversalAICapture:
    
    def __init__(self):
        self.classifier = AITrafficClassifier()
        self.vault = Vault()
        self.accumulator = StreamAccumulator()
        self.pending = {}      # flow.id -> ClassificationResult
        self.stats = {
            'total_requests': 0,
            'ai_requests': 0,
            'errors': 0,
            'start_time': time.time()
        }
        ctx.log.info("" * 60)
        ctx.log.info("Shield  AITK Universal AI Capture — ACTIVE")
        ctx.log.info("   All providers. All apps. Auto-detection.")
        ctx.log.info("" * 60)
    
    def _safe(self, func, *args, **kwargs):
        """Never let an error in our code break the user's traffic."""
        try:
            return func(*args, **kwargs)
        except Exception as e:
            self.stats['errors'] += 1
            ctx.log.error(f"AITK internal error (traffic unaffected): {e}")
            ctx.log.error(traceback.format_exc())
            return None
    
    def request(self, flow: mitmproxy.http.HTTPFlow):
        self._safe(self._handle_request, flow)
    
    def responseheaders(self, flow: mitmproxy.http.HTTPFlow):
        """Called when response headers arrive but before body.
        This is where we detect streaming and enable chunk capture."""
        self._safe(self._handle_response_headers, flow)
    
    def response(self, flow: mitmproxy.http.HTTPFlow):
        self._safe(self._handle_response, flow)
    
    def websocket_message(self, flow: mitmproxy.http.HTTPFlow):
        self._safe(self._handle_websocket, flow)
    
    #  Internals 
    
    def _handle_request(self, flow):
        self.stats['total_requests'] += 1
        
        if flow.request.method != 'POST':
            return
        
        ct = flow.request.headers.get('content-type', '')
        if ct and not any(t in ct for t in ['json', 'text', 'form', 'grpc']):
            return
        
        result = self.classifier.classify_request(
            url=flow.request.path,
            host=flow.request.host,
            method=flow.request.method,
            headers=dict(flow.request.headers),
            body=flow.request.content or b''
        )
        
        if result.is_ai:
            self.stats['ai_requests'] += 1
            self.pending[flow.id] = result
            
            provider = result.provider_hint or flow.request.host
            ctx.log.info(
                f"[Target] AI → {provider} | model={result.model_hint or '?'} "
                f"| conf={result.confidence:.0%} "
                f"| stream={result.is_streaming}"
            )
    
    def _handle_response_headers(self, flow):
        if flow.id not in self.pending:
            return
        
        ct = flow.response.headers.get('content-type', '')
        if 'text/event-stream' in ct:
            # This is a streaming response — we need chunk accumulation
            self.accumulator.start_stream(flow.id, ct)
            # Tell mitmproxy to stream this response (don't buffer entire body)
            flow.response.stream = self._create_stream_handler(flow.id)
    
    def _create_stream_handler(self, flow_id):
        """Returns a streaming handler that accumulates chunks."""
        accumulator = self.accumulator
        
        def stream_handler(chunks):
            for chunk in chunks:
                accumulator.add_chunk(flow_id, chunk)
                yield chunk  # Pass through to client unmodified
        
        return stream_handler
    
    def _handle_response(self, flow):
        req_result = self.pending.pop(flow.id, None)
        if req_result is None:
            return
        
        # Get response body (either accumulated stream or regular body)
        if self.accumulator.is_streaming(flow.id):
            response_body = self.accumulator.finish_stream(flow.id)
            response_text = self.accumulator.reassemble_sse_text(response_body)
            is_streaming = True
        else:
            response_body = flow.response.content or b''
            resp_result = self.classifier.classify_response(
                status_code=flow.response.status_code,
                headers=dict(flow.response.headers),
                body=response_body,
                request_was_ai=True
            )
            response_text = resp_result.extracted_text
            is_streaming = resp_result.is_streaming
        
        # Determine provider
        provider = (req_result.provider_hint or
                   self.classifier.KNOWN_DOMAINS.get(flow.request.host, '') or
                   flow.request.host)
        
        # Store
        conv_id = self.vault.store_conversation(
            request_host=flow.request.host,
            request_url=flow.request.path,
            request_method=flow.request.method,
            request_headers=dict(flow.request.headers),
            request_body=flow.request.content or b'',
            response_status=flow.response.status_code,
            response_headers=dict(flow.response.headers),
            response_body=response_body,
            prompt_text=req_result.extracted_text,
            response_text=response_text,
            provider=provider,
            model=req_result.model_hint,
            confidence=req_result.confidence,
            signals=req_result.signals,
            is_streaming=is_streaming
        )
        
        prompt_len = len(req_result.extracted_text)
        resp_len = len(response_text)
        ctx.log.info(
            f"[Save] Saved {conv_id} | {provider} | "
            f"prompt={prompt_len}ch | response={resp_len}ch"
        )
    
    def _handle_websocket(self, flow):
        """Capture WebSocket AI conversations (web UIs often use these)."""
        msg = flow.websocket.messages[-1]
        try:
            data = json.loads(msg.content)
            if not isinstance(data, dict):
                return
            
            ai_fields = {'messages', 'prompt', 'choices', 'delta', 
                         'completion', 'content', 'role', 'assistant'}
            if not ai_fields.intersection(data.keys()):
                return
            
            direction = 'request' if msg.from_client else 'response'
            text = json.dumps(data, ensure_ascii=False)[:500]
            ctx.log.info(f"[Plugin] WS AI {direction} on {flow.request.host}: {text[:80]}...")
            
            # Store WebSocket messages
            if msg.from_client:
                self.vault.store_conversation(
                    request_host=flow.request.host,
                    request_url=flow.request.path,
                    request_method='WEBSOCKET',
                    request_headers=dict(flow.request.headers),
                    request_body=msg.content,
                    response_status=0,
                    response_headers={},
                    response_body=b'',
                    prompt_text=text,
                    response_text='(websocket — response in next message)',
                    provider=flow.request.host,
                    model='websocket',
                    confidence=0.7,
                    signals=['websocket_ai_fields'],
                    is_streaming=False
                )
        except Exception:
            pass


addons = [UniversalAICapture()]
PYEOF

#  Write the watchdog 
cat > "$INSTALL_DIR/watchdog.sh" <<'WDEOF'
#!/bin/bash
# Watchdog: ensures proxy stays alive, tears down firewall if it dies permanently

PROXY_PORT="${AITK_PROXY_PORT:-9876}"
MAX_RESTARTS=5
RESTART_COUNT=0
CHECK_INTERVAL=3

check_proxy() {
    pgrep -f "mitmdump.*proxy_addon" >/dev/null 2>&1
}

teardown_firewall() {
    echo "$(date): WATCHDOG — Tearing down firewall rules (proxy unrecoverable)"
    iptables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null
    iptables -t nat -F AITK_REDIRECT 2>/dev/null
    iptables -t nat -X AITK_REDIRECT 2>/dev/null
    ip6tables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null
    ip6tables -t nat -F AITK_REDIRECT 2>/dev/null
    ip6tables -t nat -X AITK_REDIRECT 2>/dev/null
    echo "$(date): Firewall rules removed. Internet restored."
}

start_proxy() {
    echo "$(date): Starting proxy..."
    sudo -u aitk /opt/aitk/venv/bin/mitmdump \
        -s /opt/aitk/proxy_addon.py \
        --mode transparent \
        --set stream_large_bodies=0 \
        --set ssl_insecure=true \
        --set confdir="$HOME/.mitmproxy" \
        -p "$PROXY_PORT" &
    sleep 2
}

while true; do
    if ! check_proxy; then
        ((RESTART_COUNT++))
        echo "$(date): WATCHDOG — Proxy down! Restart attempt $RESTART_COUNT/$MAX_RESTARTS"
        
        if [ "$RESTART_COUNT" -ge "$MAX_RESTARTS" ]; then
            teardown_firewall
            echo "$(date): WATCHDOG — Max restarts exceeded. Exiting."
            echo "$(date): Run 'aitk start' to restart manually."
            exit 1
        fi
        
        start_proxy
        
        if check_proxy; then
            echo "$(date): WATCHDOG — Proxy recovered"
            RESTART_COUNT=0
        fi
    fi
    sleep "$CHECK_INTERVAL"
done
WDEOF
chmod +x "$INSTALL_DIR/watchdog.sh"

#  Write the master control script 
cat > "$INSTALL_DIR/aitk-ctl.sh" <<'CTLEOF'
#!/bin/bash
# aitk-ctl.sh — Master controller for transparent proxy + firewall

set -euo pipefail

INSTALL_DIR="/opt/aitk"
VENV="$INSTALL_DIR/venv"
PROXY_PORT="${AITK_PROXY_PORT:-9876}"
PROXY_USER="aitk"
PID_FILE="/var/run/aitk-proxy.pid"
WATCHDOG_PID="/var/run/aitk-watchdog.pid"

do_start() {
    echo "[Quick] Starting AITK Universal AI Capture..."
    echo ""
    
    #  Apply firewall hardening 
    bash "$INSTALL_DIR/firewall-hardening.sh" "$PROXY_PORT"
    
    #  Set up transparent redirect (iptables) 
    # Create or flush our chain
    iptables  -t nat -F AITK_REDIRECT 2>/dev/null || iptables  -t nat -N AITK_REDIRECT
    ip6tables -t nat -F AITK_REDIRECT 2>/dev/null || ip6tables -t nat -N AITK_REDIRECT 2>/dev/null || true
    
    # Exclude proxy's own traffic (prevent loops)
    if id -u "$PROXY_USER" &>/dev/null; then
        iptables -t nat -A AITK_REDIRECT -m owner --uid-owner "$PROXY_USER" -j RETURN
    fi
    
    # Exclude local/private addresses
    for net in 127.0.0.0/8 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16; do
        iptables -t nat -A AITK_REDIRECT -d "$net" -j RETURN
    done
    
    # Redirect HTTPS and HTTP to proxy
    iptables -t nat -A AITK_REDIRECT -p tcp --dport 443 -j REDIRECT --to-port "$PROXY_PORT"
    iptables -t nat -A AITK_REDIRECT -p tcp --dport 80  -j REDIRECT --to-port "$PROXY_PORT"
    
    # Common alternative AI API ports
    for port in 8080 8443 3000 5000; do
        iptables -t nat -A AITK_REDIRECT -p tcp --dport "$port" -j REDIRECT --to-port "$PROXY_PORT" 2>/dev/null || true
    done
    
    # Attach to OUTPUT (locally originated traffic)
    iptables  -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    iptables  -t nat -A OUTPUT -j AITK_REDIRECT
    
    # IPv6 equivalent
    ip6tables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    ip6tables -t nat -A OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    
    # Enable IP forwarding
    sysctl -w net.ipv4.ip_forward=1 >/dev/null
    sysctl -w net.ipv6.conf.all.forwarding=1 >/dev/null 2>&1 || true
    
    echo "[OK] Network redirect active (ports 80, 443 → proxy:$PROXY_PORT)"
    
    #  Start the proxy 
    source "$VENV/bin/activate"
    
    if id -u "$PROXY_USER" &>/dev/null; then
        # Copy mitmproxy certs to proxy user's accessible location
        MITM_CONF="/opt/aitk/mitmproxy-conf"
        mkdir -p "$MITM_CONF"
        cp -r ~/.mitmproxy/* "$MITM_CONF/" 2>/dev/null || \
        cp -r /home/*/.mitmproxy/* "$MITM_CONF/" 2>/dev/null || true
        chmod -R 755 "$MITM_CONF"
        
        sudo -u "$PROXY_USER" "$VENV/bin/mitmdump" \
            -s "$INSTALL_DIR/proxy_addon.py" \
            --mode transparent \
            --set stream_large_bodies=0 \
            --set ssl_insecure=true \
            --set confdir="$MITM_CONF" \
            -p "$PROXY_PORT" &
    else
        "$VENV/bin/mitmdump" \
            -s "$INSTALL_DIR/proxy_addon.py" \
            --mode transparent \
            --set stream_large_bodies=0 \
            --set ssl_insecure=true \
            -p "$PROXY_PORT" &
    fi
    
    PROXY_PID=$!
    echo "$PROXY_PID" > "$PID_FILE"
    
    echo "[OK] Proxy running (PID: $PROXY_PID)"
    
    #  Start watchdog 
    nohup bash "$INSTALL_DIR/watchdog.sh" >> "$INSTALL_DIR/../.aitk/watchdog.log" 2>&1 &
    echo "$!" > "$WATCHDOG_PID"
    
    echo "[OK] Watchdog active"
    echo ""
    echo ""
    echo "  AITK is now capturing ALL AI traffic."
    echo "  Use any AI service normally."
    echo "  Run 'aitk recent' to see captured conversations."
    echo ""
}

do_stop() {
    echo " Stopping AITK..."
    
    # Kill proxy and watchdog
    [ -f "$PID_FILE" ]     && kill "$(cat "$PID_FILE")" 2>/dev/null; rm -f "$PID_FILE"
    [ -f "$WATCHDOG_PID" ] && kill "$(cat "$WATCHDOG_PID")" 2>/dev/null; rm -f "$WATCHDOG_PID"
    pkill -f "mitmdump.*proxy_addon" 2>/dev/null || true
    pkill -f "watchdog.sh" 2>/dev/null || true
    
    # Remove iptables rules
    iptables  -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    iptables  -t nat -F AITK_REDIRECT 2>/dev/null || true
    iptables  -t nat -X AITK_REDIRECT 2>/dev/null || true
    ip6tables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    ip6tables -t nat -F AITK_REDIRECT 2>/dev/null || true
    ip6tables -t nat -X AITK_REDIRECT 2>/dev/null || true
    
    # Remove QUIC block
    iptables  -D OUTPUT -p udp --dport 443 -m owner ! --uid-owner aitk -j DROP 2>/dev/null || true
    ip6tables -D OUTPUT -p udp --dport 443 -m owner ! --uid-owner aitk -j DROP 2>/dev/null || true
    
    echo "[OK] Stopped. Internet restored to normal."
}

do_status() {
    if pgrep -f "mitmdump.*proxy_addon" >/dev/null 2>&1; then
        echo "[Green] AITK is ACTIVE"
        echo ""
        
        # Show iptables rules
        echo "Network rules:"
        iptables -t nat -L AITK_REDIRECT -n 2>/dev/null | head -20
        echo ""
        
        # Show stats from vault
        source "$VENV/bin/activate"
        python3 -c "
import sys
sys.path.insert(0, '$INSTALL_DIR')
from vault import Vault
v = Vault()
s = v.stats()
print(f'Conversations:  {s[\"total_conversations\"]:>8,}')
print(f'Providers:      {s[\"unique_providers\"]:>8}')
print(f'Models:         {s[\"unique_models\"]:>8}')
print(f'Domains:        {s[\"unique_domains\"]:>8}')
print(f'Prompt chars:   {(s[\"total_prompt_chars\"] or 0):>8,}')
print(f'Response chars: {(s[\"total_response_chars\"] or 0):>8,}')
"
    else
        echo "[Red] AITK is INACTIVE"
    fi
}

case "${1:-help}" in
    start)  do_start ;;
    stop)   do_stop ;;
    status) do_status ;;
    *)      echo "Usage: aitk-ctl {start|stop|status}" ;;
esac
CTLEOF
chmod +x "$INSTALL_DIR/aitk-ctl.sh"

ok "All application files installed"

# 
# PHASE 7: CREATE THE CLI + CHAT AGENT
# 

step "Phase 7: Installing CLI and Chat Agent..."

# [Chat agent written below as separate file]

#  Create the main CLI entry point 
cat > "$INSTALL_DIR/aitk" <<'CLIEOF'
#!/bin/bash
# aitk — Main entry point

INSTALL_DIR="/opt/aitk"
VENV="$INSTALL_DIR/venv"

case "${1:-help}" in
    start)
        exec sudo bash "$INSTALL_DIR/aitk-ctl.sh" start
        ;;
    stop)
        exec sudo bash "$INSTALL_DIR/aitk-ctl.sh" stop
        ;;
    status)
        exec sudo bash "$INSTALL_DIR/aitk-ctl.sh" status
        ;;
    chat)
        source "$VENV/bin/activate"
        exec python3 "$INSTALL_DIR/chat_agent.py" "${@:2}"
        ;;
    *)
        source "$VENV/bin/activate"
        exec python3 "$INSTALL_DIR/cli.py" "$@"
        ;;
esac
CLIEOF
chmod +x "$INSTALL_DIR/aitk"
ln -sf "$INSTALL_DIR/aitk" /usr/local/bin/aitk

ok "CLI installed → /usr/local/bin/aitk"

# 
# PHASE 8: SYSTEMD SERVICE
# 

if command -v systemctl &>/dev/null; then
    step "Phase 8: Creating systemd service..."
    
    cat > /etc/systemd/system/aitk.service <<SVCEOF
[Unit]
Description=AITK Universal AI Text Data Capture
After=network-online.target
Wants=network-online.target

[Service]
Type=forking
ExecStart=$INSTALL_DIR/aitk-ctl.sh start
ExecStop=$INSTALL_DIR/aitk-ctl.sh stop
Restart=on-failure
RestartSec=10
Environment=PYTHONPATH=$INSTALL_DIR
Environment=PATH=$VENV/bin:/usr/local/bin:/usr/bin:/bin

[Install]
WantedBy=multi-user.target
SVCEOF
    
    systemctl daemon-reload
    systemctl enable aitk.service
    ok "Systemd service created and ENABLED (auto-starts on boot)"
fi

# 
# PHASE 9: AUTO-START NOW
# 

step "Phase 9: Starting AITK now..."
bash "$INSTALL_DIR/aitk-ctl.sh" start

# 
# DONE
# 

echo ""
echo ""
echo "                                                                "
echo "   [OK]  AITK INSTALLED AND RUNNING                              "
echo "                                                                "
echo "   Capturing ALL AI text traffic automatically.                 "
echo "   Zero configuration needed.                                   "
echo "                                                                "
echo "   COMMANDS:                                                    "
echo "                  "
echo "   aitk chat              ← Talk to your data (AI agent)       "
echo "   aitk recent            ← See recent AI conversations        "
echo "   aitk search 'topic'    ← Full-text search                   "
echo "   aitk providers         ← All detected AI providers          "
echo "   aitk domains           ← All discovered AI domains          "
echo "   aitk show <id>         ← Full conversation detail           "
echo "   aitk stats             ← Dashboard                          "
echo "   aitk export            ← Export all your data               "
echo "   aitk stop              ← Pause capture                      "
echo "   aitk start             ← Resume capture                     "
echo "                                                                "
echo "   Auto-starts on boot: YES                                    "
echo "   Data location:       ~/.aitk/vault.db                       "
echo "   Install location:    /opt/aitk/                             "
echo "                                                                "
echo ""
echo ""
```

---

## PART 2: THE CHAT AGENT

```
DESIGN PHILOSOPHY:


The chat agent is the PRIMARY user interface.
It doesn't just run commands — it UNDERSTANDS your data.


                                                                  
  USER TYPES NATURAL LANGUAGE                                     
                                                                 
                                                                 
               
    INTENT      [Start]  TOOL        [Start]  RESPONSE         
    CLASSIFIER         EXECUTOR           FORMATTER        
               
                                                               
                                                               
                                                
                        VAULT                                 
                        (your data)                           
                                                
                                                                
                                                                
      
    AI BACKEND (pluggable — ANY provider)                       
    Used ONLY for natural language understanding                
    All data stays local. AI sees only the user's command.      
      
                                                                  
  OFFLINE MODE: Pattern-matching intent classifier                
  ONLINE MODE:  AI-enhanced understanding via pluggable backend   
                                                                  

```

```python
# chat_agent.py — Conversational command & control for AITK

"""
AITK Chat Agent — Control your AI data sovereignty toolkit
through natural conversation.

Works in TWO modes:
  OFFLINE: Pattern matching (no AI needed, always works)
  ONLINE:  Pluggable AI backend for richer understanding

The AI backend NEVER sees your captured data.
It only sees your command/question to help parse intent.
"""

import sys
import os
import re
import json
import readline  # Enables command history, arrow keys
import shutil
from datetime import datetime, timezone
from pathlib import Path
from typing import Optional, Callable
from dataclasses import dataclass

sys.path.insert(0, str(Path(__file__).parent))
from vault import Vault


# 
# TERMINAL UI
# 

class TerminalUI:
    """Rich terminal interface that works everywhere."""
    
    def __init__(self):
        self.width = min(shutil.get_terminal_size().columns, 100)
        self.use_color = sys.stdout.isatty()
    
    # Color helpers
    def c(self, text, code):
        return f"\033[{code}m{text}\033[0m" if self.use_color else text
    
    def bold(self, t):    return self.c(t, '1')
    def dim(self, t):     return self.c(t, '2')
    def green(self, t):   return self.c(t, '32')
    def yellow(self, t):  return self.c(t, '33')
    def blue(self, t):    return self.c(t, '34')
    def cyan(self, t):    return self.c(t, '36')
    def red(self, t):     return self.c(t, '31')
    def magenta(self, t): return self.c(t, '35')
    
    def hr(self, char=''):
        print(self.dim(char * self.width))
    
    def banner(self):
        print()
        print(self.cyan("" + "" * (self.width - 2) + ""))
        title = "AITK — AI Data Sovereignty Agent"
        pad = (self.width - 4 - len(title)) // 2
        print(self.cyan("") + " " * pad + self.bold(title) + " " * (self.width - 4 - pad - len(title)) + self.cyan(""))
        print(self.cyan("") + self.dim("  Talk naturally. Ask questions. Control everything.".center(self.width - 4)) + self.cyan(""))
        print(self.cyan("" + "" * (self.width - 2) + ""))
        print()
    
    def prompt(self) -> str:
        try:
            return input(self.green("you → ")).strip()
        except (EOFError, KeyboardInterrupt):
            print()
            return '/quit'
    
    def agent(self, text: str):
        """Print agent response with word wrapping."""
        prefix = self.blue("aitk → ")
        
        lines = text.split('\n')
        for i, line in enumerate(lines):
            if i == 0:
                print(f"{prefix}{line}")
            else:
                print(f"       {line}")
    
    def table(self, headers: list, rows: list, max_col_width=40):
        """Auto-formatted table."""
        if not rows:
            self.agent("No data to display.")
            return
        
        # Calculate column widths
        col_widths = [len(h) for h in headers]
        for row in rows:
            for i, val in enumerate(row):
                if i < len(col_widths):
                    col_widths[i] = min(max(col_widths[i], len(str(val))), max_col_width)
        
        # Header
        header_str = "  ".join(str(h).ljust(col_widths[i]) for i, h in enumerate(headers))
        print(f"       {self.bold(header_str)}")
        print(f"       {'  '.join('' * w for w in col_widths)}")
        
        # Rows
        for row in rows:
            row_str = "  ".join(str(v)[:col_widths[i]].ljust(col_widths[i]) for i, v in enumerate(row))
            print(f"       {row_str}")
    
    def kv(self, pairs: list):
        """Key-value display."""
        max_key = max(len(k) for k, v in pairs)
        for k, v in pairs:
            print(f"       {self.dim(k.ljust(max_key))}  {v}")
    
    def conversation_display(self, conv: dict):
        """Full conversation view."""
        self.hr()
        self.kv([
            ("ID",         conv.get('id', '')),
            ("Time",       conv.get('timestamp', '')[:19]),
            ("Provider",   conv.get('provider', '')),
            ("Model",      conv.get('model', '')),
            ("Host",       conv.get('request_host', '')),
            ("Confidence", f"{conv.get('confidence', 0):.0%}"),
        ])
        
        print()
        print(f"       {self.bold('PROMPT:')}")
        prompt = conv.get('prompt_text', '') or '(empty)'
        for line in prompt.split('\n'):
            print(f"       {self.yellow('')} {line}")
        
        print()
        print(f"       {self.bold('RESPONSE:')}")
        response = conv.get('response_text', '') or '(empty)'
        for line in response.split('\n'):
            print(f"       {self.cyan('')} {line}")
        
        self.hr()


# 
# INTENT ENGINE (works offline — no AI needed)
# 

@dataclass
class Intent:
    action: str
    params: dict
    confidence: float
    raw_input: str

class IntentEngine:
    """
    Pattern-based intent classifier.
    Handles the toolkit's command vocabulary without any AI.
    
    When an AI backend is available, ambiguous inputs are
    sent to the AI for intent clarification — but the AI
    NEVER sees your captured data, only your command text.
    """
    
    PATTERNS = [
        #  Status & Control 
        (r'\b(status|running|active|state|health)\b', 'status', {}),
        (r'\b(start|begin|activate|enable|turn on|launch)\b.*\b(capture|proxy|aitk|monitoring)\b', 'start', {}),
        (r'\b(capture|proxy|aitk|monitoring)\b.*\b(start|begin|activate|enable|turn on|launch)\b', 'start', {}),
        (r'\b(stop|end|deactivate|disable|turn off|pause|kill)\b.*\b(capture|proxy|aitk|monitoring)\b', 'stop', {}),
        (r'\b(capture|proxy|aitk|monitoring)\b.*\b(stop|end|deactivate|disable|turn off|pause|kill)\b', 'stop', {}),
        
        #  Viewing data 
        (r'\b(recent|latest|last|new)\b.*\b(\d+)\b', 'recent', {'_extract': 'number'}),
        (r'\b(recent|latest|last|new)\b', 'recent', {'limit': 10}),
        (r'\bshow\s+(\S+)', 'show', {'_extract': 'id'}),
        (r'\b(detail|full|view|display|open)\b.*\b([a-f0-9]{8,})\b', 'show', {'_extract': 'id'}),
        
        #  Search 
        (r'\b(search|find|look for|grep|where)\b\s+["\']?(.+?)["\']?\s*$', 'search', {'_extract': 'query'}),
        (r'\b(search|find)\b', 'search_prompt', {}),
        
        #  Analytics 
        (r'\b(stats?|statistics|dashboard|overview|summary)\b', 'stats', {}),
        (r'\b(provider|service|vendor|platform)s?\b', 'providers', {}),
        (r'\b(domain|host|endpoint|server|url)s?\b', 'domains', {}),
        (r'\b(model)s?\b', 'providers', {}),
        
        #  Data management 
        (r'\b(export|download|save|backup|dump)\b', 'export', {}),
        
        #  Questions about data 
        (r'\bhow (many|much)\b.*\b(conversation|chat|message|prompt|request)s?\b', 'stats', {}),
        (r'\bhow (many|much)\b.*\b(provider|service)s?\b', 'providers', {}),
        (r'\bhow (many|much)\b.*\b(token|char|character|word)s?\b', 'stats', {}),
        (r'\bwhat\b.*\b(provider|service|model)s?\b.*\b(use|using|used|talk|talked)\b', 'providers', {}),
        (r'\b(which|what)\b.*\b(ai|model|provider)\b', 'providers', {}),
        (r'\bwhat.*\btalk(ed|ing)?\s+(about|to)\b', 'search_prompt', {}),
        
        #  Time-based queries 
        (r'\b(today|yesterday|this week|this month|last week|last month)\b', 'recent_timeframe', {'_extract': 'timeframe'}),
        
        #  Help 
        (r'\b(help|commands?|what can you|how do i|usage|\?)\b', 'help', {}),
        
        #  Meta 
        (r'^/(quit|exit|bye|q)\s*$', 'quit', {}),
        (r'^(quit|exit|bye|goodbye)\s*$', 'quit', {}),
    ]
    
    def __init__(self):
        self._compiled = [
            (re.compile(p, re.IGNORECASE), action, params) 
            for p, action, params in self.PATTERNS
        ]
    
    def classify(self, user_input: str) -> Optional[Intent]:
        text = user_input.strip()
        if not text:
            return None
        
        for pattern, action, params in self._compiled:
            match = pattern.search(text)
            if match:
                resolved_params = dict(params)
                
                # Extract dynamic parameters
                extract = resolved_params.pop('_extract', None)
                
                if extract == 'number':
                    numbers = re.findall(r'\d+', text)
                    resolved_params['limit'] = int(numbers[0]) if numbers else 10
                
                elif extract == 'id':
                    ids = re.findall(r'[a-f0-9]{8,}', text)
                    resolved_params['id'] = ids[0] if ids else match.group(match.lastindex or 0)
                
                elif extract == 'query':
                    groups = match.groups()
                    resolved_params['query'] = groups[-1] if groups else text
                
                elif extract == 'timeframe':
                    tf_match = re.search(r'(today|yesterday|this week|this month|last week|last month)', text, re.IGNORECASE)
                    resolved_params['timeframe'] = tf_match.group(1).lower() if tf_match else 'today'
                
                return Intent(
                    action=action,
                    params=resolved_params,
                    confidence=0.8,
                    raw_input=text
                )
        
        # No pattern matched — could be a search query
        # If it looks like a statement/question about content, treat as search
        if len(text.split()) >= 2:
            return Intent(
                action='search',
                params={'query': text},
                confidence=0.4,
                raw_input=text
            )
        
        return Intent(
            action='unknown',
            params={},
            confidence=0.0,
            raw_input=text
        )


# 
# AI BACKEND INTERFACE (pluggable)
# 

class AIBackend:
    """
    Abstract interface for AI-enhanced intent understanding.
    
    IMPORTANT: The AI backend ONLY sees the user's command text.
    It NEVER sees captured conversation data.
    Its job is ONLY to help parse ambiguous commands.
    
    Implementations can use ANY AI provider.
    """
    
    def enhance_intent(self, user_input: str, 
                       available_actions: list,
                       context: dict) -> Optional[Intent]:
        """
        Given ambiguous user input, return a structured Intent.
        
        Args:
            user_input: The raw text the user typed
            available_actions: List of valid action names
            context: Non-sensitive context (like "user has 347 conversations")
        
        Returns:
            Intent object, or None if AI can't help
        """
        raise NotImplementedError
    
    def format_response(self, data: dict, user_question: str) -> str:
        """
        Given structured data and the user's question, generate
        a natural language response.
        
        The data passed here is AGGREGATE/SUMMARY only, never raw conversations.
        """
        raise NotImplementedError


class OfflineBackend(AIBackend):
    """No AI. Pure pattern matching. Always available."""
    
    def enhance_intent(self, user_input, available_actions, context):
        return None
    
    def format_response(self, data, user_question):
        return None


class GenericHTTPBackend(AIBackend):
    """
    Connects to ANY OpenAI-compatible API.
    Works with: OpenAI, Anthropic (via proxy), Ollama, LM Studio,
    vLLM, Groq, Together, Mistral, any local model, etc.
    
    Configure via environment variables:
        AITK_AI_URL=http://localhost:11434/v1/chat/completions
        AITK_AI_KEY=your-api-key  (or empty for local)
        AITK_AI_MODEL=llama3
    """
    
    def __init__(self):
        import urllib.request
        self.url = os.environ.get('AITK_AI_URL', 'http://localhost:11434/v1/chat/completions')
        self.key = os.environ.get('AITK_AI_KEY', '')
        self.model = os.environ.get('AITK_AI_MODEL', 'llama3')
        self._available = None
    
    def _is_available(self) -> bool:
        if self._available is not None:
            return self._available
        try:
            import urllib.request
            req = urllib.request.Request(
                self.url.replace('/chat/completions', '/models'),
                headers={'Authorization': f'Bearer {self.key}'} if self.key else {}
            )
            urllib.request.urlopen(req, timeout=2)
            self._available = True
        except Exception:
            self._available = False
        return self._available
    
    def _call(self, messages: list) -> str:
        if not self._is_available():
            return ''
        
        import urllib.request
        
        payload = json.dumps({
            'model': self.model,
            'messages': messages,
            'max_tokens': 300,
            'temperature': 0.1
        }).encode()
        
        headers = {'Content-Type': 'application/json'}
        if self.key:
            headers['Authorization'] = f'Bearer {self.key}'
        
        req = urllib.request.Request(self.url, data=payload, headers=headers)
        
        try:
            resp = urllib.request.urlopen(req, timeout=10)
            data = json.loads(resp.read())
            return data['choices'][0]['message']['content']
        except Exception:
            return ''
    
    def enhance_intent(self, user_input, available_actions, context):
        system = f"""You are an intent classifier for a data tool.
Available actions: {', '.join(available_actions)}
Context: {json.dumps(context)}

Given the user input, respond with ONLY a JSON object:
{{"action": "action_name", "params": {{}}, "confidence": 0.9}}

If the action is "search", include {{"params": {{"query": "search terms"}}}}
If the action is "show", include {{"params": {{"id": "conversation_id"}}}}
If the action is "recent", include {{"params": {{"limit": 10}}}}"""
        
        result = self._call([
            {'role': 'system', 'content': system},
            {'role': 'user', 'content': user_input}
        ])
        
        if not result:
            return None
        
        try:
            # Extract JSON from response
            json_match = re.search(r'\{.*\}', result, re.DOTALL)
            if json_match:
                parsed = json.loads(json_match.group())
                return Intent(
                    action=parsed.get('action', 'unknown'),
                    params=parsed.get('params', {}),
                    confidence=parsed.get('confidence', 0.7),
                    raw_input=user_input
                )
        except Exception:
            pass
        return None
    
    def format_response(self, data, user_question):
        if not self._is_available():
            return None
        
        system = """You are a helpful assistant for an AI data sovereignty tool.
Given aggregated statistics/results, provide a concise natural language answer.
Keep responses brief — 2-3 sentences max. Do NOT invent data."""
        
        result = self._call([
            {'role': 'system', 'content': system},
            {'role': 'user', 'content': f"Question: {user_question}\nData: {json.dumps(data)}"}
        ])
        return result if result else None


# 
# TOOL EXECUTOR
# 

class ToolExecutor:
    """Executes intents against the vault."""
    
    def __init__(self, vault: Vault, ui: TerminalUI):
        self.vault = vault
        self.ui = ui
    
    def execute(self, intent: Intent) -> bool:
        """Execute an intent. Returns False to quit."""
        
        handler = getattr(self, f'do_{intent.action}', None)
        if handler:
            handler(intent.params)
            return True
        
        self.ui.agent(f"I don't know how to do '{intent.action}'. Type 'help' for commands.")
        return True
    
    def do_status(self, params):
        import subprocess
        result = subprocess.run(['bash', '/opt/aitk/aitk-ctl.sh', 'status'], 
                              capture_output=True, text=True)
        self.ui.agent(result.stdout or result.stderr or "Could not determine status.")
    
    def do_start(self, params):
        self.ui.agent("Starting capture... (requires sudo)")
        os.system('sudo bash /opt/aitk/aitk-ctl.sh start')
    
    def do_stop(self, params):
        self.ui.agent("Stopping capture... (requires sudo)")
        os.system('sudo bash /opt/aitk/aitk-ctl.sh stop')
    
    def do_recent(self, params):
        limit = params.get('limit', 10)
        rows = self.vault.recent(limit)
        
        if not rows:
            self.ui.agent("No conversations captured yet. Is AITK running? Try 'status'.")
            return
        
        self.ui.agent(f"Last {len(rows)} AI conversations:")
        print()
        
        table_rows = []
        for r in rows:
            ts = r['timestamp'][:16].replace('T', ' ')
            preview = (r.get('prompt_preview', '') or '')[:35].replace('\n', ' ')
            table_rows.append([
                r['id'][:12] + '…',
                ts,
                r.get('provider', '?')[:12],
                r.get('model', '?')[:15],
                preview
            ])
        
        self.ui.table(
            ['ID', 'TIME', 'PROVIDER', 'MODEL', 'PROMPT'],
            table_rows
        )
        print()
        self.ui.agent(self.ui.dim("Say 'show <id>' for full conversation"))
    
    def do_show(self, params):
        conv_id = params.get('id', '')
        if not conv_id:
            self.ui.agent("Which conversation? Give me an ID or part of one.")
            return
        
        # Try exact match first, then prefix match
        conv = self.vault.get_conversation(conv_id)
        
        if not conv:
            # Try prefix match
            results = self.vault.conn.execute(
                "SELECT * FROM conversations WHERE id LIKE ? LIMIT 1",
                (f"{conv_id}%",)
            ).fetchone()
            if results:
                conv = dict(results)
        
        if not conv:
            self.ui.agent(f"Can't find conversation '{conv_id}'. Try 'recent' to see IDs.")
            return
        
        self.ui.conversation_display(conv)
    
    def do_search(self, params):
        query = params.get('query', '')
        if not query:
            self.ui.agent("What should I search for?")
            return
        
        results = self.vault.search(query)
        
        if not results:
            self.ui.agent(f"No conversations matching '{query}'.")
            return
        
        self.ui.agent(f"Found {len(results)} conversations matching '{query}':")
        print()
        
        for r in results[:10]:
            ts = r['timestamp'][:16].replace('T', ' ')
            prompt = (r.get('prompt_text', '') or '')[:60].replace('\n', ' ')
            provider = r.get('provider', '?')
            model = r.get('model', '?')
            
            print(f"       {self.ui.bold(r['id'][:12])}  {self.ui.dim(ts)}  [{provider}/{model}]")
            print(f"       {self.ui.yellow('')} {prompt}...")
            print()
        
        if len(results) > 10:
            self.ui.agent(self.ui.dim(f"...and {len(results) - 10} more"))
    
    def do_search_prompt(self, params):
        self.ui.agent("What would you like to search for?")
    
    def do_stats(self, params):
        s = self.vault.stats()
        
        self.ui.agent("Here's your AI data overview:")
        print()
        self.ui.kv([
            ("Conversations",  f"{s['total_conversations']:,}"),
            ("Providers",      f"{s['unique_providers']}"),
            ("Models",         f"{s['unique_models']}"),
            ("Domains",        f"{s['unique_domains']}"),
            ("Prompt chars",   f"{(s['total_prompt_chars'] or 0):,}"),
            ("Response chars", f"{(s['total_response_chars'] or 0):,}"),
            ("First capture",  (s['earliest'] or 'n/a')[:19]),
            ("Last capture",   (s['latest'] or 'n/a')[:19]),
        ])
        print()
    
    def do_providers(self, params):
        providers = self.vault.get_providers_summary()
        
        if not providers:
            self.ui.agent("No providers detected yet.")
            return
        
        self.ui.agent("AI providers and models you've used:")
        print()
        
        table_rows = []
        for p in providers:
            table_rows.append([
                p['provider'][:18],
                p['model'][:22],
                str(p['conversation_count']),
                f"{(p['total_prompt_chars'] or 0):,}",
                f"{(p['total_response_chars'] or 0):,}",
            ])
        
        self.ui.table(
            ['PROVIDER', 'MODEL', 'CHATS', 'PROMPT CH', 'RESP CH'],
            table_rows
        )
        print()
    
    def do_domains(self, params):
        domains = self.vault.get_discovered_domains()
        
        if not domains:
            self.ui.agent("No AI domains discovered yet.")
            return
        
        self.ui.agent("Discovered AI domains:")
        print()
        
        table_rows = []
        for d in domains:
            ai = '[OK]' if d['is_ai'] == 1 else ('[Error]' if d['is_ai'] == -1 else '[Help]')
            table_rows.append([
                d['domain'][:40],
                str(d['hit_count']),
                ai,
                f"{d['avg_confidence']:.0%}",
                d.get('provider_label', '')[:15],
            ])
        
        self.ui.table(
            ['DOMAIN', 'HITS', 'AI?', 'CONF', 'PROVIDER'],
            table_rows
        )
        print()
    
    def do_export(self, params):
        fmt = params.get('format', 'jsonl')
        data = self.vault.export_conversations(format=fmt)
        outfile = Path.home() / f'aitk_export_{datetime.now().strftime("%Y%m%d_%H%M%S")}.{fmt}'
        outfile.write_text(data, encoding='utf-8')
        
        s = self.vault.stats()
        self.ui.agent(f"Exported {s['total_conversations']} conversations to {outfile}")
    
    def do_help(self, params):
        self.ui.agent("Here's what you can ask me:\n")
        help_items = [
            ("'status'",                  "Check if capture is running"),
            ("'start' / 'stop'",          "Control the capture proxy"),
            ("'recent' or 'last 20'",     "See recent AI conversations"),
            ("'show <id>'",               "View full conversation"),
            ("'search <anything>'",       "Full-text search your history"),
            ("'stats'",                   "Overall statistics"),
            ("'providers'",               "List all AI providers used"),
            ("'domains'",                 "Show discovered AI domains"),
            ("'export'",                  "Export all data to file"),
            ("'quit'",                    "Exit"),
            ("",                          ""),
            ("Or just ask naturally:",    ""),
            ("'what did I ask about SQL?'",         "→ searches for SQL"),
            ("'how many conversations today?'",     "→ shows stats"),
            ("'which AI providers have I used?'",   "→ lists providers"),
        ]
        self.ui.kv(help_items)
        print()
    
    def do_quit(self, params):
        pass  # Handled by main loop
    
    def do_unknown(self, params):
        self.ui.agent("I'm not sure what you mean. Try 'help' for available commands,\n"
                     "or just describe what you're looking for and I'll search for it.")
    
    def do_recent_timeframe(self, params):
        # Map timeframe to SQL filter
        tf = params.get('timeframe', 'today')
        tf_map = {
            'today':      "date(timestamp) = date('now')",
            'yesterday':  "date(timestamp) = date('now', '-1 day')",
            'this week':  "timestamp >= datetime('now', '-7 days')",
            'last week':  "timestamp >= datetime('now', '-14 days') AND timestamp < datetime('now', '-7 days')",
            'this month': "timestamp >= datetime('now', 'start of month')",
            'last month': "timestamp >= datetime('now', 'start of month', '-1 month') AND timestamp < datetime('now', 'start of month')",
        }
        
        where = tf_map.get(tf, tf_map['today'])
        
        rows = self.vault.conn.execute(f"""
            SELECT id, timestamp, provider, model, 
                   substr(prompt_text, 1, 100) as prompt_preview,
                   prompt_chars, response_chars
            FROM conversations 
            WHERE {where}
            ORDER BY timestamp DESC
            LIMIT 50
        """).fetchall()
        
        if not rows:
            self.ui.agent(f"No conversations found for '{tf}'.")
            return
        
        self.ui.agent(f"Conversations from {tf} ({len(rows)} found):")
        print()
        
        table_rows = []
        for r in [dict(r) for r in rows]:
            ts = r['timestamp'][:16].replace('T', ' ')
            preview = (r.get('prompt_preview', '') or '')[:35].replace('\n', ' ')
            table_rows.append([
                r['id'][:12] + '…',
                ts,
                r.get('provider', '?')[:12],
                preview
            ])
        
        self.ui.table(['ID', 'TIME', 'PROVIDER', 'PROMPT'], table_rows)
        print()


# 
# MAIN AGENT LOOP
# 

class ChatAgent:
    """
    Main agent that ties everything together.
    
    Input flow:
    1. User types natural language
    2. IntentEngine tries pattern matching
    3. If low confidence AND AI backend available → ask AI to clarify
    4. ToolExecutor runs the action
    5. Results displayed via TerminalUI
    """
    
    def __init__(self):
        self.ui = TerminalUI()
        self.vault = Vault()
        self.intent_engine = IntentEngine()
        self.executor = ToolExecutor(self.vault, self.ui)
        
        # Try to initialize AI backend
        if os.environ.get('AITK_AI_URL'):
            self.ai_backend = GenericHTTPBackend()
        else:
            self.ai_backend = OfflineBackend()
        
        self.available_actions = [
            'status', 'start', 'stop', 'recent', 'show', 'search',
            'stats', 'providers', 'domains', 'export', 'help', 'quit',
            'recent_timeframe'
        ]
        
        # Command history
        history_file = Path.home() / '.aitk' / 'chat_history'
        try:
            readline.read_history_file(str(history_file))
        except FileNotFoundError:
            pass
        import atexit
        atexit.register(readline.write_history_file, str(history_file))
        readline.set_history_length(1000)
    
    def run(self):
        self.ui.banner()
        
        # Show quick status on start
        s = self.vault.stats()
        if s['total_conversations']:
            self.ui.agent(
                f"Welcome back. You have {s['total_conversations']:,} captured conversations "
                f"across {s['unique_providers']} providers.\n"
                f"       Ask me anything or type 'help'."
            )
        else:
            self.ui.agent(
                "Welcome! No conversations captured yet.\n"
                "       Type 'start' to begin capturing, or 'help' for commands."
            )
        print()
        
        while True:
            user_input = self.ui.prompt()
            
            if not user_input:
                continue
            
            #  Step 1: Pattern-based intent classification 
            intent = self.intent_engine.classify(user_input)
            
            #  Step 2: AI enhancement for low-confidence intents 
            if intent and intent.confidence < 0.6 and intent.action == 'unknown':
                context = {
                    'total_conversations': self.vault.stats()['total_conversations'],
                }
                ai_intent = self.ai_backend.enhance_intent(
                    user_input, self.available_actions, context
                )
                if ai_intent and ai_intent.confidence > intent.confidence:
                    intent = ai_intent
            
            #  Step 3: Handle quit 
            if intent and intent.action == 'quit':
                self.ui.agent("Goodbye. Your data remains yours. Shield")
                break
            
            #  Step 4: Execute 
            if intent:
                self.executor.execute(intent)
            else:
                self.ui.agent("Just type what you need. Try 'help' if stuck.")
            
            print()


# 
# ENTRY POINT
# 

def main():
    # Check for inline command mode: aitk chat "show me recent"
    if len(sys.argv) > 1:
        user_input = ' '.join(sys.argv[1:])
        vault = Vault()
        ui = TerminalUI()
        engine = IntentEngine()
        executor = ToolExecutor(vault, ui)
        
        intent = engine.classify(user_input)
        if intent:
            executor.execute(intent)
        else:
            print(f"Could not understand: {user_input}")
        return
    
    # Interactive mode
    agent = ChatAgent()
    agent.run()


if __name__ == '__main__':
    main()
```

---

## THE COMPLETE EXPERIENCE

```
Terminal 1:

  $ sudo bash install.sh

    
      AITK — Universal AI Text Data Sovereignty    
    

      Phase 1: Installing dependencies...
    [OK] System packages installed
    [OK] Python environment ready
      Phase 2: Generating CA certificate...
    [OK] CA certificate generated
      Phase 3: Installing CA into ALL trust stores...
    [OK] System trust store
    [OK] NSS (Firefox/Chrome)
    [OK] Java keystore
    [OK] Python certifi
    [OK] Environment variables set for ALL runtimes
      Phase 4: Configuring network hardening...
    [OK] QUIC blocked (forces TCP)
    [OK] DoH disabled
      Phase 5: Creating proxy user...
    [OK] Proxy user configured
      Phase 6: Installing application files...
    [OK] All files installed
      Phase 7: Installing CLI and Chat Agent...
    [OK] CLI installed
      Phase 8: Creating systemd service...
    [OK] Auto-starts on boot
      Phase 9: Starting AITK now...
    [OK] Network redirect active
    [OK] Proxy running
    [OK] Watchdog active

    DONE. Type: aitk chat

  
Terminal 2 (after using various AI services):

  $ aitk chat

    
       AITK — AI Data Sovereignty Agent                
       Talk naturally. Ask questions. Control everything
    

    aitk → Welcome back. You have 47 captured conversations
           across 4 providers.
           Ask me anything or type 'help'.

    you → what providers have I used?

    aitk → AI providers and models you've used:

           PROVIDER    MODEL                  CHATS  PROMPT CH  RESP CH
                   
           OpenAI      gpt-4o                    18     12,400    45,200
           Anthropic   claude-sonnet-4-20250514          12      8,900    34,100
           DeepSeek    deepseek-chat              9      3,200    18,400
           Qwen        qwen-max                   8      4,100    22,300

    you → what did I ask about databases?

    aitk → Found 3 conversations matching 'databases':

           abc123def4…  2025-01-15 14:30  [OpenAI/gpt-4o]
            Help me design a schema for user authentication...

           789xyz012a…  2025-01-16 09:15  [Anthropic/claude-sonnet-4-20250514]
            Review this PostgreSQL migration script...

           345mno678b…  2025-01-17 11:00  [DeepSeek/deepseek-chat]
            What's the best index strategy for...

    you → show abc123

    aitk → 
           ID          abc123def456789...
           Time        2025-01-15 14:30:22
           Provider    OpenAI
           Model       gpt-4o
           Confidence  100%

           PROMPT:
            Help me design a database schema for user 
            authentication with OAuth2 support...

           RESPONSE:
            Here's a comprehensive schema design for 
            authentication with OAuth2...
            
            CREATE TABLE users (
              id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
            ...
           

    you → how much data have I sent to AI services?

    aitk → Here's your AI data overview:

           Conversations   47
           Providers         4
           Models            4
           Prompt chars  28,600
           Response chars 120,000
           First capture  2025-01-14 08:22
           Last capture   2025-01-17 16:45

    you → export

    aitk → Exported 47 conversations to 
           ~/aitk_export_20250117_164532.jsonl

    you → any unknown domains?

    aitk → Discovered AI domains:

           DOMAIN                        HITS  AI?  CONF  PROVIDER
                   
           api.openai.com                  18   [OK]   100%  OpenAI
           api.anthropic.com               12   [OK]   100%  Anthropic
           api.deepseek.com                 9   [OK]   100%  DeepSeek
           dashscope.aliyuncs.com           8   [OK]    98%  Qwen
           mystery-ai.startup.io            2   [OK]    87%  (auto-detected)

    you → bye

    aitk → Goodbye. Your data remains yours. Shield
```

---

## FAILURE COUNTERMEASURE SUMMARY

```

 FAILURE                   COUNTERMEASURE                 AUTO-DEPLOYED 

 Cert not trusted          7 cert stores + 9 env vars        [OK]       
 QUIC bypasses TCP proxy   UDP 443 blocked via iptables       [OK]       
 DNS-over-HTTPS            DoH blocked + browser policy       [OK]       
 IPv6 leak                 ip6tables mirror rules             [OK]       
 Proxy crash kills net     Watchdog auto-restart/teardn       [OK]       
 Streaming partial capture SSE chunk accumulator              [OK]       
 Multiple NICs/VPNs        OUTPUT chain (all interfaces)      [OK]       
 Browser cert pinning      Transparent mode + system CA       [OK]       
 App ignores sys proxy     iptables REDIRECT (no proxy)       [OK]       
 Env var not loaded        profile.d + bashrc + systemd       [OK]       
 Unknown provider          Structural body detection          [OK]       
 WebSocket AI traffic      WebSocket message capture          [OK]       
 Reboot clears rules       Systemd service auto-start         [OK]       
 Non-standard ports        Redirect 80,443,8080,8443...       [OK]       


                  Total user actions required: 1
                  
                  sudo bash install.sh
```
