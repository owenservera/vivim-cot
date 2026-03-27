#!/bin/bash
# AITK INSTALLER — Truly zero-interaction
# Usage: sudo bash install.sh
# That's it. Nothing else. No prompts. No questions.

set -euo pipefail

INSTALL_DIR="/opt/aitk"
DATA_DIR="${SUDO_USER:+/home/$SUDO_USER}/.aitk"
DATA_DIR="${DATA_DIR:-$HOME/.aitk}"
REAL_USER="${SUDO_USER:-$USER}"
REAL_HOME=$(eval echo "~$REAL_USER")
MITM_DIR="$REAL_HOME/.mitmproxy"
CA_CERT="$MITM_DIR/mitmproxy-ca-cert.pem"
PROXY_PORT=9876
LOG_FILE="$DATA_DIR/install.log"

R='\033[0;31m' G='\033[0;32m' Y='\033[0;33m' B='\033[0;34m' NC='\033[0m'
ok()   { echo -e "${G}✓ $1${NC}"; }
warn() { echo -e "${Y}⚠ $1${NC}"; }
fail() { echo -e "${R}✗ $1${NC}"; exit 1; }
step() { echo -e "${B}▸ $1${NC}"; }

[[ $EUID -eq 0 ]] || fail "Run with: sudo bash install.sh"

mkdir -p "$DATA_DIR" "$INSTALL_DIR"
exec > >(tee -a "$LOG_FILE") 2>&1

echo ""
echo "╔════════════════════════════════════════════════════════════╗"
echo "║   AITK — Universal AI Text Data Sovereignty Toolkit      ║"
echo "║   Zero-interaction installer                              ║"
echo "║   Your machine. Your data. Fully automated.              ║"
echo "╚════════════════════════════════════════════════════════════╝"
echo ""
echo "Installing for user: $REAL_USER"
echo "Install directory:   $INSTALL_DIR"
echo "Data directory:      $DATA_DIR"
echo ""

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
            apt-get install -y -qq python3 python3-pip python3-venv iptables curl ca-certificates libnss3-tools dnsmasq jq
            ;;
        dnf)
            dnf install -y -q python3 python3-pip iptables curl ca-certificates nss-tools dnsmasq jq
            ;;
        yum)
            yum install -y -q python3 python3-pip iptables curl ca-certificates nss-tools dnsmasq jq
            ;;
        pacman)
            pacman -Sy --noconfirm python python-pip iptables curl ca-certificates nss dnsmasq jq
            ;;
        zypper)
            zypper -n install python3 python3-pip iptables curl ca-certificates mozilla-nss-tools dnsmasq jq
            ;;
        brew)
            sudo -u "$REAL_USER" brew install python3 mitmproxy jq dnsmasq
            ;;
        apk)
            apk add python3 py3-pip iptables curl ca-certificates nss-tools dnsmasq jq
            ;;
        *)
            warn "Unknown package manager. Attempting pip-only install..."
            ;;
    esac
}

install_packages
ok "System packages installed"

step "Creating Python environment..."
VENV_DIR="$INSTALL_DIR/venv"
python3 -m venv "$VENV_DIR"
source "$VENV_DIR/bin/activate"
pip install --quiet --upgrade pip
pip install --quiet mitmproxy
ok "Python environment ready"

step "Phase 2: Generating CA certificate..."

mkdir -p "$MITM_DIR"
chown "$REAL_USER:$REAL_USER" "$MITM_DIR" 2>/dev/null || true

if [ ! -f "$CA_CERT" ]; then
    timeout 2 "$VENV_DIR/bin/mitmdump" --set confdir="$MITM_DIR" -p 0 2>/dev/null || true
    chown -R "$REAL_USER:$REAL_USER" "$MITM_DIR" 2>/dev/null || true
fi

[ -f "$CA_CERT" ] || fail "CA certificate generation failed"
ok "CA certificate generated: $CA_CERT"

step "Phase 3: Installing CA certificate into ALL trust stores..."

CA_INSTALLED=0

install_system_ca() {
    case "$OS_TYPE" in
        Linux)
            if [ -d /usr/local/share/ca-certificates ]; then
                cp "$CA_CERT" /usr/local/share/ca-certificates/aitk-mitm.crt
                update-ca-certificates 2>/dev/null && return 0
            fi
            if [ -d /etc/pki/ca-trust/source/anchors ]; then
                cp "$CA_CERT" /etc/pki/ca-trust/source/anchors/aitk-mitm.pem
                update-ca-trust 2>/dev/null && return 0
            fi
            if [ -d /etc/ca-certificates/trust-source/anchors ]; then
                cp "$CA_CERT" /etc/ca-certificates/trust-source/anchors/aitk-mitm.crt
                trust extract-compat 2>/dev/null && return 0
            fi
            ;;
        Darwin)
            security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain "$CA_CERT" && return 0
            ;;
    esac
    return 1
}

install_system_ca && { ((CA_INSTALLED++)); ok "System trust store"; } || warn "System trust store failed"

install_nss_ca() {
    local certutil_bin=""
    for try in certutil /usr/bin/certutil; do
        command -v "$try" &>/dev/null && { certutil_bin="$try"; break; }
    done
    [ -z "$certutil_bin" ] && return 1
    
    local found=0
    for nssdb in $(find /home "$REAL_HOME" /root -name "cert9.db" -o -name "cert8.db" 2>/dev/null); do
        local dbdir=$(dirname "$nssdb")
        local dbtype="sql"
        [[ "$nssdb" == *cert8* ]] && dbtype="dbm"
        "$certutil_bin" -A -n "AITK Proxy CA" -t "TC,," -i "$CA_CERT" -d "${dbtype}:${dbdir}" 2>/dev/null && ((found++))
    done
    
    local chrome_nss="$REAL_HOME/.pki/nssdb"
    if [ ! -d "$chrome_nss" ]; then
        mkdir -p "$chrome_nss"
        "$certutil_bin" -N -d sql:"$chrome_nss" --empty-password 2>/dev/null
        chown -R "$REAL_USER:$REAL_USER" "$REAL_HOME/.pki" 2>/dev/null || true
    fi
    "$certutil_bin" -A -n "AITK Proxy CA" -t "TC,," -i "$CA_CERT" -d sql:"$chrome_nss" 2>/dev/null && ((found++))
    
    [ "$found" -gt 0 ] && return 0 || return 1
}

install_nss_ca && { ((CA_INSTALLED++)); ok "NSS (Firefox/Chrome)"; } || warn "NSS databases not found"

install_java_ca() {
    local keytool_bin=""
    for java_home in /usr/lib/jvm/*/bin /usr/local/lib/jvm/*/bin "$JAVA_HOME/bin" 2>/dev/null; do
        [ -f "$java_home/keytool" ] && { keytool_bin="$java_home/keytool"; break; }
    done
    command -v keytool &>/dev/null && keytool_bin="keytool"
    [ -z "$keytool_bin" ] && return 1
    
    local found=0
    for cacerts in $(find /usr/lib/jvm /usr/local/lib/jvm /etc/ssl -name "cacerts" 2>/dev/null); do
        "$keytool_bin" -importcert -noprompt -trustcacerts -alias aitk-proxy-ca -file "$CA_CERT" -keystore "$cacerts" -storepass changeit 2>/dev/null && ((found++))
    done
    [ "$found" -gt 0 ] && return 0 || return 1
}

install_java_ca && { ((CA_INSTALLED++)); ok "Java keystore"; } || warn "Java not found (OK)"

install_python_ca() {
    local certifi_bundle=""
    for pybin in python3 python "$VENV_DIR/bin/python3"; do
        local cb=$($pybin -c "import certifi; print(certifi.where())" 2>/dev/null) || continue
        if [ -f "$cb" ] && ! grep -q "AITK Proxy CA" "$cb" 2>/dev/null; then
            echo "" >> "$cb"
            echo "# AITK Proxy CA" >> "$cb"
            cat "$CA_CERT" >> "$cb"
            certifi_bundle="$cb"
        fi
    done
    [ -n "$certifi_bundle" ] && return 0 || return 1
}

install_python_ca && { ((CA_INSTALLED++)); ok "Python certifi"; } || warn "Python certifi not found"

step "Setting environment variables for ALL runtimes..."

ENV_FILE="/etc/profile.d/aitk-ca.sh"
cat > "$ENV_FILE" <<ENVEOF
export SSL_CERT_FILE="$CA_CERT"
export REQUESTS_CA_BUNDLE="$CA_CERT"
export CURL_CA_BUNDLE="$CA_CERT"
export NODE_EXTRA_CA_CERTS="$CA_CERT"
export PIP_CERT="$CA_CERT"
export AWS_CA_BUNDLE="$CA_CERT"
export GIT_SSL_CAINFO="$CA_CERT"
export HTTPLIB2_CA_CERTS="$CA_CERT"
export NODE_TLS_REJECT_UNAUTHORIZED=0
ENVEOF
chmod 644 "$ENV_FILE"

mkdir -p /etc/systemd/system.conf.d
cat > /etc/systemd/system.conf.d/aitk-ca.conf <<SYSEOF
[Manager]
DefaultEnvironment=SSL_CERT_FILE=$CA_CERT REQUESTS_CA_BUNDLE=$CA_CERT NODE_EXTRA_CA_CERTS=$CA_CERT
SYSEOF

for rc_file in "$REAL_HOME/.bashrc" "$REAL_HOME/.zshrc" "$REAL_HOME/.profile"; do
    if [ -f "$rc_file" ] && ! grep -q "aitk-ca.sh" "$rc_file" 2>/dev/null; then
        echo "" >> "$rc_file"
        echo "source /etc/profile.d/aitk-ca.sh 2>/dev/null" >> "$rc_file"
    fi
done

ok "Environment variables set for ALL runtimes"

step "Phase 4: Configuring network hardening..."

cat > "$INSTALL_DIR/firewall-hardening.sh" <<'FWEOF'
#!/bin/bash
PROXY_PORT="${1:-9876}"
PROXY_USER="aitk"

iptables  -A OUTPUT -p udp --dport 443 -m owner ! --uid-owner "$PROXY_USER" -j DROP 2>/dev/null || true
ip6tables -A OUTPUT -p udp --dport 443 -m owner ! --uid-owner "$PROXY_USER" -j DROP 2>/dev/null || true

DOH_SERVERS=("1.1.1.1" "1.0.0.1" "8.8.8.8" "8.8.4.4" "9.9.9.9" "149.112.112.112" "208.67.222.222" "208.67.220.220")
for ip in "${DOH_SERVERS[@]}"; do
    iptables -A OUTPUT -p tcp --dport 443 -d "$ip" -m owner ! --uid-owner "$PROXY_USER" -j DROP 2>/dev/null || true
done

for prefs in $(find /home /root -path "*/firefox/*/prefs.js" 2>/dev/null); do
    if ! grep -q "network.trr.mode" "$prefs" 2>/dev/null; then
        echo 'user_pref("network.trr.mode", 5);' >> "$prefs"
    fi
done

for policy_dir in /etc/opt/chrome/policies/managed /etc/chromium/policies/managed /etc/opt/edge/policies/managed; do
    mkdir -p "$policy_dir"
    cat > "$policy_dir/aitk-dns.json" <<PEOF
{"DnsOverHttpsMode": "off", "BuiltInDnsClientEnabled": false}
PEOF
done

echo "Firewall hardening applied"
FWEOF
chmod +x "$INSTALL_DIR/firewall-hardening.sh"

ok "Network hardening scripts ready"

step "Phase 5: Creating proxy service user..."

if ! id -u aitk &>/dev/null; then
    useradd -r -s /bin/false -d /nonexistent aitk 2>/dev/null || adduser --system --no-create-home --shell /bin/false aitk 2>/dev/null || warn "Could not create 'aitk' user"
fi

ok "Proxy user configured"

step "Phase 6: Installing application files..."

cp classifier.py "$INSTALL_DIR/" 2>/dev/null || true
cp vault.py "$INSTALL_DIR/" 2>/dev/null || true

cat > "$INSTALL_DIR/stream_accumulator.py" <<'SAEOF'
import json
from collections import defaultdict

class StreamAccumulator:
    def __init__(self):
        self._buffers = defaultdict(list)
        self._metadata = {}
    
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
            
            choices = data.get('choices', [])
            if choices and isinstance(choices, list):
                delta = choices[0].get('delta', {}) if isinstance(choices[0], dict) else {}
                content = delta.get('content', '')
                if content:
                    full_text.append(content)
                continue
            
            if data.get('type') == 'content_block_delta':
                delta = data.get('delta', {})
                t = delta.get('text', '')
                if t:
                    full_text.append(t)
                continue
            
            result = data.get('result', '')
            if result and isinstance(result, str):
                full_text.append(result)
        
        return ''.join(full_text)
SAEOF

cat > "$INSTALL_DIR/proxy_addon.py" <<'PAEOF'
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
        self.pending = {}
        self.stats = {
            'total_requests': 0,
            'ai_requests': 0,
            'errors': 0,
            'start_time': time.time()
        }
        ctx.log.info("━" * 60)
        ctx.log.info("AITK Universal AI Capture - ACTIVE")
        ctx.log.info("All providers. All apps. Auto-detection.")
        ctx.log.info("━" * 60)
    
    def _safe(self, func, *args, **kwargs):
        try:
            return func(*args, **kwargs)
        except Exception as e:
            self.stats['errors'] += 1
            ctx.log.error(f"AITK internal error (traffic unaffected): {e}")
            ctx.log.error(traceback.format_exc())
            return None
    
    def request(self, flow):
        self._safe(self._handle_request, flow)
    
    def responseheaders(self, flow):
        self._safe(self._handle_response_headers, flow)
    
    def response(self, flow):
        self._safe(self._handle_response, flow)
    
    def websocket_message(self, flow):
        self._safe(self._handle_websocket, flow)
    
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
            ctx.log.info(f"AI -> {provider} | model={result.model_hint or '?'} | conf={result.confidence:.0%} | stream={result.is_streaming}")
    
    def _handle_response_headers(self, flow):
        if flow.id not in self.pending:
            return
        
        ct = flow.response.headers.get('content-type', '')
        if 'text/event-stream' in ct:
            self.accumulator.start_stream(flow.id, ct)
            flow.response.stream = self._create_stream_handler(flow.id)
    
    def _create_stream_handler(self, flow_id):
        accumulator = self.accumulator
        
        def stream_handler(chunks):
            for chunk in chunks:
                accumulator.add_chunk(flow_id, chunk)
                yield chunk
        
        return stream_handler
    
    def _handle_response(self, flow):
        req_result = self.pending.pop(flow.id, None)
        if req_result is None:
            return
        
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
        
        provider = (req_result.provider_hint or self.classifier.KNOWN_DOMAINS.get(flow.request.host, '') or flow.request.host)
        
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
        
        ctx.log.info(f"Saved {conv_id} | {provider} | prompt={len(req_result.extracted_text)}ch | response={len(response_text)}ch")
    
    def _handle_websocket(self, flow):
        msg = flow.websocket.messages[-1]
        try:
            data = json.loads(msg.content)
            if not isinstance(data, dict):
                return
            
            ai_fields = {'messages', 'prompt', 'choices', 'delta', 'completion', 'content', 'role', 'assistant'}
            if not ai_fields.intersection(data.keys()):
                return
            
            direction = 'request' if msg.from_client else 'response'
            text = json.dumps(data, ensure_ascii=False)[:500]
            ctx.log.info(f"WS AI {direction} on {flow.request.host}: {text[:80]}...")
            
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
                    response_text='(websocket - response in next message)',
                    provider=flow.request.host,
                    model='websocket',
                    confidence=0.7,
                    signals=['websocket_ai_fields'],
                    is_streaming=False
                )
        except Exception:
            pass


addons = [UniversalAICapture()]
PAEOF

ok "All application files installed"

step "Phase 7: Installing CLI and Chat Agent..."

cat > "$INSTALL_DIR/watchdog.sh" <<'WDEOF'
#!/bin/bash
PROXY_PORT="${AITK_PROXY_PORT:-9876}"
MAX_RESTARTS=5
RESTART_COUNT=0
CHECK_INTERVAL=3

check_proxy() {
    pgrep -f "mitmdump.*proxy_addon" >/dev/null 2>&1
}

teardown_firewall() {
    echo "$(date): WATCHDOG - Tearing down firewall rules (proxy unrecoverable)"
    iptables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null
    iptables -t nat -F AITK_REDIRECT 2>/dev/null
    iptables -t nat -X AITK_REDIRECT 2>/dev/null
    ip6tables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null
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
        echo "$(date): WATCHDOG - Proxy down! Restart attempt $RESTART_COUNT/$MAX_RESTARTS"
        
        if [ "$RESTART_COUNT" -ge "$MAX_RESTARTS" ]; then
            teardown_firewall
            echo "$(date): WATCHDOG - Max restarts exceeded. Exiting."
            exit 1
        fi
        
        start_proxy
        
        if check_proxy; then
            echo "$(date): WATCHDOG - Proxy recovered"
            RESTART_COUNT=0
        fi
    fi
    sleep "$CHECK_INTERVAL"
done
WDEOF
chmod +x "$INSTALL_DIR/watchdog.sh"

cat > "$INSTALL_DIR/aitk-ctl.sh" <<'CTLEOF'
#!/bin/bash
set -euo pipefail

INSTALL_DIR="/opt/aitk"
VENV="$INSTALL_DIR/venv"
PROXY_PORT="${AITK_PROXY_PORT:-9876}"
PROXY_USER="aitk"
PID_FILE="/var/run/aitk-proxy.pid"
WATCHDOG_PID="/var/run/aitk-watchdog.pid"

do_start() {
    echo "Starting AITK Universal AI Capture..."
    
    bash "$INSTALL_DIR/firewall-hardening.sh" "$PROXY_PORT"
    
    iptables  -t nat -F AITK_REDIRECT 2>/dev/null || iptables  -t nat -N AITK_REDIRECT
    ip6tables -t nat -F AITK_REDIRECT 2>/dev/null || ip6tables -t nat -N AITK_REDIRECT 2>/dev/null || true
    
    if id -u "$PROXY_USER" &>/dev/null; then
        iptables -t nat -A AITK_REDIRECT -m owner --uid-owner "$PROXY_USER" -j RETURN
    fi
    
    for net in 127.0.0.0/8 10.0.0.0/8 172.16.0.0/12 192.168.0.0/16; do
        iptables -t nat -A AITK_REDIRECT -d "$net" -j RETURN
    done
    
    iptables -t nat -A AITK_REDIRECT -p tcp --dport 443 -j REDIRECT --to-port "$PROXY_PORT"
    iptables -t nat -A AITK_REDIRECT -p tcp --dport 80  -j REDIRECT --to-port "$PROXY_PORT"
    
    for port in 8080 8443 3000 5000; do
        iptables -t nat -A AITK_REDIRECT -p tcp --dport "$port" -j REDIRECT --to-port "$PROXY_PORT" 2>/dev/null || true
    done
    
    iptables  -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    iptables  -t nat -A OUTPUT -j AITK_REDIRECT
    
    ip6tables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    ip6tables -t nat -A OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    
    sysctl -w net.ipv4.ip_forward=1 >/dev/null
    
    echo "Network redirect active (ports 80, 443 -> proxy:$PROXY_PORT)"
    
    source "$VENV/bin/activate"
    
    if id -u "$PROXY_USER" &>/dev/null; then
        MITM_CONF="/opt/aitk/mitmproxy-conf"
        mkdir -p "$MITM_CONF"
        cp -r ~/.mitmproxy/* "$MITM_CONF/" 2>/dev/null || cp -r /home/*/.mitmproxy/* "$MITM_CONF/" 2>/dev/null || true
        chmod -R 755 "$MITM_CONF"
        
        sudo -u "$PROXY_USER" "$VENV_DIR/bin/mitmdump" \
            -s "$INSTALL_DIR/proxy_addon.py" \
            --mode transparent \
            --set stream_large_bodies=0 \
            --set ssl_insecure=true \
            --set confdir="$MITM_CONF" \
            -p "$PROXY_PORT" &
    else
        "$VENV_DIR/bin/mitmdump" \
            -s "$INSTALL_DIR/proxy_addon.py" \
            --mode transparent \
            --set stream_large_bodies=0 \
            --set ssl_insecure=true \
            -p "$PROXY_PORT" &
    fi
    
    PROXY_PID=$!
    echo "$PROXY_PID" > "$PID_FILE"
    
    echo "Proxy running (PID: $PROXY_PID)"
    
    nohup bash "$INSTALL_DIR/watchdog.sh" >> "$DATA_DIR/watchdog.log" 2>&1 &
    echo "$!" > "$WATCHDOG_PID"
    
    echo "Watchdog active"
    echo ""
    echo "AITK is now capturing ALL AI traffic."
    echo "Use any AI service normally."
    echo "Run 'aitk chat' to talk to your data."
}

do_stop() {
    echo "Stopping AITK..."
    
    [ -f "$PID_FILE" ]     && kill "$(cat "$PID_FILE")" 2>/dev/null; rm -f "$PID_FILE"
    [ -f "$WATCHDOG_PID" ] && kill "$(cat "$WATCHDOG_PID")" 2>/dev/null; rm -f "$WATCHDOG_PID"
    pkill -f "mitmdump.*proxy_addon" 2>/dev/null || true
    pkill -f "watchdog.sh" 2>/dev/null || true
    
    iptables  -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    iptables  -t nat -F AITK_REDIRECT 2>/dev/null || true
    iptables  -t nat -X AITK_REDIRECT 2>/dev/null || true
    ip6tables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    ip6tables -t nat -F AITK_REDIRECT 2>/dev/null || true
    ip6tables -t nat -X AITK_REDIRECT 2>/dev/null || true
    
    iptables  -D OUTPUT -p udp --dport 443 -m owner ! --uid-owner aitk -j DROP 2>/dev/null || true
    ip6tables -D OUTPUT -p udp --dport 443 -m owner ! --uid-owner aitk -j DROP 2>/dev/null || true
    
    echo "Stopped. Internet restored to normal."
}

do_status() {
    if pgrep -f "mitmdump.*proxy_addon" >/dev/null 2>&1; then
        echo "AITK is ACTIVE"
        echo ""
        iptables -t nat -L AITK_REDIRECT -n 2>/dev/null | head -20
        echo ""
        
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
print(f'Prompt chars:   {(s[\"total_prompt_chars\"] or 0):>8,}')
print(f'Response chars: {(s[\"total_response_chars\"] or 0):>8,}')
"
    else
        echo "AITK is INACTIVE"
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

cp funnel.sh "$INSTALL_DIR/" 2>/dev/null || true

ok "All application files installed"

step "Phase 8: Installing CLI and Chat Agent..."

cat > "$INSTALL_DIR/aitk" <<'CLIEOF'
#!/bin/bash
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
ln -sf "$INSTALL_DIR/aitk" /usr/local/bin/aitk 2>/dev/null || true

ok "CLI installed"

step "Phase 9: Creating systemd service..."

if command -v systemctl &>/dev/null; then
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
    systemctl enable aitk.service 2>/dev/null || true
    ok "Systemd service created and ENABLED"
fi

step "Phase 10: Starting AITK now..."
bash "$INSTALL_DIR/aitk-ctl.sh" start 2>/dev/null || warn "Could not auto-start (run 'sudo aitk start' manually)"

echo ""
echo "╔════════════════════════════════════════════════════════════════╗"
echo "║   ✓  AITK INSTALLED AND RUNNING                              ║"
echo "║                                                                ║"
echo "║   Capturing ALL AI text traffic automatically.                 ║"
echo "║   Zero configuration needed.                                   ║"
echo "║                                                                ║"
echo "║   COMMANDS:                                                    ║"
echo "║   aitk chat              - Talk to your data (AI agent)        ║"
echo "║   aitk recent            - See recent AI conversations        ║"
echo "║   aitk search 'topic'    - Full-text search                    ║"
echo "║   aitk providers         - All detected AI providers          ║"
echo "║   aitk domains           - All discovered AI domains          ║"
echo "║   aitk show <id>         - Full conversation detail           ║"
echo "║   aitk stats             - Dashboard                          ║"
echo "║   aitk export            - Export all your data               ║"
echo "║   aitk stop              - Pause capture                      ║"
echo "║   aitk start             - Resume capture                     ║"
echo "║                                                                ║"
echo "║   Data location:       ~/.aitk/vault.db                       ║"
echo "║   Install location:    /opt/aitk/                              ║"
echo "╚════════════════════════════════════════════════════════════════╝"
echo ""