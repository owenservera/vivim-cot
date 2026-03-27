#!/bin/bash
set -euo pipefail

PROXY_PORT=8080
PROXY_USER="aitk"

detect_os() {
    case "$(uname -s)" in
        Linux*)  echo "linux" ;;
        Darwin*) echo "macos" ;;
        *)       echo "unknown" ;;
    esac
}

setup_linux() {
    echo "Setting up Linux transparent proxy..."
    
    id -u "$PROXY_USER" &>/dev/null || useradd -r -s /bin/false "$PROXY_USER"
    
    iptables -t nat -F AITK_REDIRECT 2>/dev/null || iptables -t nat -N AITK_REDIRECT
    
    iptables -t nat -A AITK_REDIRECT -m owner --uid-owner "$PROXY_USER" -j RETURN
    
    iptables -t nat -A AITK_REDIRECT -d 127.0.0.0/8 -j RETURN
    iptables -t nat -A AITK_REDIRECT -d 10.0.0.0/8 -j RETURN
    iptables -t nat -A AITK_REDIRECT -d 172.16.0.0/12 -j RETURN
    iptables -t nat -A AITK_REDIRECT -d 192.168.0.0/16 -j RETURN
    
    iptables -t nat -A AITK_REDIRECT -p tcp --dport 443 -j REDIRECT --to-port "$PROXY_PORT"
    iptables -t nat -A AITK_REDIRECT -p tcp --dport 80 -j REDIRECT --to-port "$PROXY_PORT"
    
    iptables -t nat -A OUTPUT -j AITK_REDIRECT
    
    sysctl -w net.ipv4.ip_forward=1 2>/dev/null || true
    
    echo "Linux iptables rules active"
}

teardown_linux() {
    echo "Removing Linux iptables rules..."
    iptables -t nat -D OUTPUT -j AITK_REDIRECT 2>/dev/null || true
    iptables -t nat -F AITK_REDIRECT 2>/dev/null || true
    iptables -t nat -X AITK_REDIRECT 2>/dev/null || true
    echo "iptables rules removed"
}

setup_macos() {
    echo "Setting up macOS pf transparent proxy..."
    
    PF_CONF="/etc/pf.anchors/aitk"
    
    mkdir -p "$(dirname "$PF_CONF")"
    
    cat > "$PF_CONF" <<EOF
rdr pass on lo0 proto tcp from any to any port {80, 443} -> 127.0.0.1 port $PROXY_PORT
pass out on en0 route-to lo0 proto tcp from any to any port {80, 443} user != $PROXY_USER
EOF
    
    if ! grep -q "aitk" /etc/pf.conf 2>/dev/null; then
        echo 'rdr-anchor "aitk"' >> /etc/pf.conf
        echo 'anchor "aitk"' >> /etc/pf.conf
    fi
    
    pfctl -a aitk -f "$PF_CONF" 2>/dev/null || true
    pfctl -e 2>/dev/null || true
    
    echo "macOS pf rules active"
}

teardown_macos() {
    echo "Removing macOS pf rules..."
    pfctl -a aitk -F all 2>/dev/null || true
    echo "pf rules removed"
}

install_ca_cert() {
    local CA_CERT="$HOME/.mitmproxy/mitmproxy-ca-cert.pem"
    
    if [ ! -f "$CA_CERT" ]; then
        echo "No CA cert found. Starting mitmproxy once to generate..."
        timeout 3 mitmdump --mode transparent -p "$PROXY_PORT" 2>/dev/null || true
    fi
    
    case "$(detect_os)" in
        linux)
            if [ -f "$CA_CERT" ]; then
                cp "$CA_CERT" /usr/local/share/ca-certificates/aitk-ca.crt 2>/dev/null || sudo cp "$CA_CERT" /usr/local/share/ca-certificates/aitk-ca.crt
                update-ca-certificates 2>/dev/null || true
            fi
            ;;
        macos)
            if [ -f "$CA_CERT" ]; then
                sudo security add-trusted-cert -d -r trustRoot -k /Library/Keychains/System.keychain "$CA_CERT" 2>/dev/null || true
            fi
            ;;
    esac
    
    echo "CA certificate setup complete"
}

case "${1:-}" in
    start)
        install_ca_cert
        case "$(detect_os)" in
            linux) setup_linux ;;
            macos) setup_macos ;;
            *) echo "Unsupported OS"; exit 1 ;;
        esac
        echo ""
        echo "Starting AI capture proxy on port $PROXY_PORT..."
        echo "All HTTPS traffic is being inspected."
        echo "AI conversations are being detected and stored."
        echo ""
        sudo -u "$PROXY_USER" mitmdump \
            -s "$(dirname "$0")/proxy_addon.py" \
            --mode transparent \
            --set stream_large_bodies=0 \
            --set ssl_insecure=true \
            -p "$PROXY_PORT" \
            --set confdir="$HOME/.mitmproxy"
        ;;
    stop)
        echo "Stopping AI capture..."
        pkill -f "mitmdump.*proxy_addon" 2>/dev/null || true
        case "$(detect_os)" in
            linux) teardown_linux ;;
            macos) teardown_macos ;;
        esac
        echo "Stopped"
        ;;
    status)
        if pgrep -f "mitmdump.*proxy_addon" > /dev/null 2>&1; then
            echo "AI capture is ACTIVE"
            echo ""
            python3 -c "
from vault import Vault
v = Vault()
s = v.stats()
print(f\"   Conversations captured: {s['total_conversations']}\")
print(f\"   Unique providers:       {s['unique_providers']}\")  
print(f\"   Unique models:          {s['unique_models']}\")
print(f\"   Unique domains:         {s['unique_domains']}\")
print(f\"   Total prompt chars:     {s['prompt_chars']:,}\")
print(f\"   Total response chars:   {s['response_chars']:,}\")
" 2>/dev/null || echo "   (Vault not available)"
        else
            echo "AI capture is INACTIVE"
        fi
        ;;
    *)
        echo "Usage: $0 {start|stop|status}"
        exit 1
        ;;
esac