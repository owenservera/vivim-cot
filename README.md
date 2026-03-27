# 🔐 Chain of Trust Toolkit

> **Universal AI Text Data Sovereignty Toolkit** — Capture, audit, and own every AI conversation across ALL providers through structural detection, not provider enumeration.

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Platform](https://img.shields.io/badge/platform-Windows%20%7C%20Linux%20%7C%20macOS-lightgrey)](https://github.com/owenservera/vivim-cot)

---

## 📖 Table of Contents

- [Overview](#-overview)
- [Features](#-features)
- [Capabilities](#-capabilities)
- [Quick Start](#-quick-start)
- [Architecture](#-architecture)
- [Roadmap](#-roadmap)
- [Installation](#-installation)
- [Usage](#-usage)
- [Documentation](#-documentation)
- [Contributing](#-contributing)
- [License](#-license)

---

## 🎯 Overview

The **Chain of Trust Toolkit** is a provider-agnostic AI traffic interception and auditing system that captures **ALL** AI conversations by detecting the **structure** of AI interactions at the TLS layer — not by maintaining a list of known providers.

Unlike traditional solutions that require constant updates for new AI providers, this toolkit uses **structural pattern recognition** to identify AI traffic regardless of the provider, domain, or API endpoint. This means it works with **existing AND future AI providers** automatically.

### Why This Matters

- 📊 **Data Sovereignty**: Your AI conversations belong to you. Store them locally in SQLite.
- 🔍 **Complete Audit Trail**: Never lose an AI conversation again. Full-text search across all history.
- 🛡️ **Provider Agnostic**: Works with OpenAI, Anthropic, Google, Qwen, DeepSeek, Groq, and ANY future provider.
- 🏢 **Enterprise Ready**: Compliance, auditing, and data retention for organizations using AI at scale.

---

## ✨ Features

### Core Features

| Feature | Description |
|---------|-------------|
| **🔍 Structural Detection** | Detects AI traffic by conversation patterns, not provider lists |
| **🌐 Universal Provider Support** | Works with ALL current and future AI API providers |
| **💾 Local-First Storage** | All data stored in SQLite — your data never leaves your infrastructure |
| **🔎 Full-Text Search** | Search across all captured conversations instantly |
| **📤 Export Capabilities** | Export data in JSONL or JSON format for backup or analysis |
| **🔐 TLS Interception** | MITM proxy with custom CA for decrypting and logging HTTPS traffic |
| **🎯 Auto-Discovery** | Automatically detects new AI providers through DNS sinkholing |
| **⚡ Real-Time Capture** | Live capture and logging of all AI traffic |

### Advanced Features

- **Network Funnel**: Forces all port 443 traffic through the proxy (iptables/pf/WinDivert)
- **Multi-Platform Support**: Windows (WinDivert), Linux (iptables), macOS (pf)
- **Web UI**: Modern web interface for browsing and searching conversations
- **CLI Interface**: Powerful command-line interface for power users
- **Developer Tools**: Comprehensive testing and debugging utilities
- **Certificate Management**: One-click certificate installation and management

---

## 🚀 Capabilities

### Traffic Interception

```
┌─────────────────────────────────────────────────────────────┐
│                    Network Layer                            │
│  ┌─────────────┐  ┌─────────────┐  ┌─────────────┐         │
│  │   iptables  │  │      pf     │  │   WinDivert │         │
│  │   (Linux)   │  │  (macOS)    │  │  (Windows)  │         │
│  └──────┬──────┘  └──────┬──────┘  └──────┬──────┘         │
│         └────────────────┴────────────────┘                 │
│                          │                                  │
│                          ▼                                  │
│  ┌─────────────────────────────────────────────────────┐   │
│  │              TLS Interception Layer                  │   │
│  │         (mitmproxy + Custom CA Certificate)          │   │
│  └─────────────────────────────────────────────────────┘   │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                   Classification Layer                      │
│  ┌──────────────────────────────────────────────────────┐  │
│  │        Structural Pattern Recognition Engine          │  │
│  │  • Request/Response Structure Analysis                │  │
│  │  • Payload Pattern Matching                          │  │
│  │  • Content-Type Detection                            │  │
│  │  • Endpoint Behavior Analysis                        │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
                          │
                          ▼
┌─────────────────────────────────────────────────────────────┐
│                    Storage Layer                            │
│  ┌──────────────────────────────────────────────────────┐  │
│  │              SQLite Database (Local)                  │  │
│  │  • Full conversation history                          │  │
│  │  • Metadata and timestamps                            │  │
│  │  • Provider identification                            │  │
│  │  • Searchable indexes                                 │  │
│  └──────────────────────────────────────────────────────┘  │
└─────────────────────────────────────────────────────────────┘
```

### Supported AI Providers (Auto-Detected)

The toolkit automatically detects traffic from **ALL** AI providers including:

| Provider | Models | Status |
|----------|--------|--------|
| OpenAI | GPT-4, GPT-3.5, o1, o3 | ✅ Auto-Detected |
| Anthropic | Claude 3.5, Claude 3 | ✅ Auto-Detected |
| Google | Gemini Pro, Gemini Ultra | ✅ Auto-Detected |
| Qwen/Alibaba | Qwen 2.5, Qwen Max | ✅ Auto-Detected |
| DeepSeek | DeepSeek V3, DeepSeek R1 | ✅ Auto-Detected |
| xAI/Grok | Grok-2, Grok-3 | ✅ Auto-Detected |
| Meta | Llama 3, Llama 3.1 | ✅ Auto-Detected |
| Mistral | Mistral Large, Mixtral | ✅ Auto-Detected |
| Cohere | Command R+, Command | ✅ Auto-Detected |
| Groq | LPU Inference | ✅ Auto-Detected |
| Perplexity | pplx-70b-online | ✅ Auto-Detected |
| Together | Llama, Mistral, Qwen | ✅ Auto-Detected |
| Fireworks | FireLLaMA, FireMixtral | ✅ Auto-Detected |
| 01.AI/Yi | Yi-Large, Yi-Medium | ✅ Auto-Detected |
| Kimi/Moonshot | moonshot-v1 | ✅ Auto-Detected |
| Zhipu/GLM | GLM-4, GLM-Edge | ✅ Auto-Detected |
| Ernie/Baidu | ERNIE Bot 4.0 | ✅ Auto-Detected |
| SambaNova | Llama 3.1 405B | ✅ Auto-Detected |
| Cerebras | Llama 3.1 70B | ✅ Auto-Detected |
| Replicate | Various open models | ✅ Auto-Detected |
| HuggingFace | Inference API | ✅ Auto-Detected |
| **ANY FUTURE PROVIDER** | **Unknown APIs** | ✅ **Auto-Detected** |

---

## 🛠️ Quick Start

### Prerequisites

- Python 3.8+
- pip (Python package manager)
- Root/Administrator privileges (for network redirection)

### Installation

```bash
# Clone the repository
git clone https://github.com/owenservera/vivim-cot.git
cd vivim-cot/TOOLKIT

# Install dependencies
pip install -r requirements.txt

# Install root CA certificate (one-time setup)
# Windows:
install-cert.bat

# Linux/macOS:
sudo ./install.sh
```

### Start Capturing

```bash
# Start the toolkit (requires admin/root)
# Windows:
python aitk start

# Linux/macOS:
sudo ./aitk start

# View captured conversations
./aitk recent

# Search your AI history
./aitk search "your query"

# Stop capturing
./aitk stop
```

### Web UI (Optional)

```bash
# Start the web interface
start-webui.bat  # Windows
# or
python -m src.webui.server  # All platforms

# Open browser to http://localhost:8080
```

---

## 🏗️ Architecture

### Three-Layer Interception

1. **Network Funnel** — Redirects all port 443 traffic through the proxy
   - Linux: `iptables` rules
   - macOS: `pf` (packet filter)
   - Windows: `WinDivert` packet capture

2. **TLS Interception** — Decrypts, classifies, logs, re-encrypts
   - Custom CA certificate for MITM
   - mitmproxy addon for traffic processing
   - Real-time classification engine

3. **DNS Sinkhole** — Logs all domains to auto-discover new AI providers
   - Automatic provider discovery
   - Domain pattern recognition
   - Endpoint mapping

### Project Structure

```
TOOLKIT/
├── src/
│   ├── aitk/          # Main CLI application
│   ├── classifier/    # Traffic classification engine
│   ├── proxy/         # MITM proxy addon
│   ├── vault/         # SQLite storage layer
│   └── webui/         # Web interface
├── certs/             # CA certificates
├── docs/              # Documentation
├── tests/             # Test suite
├── webui/             # Frontend assets
├── requirements.txt   # Python dependencies
├── pyproject.toml     # Project configuration
├── config.example.yaml # Configuration template
├── install-cert.bat   # Windows certificate installer
├── install.sh         # Unix installer script
└── funnel.sh          # Network funnel setup
```

---

## 📋 Roadmap

### ✅ Completed (v1.0)

- [x] Core MITM proxy infrastructure
- [x] Structural pattern recognition classifier
- [x] SQLite storage layer
- [x] CLI interface
- [x] Windows certificate management
- [x] Network funnel (Linux/Windows)
- [x] Web UI foundation
- [x] Full-text search
- [x] Export functionality (JSONL/JSON)

### 🚧 In Progress (v1.1)

- [ ] Enhanced web UI with real-time updates
- [ ] Advanced search filters (date range, provider, model)
- [ ] Conversation threading and context tracking
- [ ] Admin dashboard for certificate management
- [ ] macOS network funnel (pf)
- [ ] Docker containerization
- [ ] Automated testing suite

### 📅 Planned (v1.2 - Q2 2026)

- [ ] Multi-user support with authentication
- [ ] Role-based access control (RBAC)
- [ ] Audit log export for compliance
- [ ] Integration with SIEM systems
- [ ] Real-time alerting and notifications
- [ ] API for programmatic access
- [ ] Plugin system for custom classifiers

### 🔮 Future (v2.0+)

- [ ] Distributed deployment for enterprises
- [ ] Centralized management console
- [ ] Machine learning-based anomaly detection
- [ ] Automated compliance reporting (GDPR, SOC2)
- [ ] Integration with VIVIM ecosystem
- [ ] Mobile app for on-the-go access
- [ ] Cloud sync option (end-to-end encrypted)

---

## 📦 Installation

### Windows

```powershell
# Clone repository
git clone https://github.com/owenservera/vivim-cot.git
cd vivim-cot\TOOLKIT

# Install Python dependencies
pip install -r requirements.txt

# Install CA certificate (run as Administrator)
.\install-cert-complete.bat

# Verify installation
python -m src.aitk --version
```

### Linux

```bash
# Clone repository
git clone https://github.com/owenservera/vivim-cot.git
cd vivim-cot/TOOLKIT

# Install Python dependencies
pip install -r requirements.txt

# Install CA certificate
sudo ./install.sh

# Set up network funnel
sudo ./funnel.sh enable

# Verify installation
python -m src.aitk --version
```

### macOS

```bash
# Clone repository
git clone https://github.com/owenservera/vivim-cot.git
cd vivim-cot/TOOLKIT

# Install Python dependencies
pip install -r requirements.txt

# Install CA certificate (manual)
# 1. Open certs/mitmproxy-ca-cert.pem in Keychain Access
# 2. Move to "System" keychain
# 3. Set trust to "Always Trust"

# Verify installation
python -m src.aitk --version
```

### Docker (Coming Soon)

```bash
docker pull owenservera/vivim-cot:latest
docker run -d --name vivim-cot \
  --network host \
  -v ./data:/app/data \
  owenservera/vivim-cot:latest
```

---

## 💻 Usage

### CLI Commands

```bash
# Start capturing
python -m src.aitk start

# Stop capturing
python -m src.aitk stop

# View status
python -m src.aitk status

# View recent conversations
python -m src.aitk recent
python -m src.aitk recent -n 50  # Last 50

# Search conversations
python -m src.aitk search "query"
python -m src.aitk search --provider openai "prompt engineering"

# Export data
python -m src.aitk export --format jsonl --output backup.jsonl
python -m src.aitk export --format json --output backup.json

# List providers
python -m src.aitk providers

# View help
python -m src.aitk --help
```

### Web UI

Access the web interface at `http://localhost:8080` after starting:

```bash
python -m src.webui.server
```

Features:
- 📊 Dashboard with traffic statistics
- 🔎 Advanced search with filters
- 📜 Conversation browser
- 📤 Export functionality
- ⚙️ Settings and configuration

---

## 📚 Documentation

| Document | Description |
|----------|-------------|
| [Architecture](ARCHITECTURE_UNIFIED_ROUTING.md) | Unified routing architecture documentation |
| [Installation Guide](CERTIFICATE_INSTALLATION_GUIDE.md) | Complete certificate installation guide |
| [User Guide](HOW_TO_GUIDE.md) | How-to guide for common tasks |
| [Testing Guide](TESTING_GUIDE.md) | Testing procedures and tools |
| [WebUI Guide](WEBUI_COMPREHENSIVE_PLAN.md) | Web UI documentation |
| [Integration Guide](INTEGRATION_PLAN_AITK_TO_VIVIM.md) | VIVIM integration plan |

---

## 🤝 Contributing

Contributions are welcome! Please read our contributing guidelines before submitting PRs.

### Development Setup

```bash
# Clone and setup
git clone https://github.com/owenservera/vivim-cot.git
cd vivim-cot/TOOLKIT

# Create virtual environment
python -m venv .venv
source .venv/bin/activate  # Linux/macOS
.venv\Scripts\activate     # Windows

# Install dev dependencies
pip install -r requirements.txt
pip install pytest pytest-cov black ruff

# Run tests
pytest tests/

# Run linter
ruff check src/
```

### Reporting Issues

- Use GitHub Issues for bug reports and feature requests
- Include detailed steps to reproduce
- Provide system information and logs

---

## 📄 License

This project is licensed under the MIT License — see the [LICENSE](LICENSE) file for details.

---

## 🙏 Acknowledgments

- [mitmproxy](https://mitmproxy.org/) — The incredible MITM proxy that makes this possible
- [WinDivert](https://www.reqrypt.org/windivert.html) — Windows packet capture library
- All open-source AI providers for their public APIs

---

## 📬 Contact

- **Repository**: [github.com/owenservera/vivim-cot](https://github.com/owenservera/vivim-cot)
- **Issues**: [GitHub Issues](https://github.com/owenservera/vivim-cot/issues)

---

<div align="center">

**Made with ❤️ for data sovereignty**

[⬆ Back to Top](#-chain-of-trust-toolkit)

</div>
