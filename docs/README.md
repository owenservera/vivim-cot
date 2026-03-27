# AITK Documentation

Welcome to the **Universal AI Text Data Sovereignty Toolkit** documentation.

## [Docs] Documentation Structure

### Architecture & Design

- **[Architecture Overview](./architecture/01-architecture-overview.md)** - High-level system architecture and design principles
- **[Solution Design](./architecture/02-solution-design.md)** - Detailed solution design and component interactions
- **[Data Flow Architecture](./architecture/03-data-flow-architecture.md)** - Complete data flow through the system
- **[Security Architecture](./architecture/04-security-architecture.md)** - Security model, TLS interception, and data protection

### Data Acquisition Pipeline

- **[00 - Pipeline Overview](./data-acquisition/00-pipeline-overview.md)** - Complete data flow through the system
- **[01 - Traffic Interception](./data-acquisition/01-traffic-interception.md)** - Network capture and proxy architecture
- **[02 - TLS Decryption](./data-acquisition/02-tls-decryption.md)** - Certificate management and TLS interception
- **[03 - Request Classification](./data-acquisition/03-request-classification.md)** - AI traffic detection and classification
- **[04 - Response Processing](./data-acquisition/04-response-processing.md)** - Response handling and text extraction *(planned)*
- **[05 - Streaming Support](./data-acquisition/05-streaming-support.md)** - SSE and streaming conversation capture *(planned)*
- **[06 - Provider Detection (LiteLLM)](./data-acquisition/06-provider-detection-litellm.md)** - Dynamic API provider loading from LiteLLM
- **[07 - Web App Detection](./data-acquisition/07-web-app-detection.md)** - AI web application detection (ChatGPT, Claude, Gemini, etc.)

### Core Systems

- **[Identification & Tagging](./core-systems/01-identification-tagging.md)** - Provider detection and conversation identification
- **[Storage System](./core-systems/02-storage-system.md)** - SQLite vault, schema, and data management
- **[Search System](./core-systems/03-search-system.md)** - Full-text search and query capabilities
- **[Domain Discovery](./core-systems/04-domain-discovery.md)** - Auto-discovery of new AI providers

### Component Reference

- **[Classifier Module](./components/classifier-module.md)** - AITrafficClassifier detailed reference
- **[Vault Module](./components/vault-module.md)** - Vault storage engine reference
- **[Capture Module](./components/capture-module.md)** - MITM proxy addon and capture pipeline
- **[CLI Module](./components/cli-module.md)** - Command-line interface reference
- **[Certificate Manager](./components/certificate-manager.md)** - CA certificate management
- **[Diagnostics Engine](./components/diagnostics-engine.md)** - Health checks and diagnostics

### Integration Guides

- **[LiteLLM Integration](./integration/litellm-integration.md)** - Provider routing integration
- **[VIVIM Integration](./integration/vivim-integration.md)** - Data sync to VIVIM platform
- **[Web UI Integration](./integration/webui-integration.md)** - Browser-based AI capture

### Deployment & Operations

- **[Installation Guide](./deployment/installation-guide.md)** - Installation and setup
- **[Configuration Guide](./deployment/configuration-guide.md)** - Configuration options and settings
- **[Operations Guide](./deployment/operations-guide.md)** - Running and monitoring
- **[Troubleshooting Guide](./deployment/troubleshooting-guide.md)** - Common issues and solutions

### API Reference

- **[REST API](./api/rest-api.md)** - REST API endpoints (if applicable)
- **[Python API](./api/python-api.md)** - Python module API reference

---

## [Quick] Quick Start

```bash
# Install dependencies
pip install -r requirements.txt

# Install certificates (requires admin)
aitk certs

# Start capturing
aitk start

# View captured conversations
aitk recent

# Search your AI history
aitk search "your query"

# Stop capturing
aitk stop
```

---

##  Key Concepts

### Data Sovereignty
All captured AI conversations are stored **locally** on your machine in a SQLite database. No data leaves your device unless you explicitly export or sync it.

### Provider-Agnostic Detection
AITK detects AI traffic by analyzing the **structure** of conversations, not by maintaining a list of providers. This means it works with:
- All major Western providers (OpenAI, Anthropic, Google, etc.)
- All major Chinese providers (Qwen, Kimi, Ernie, DeepSeek, etc.)
- **Any future provider** that uses HTTPS + JSON

### Three Chokepoints
The architecture intercepts traffic at three critical points:
1. **Network Funnel** - Forces all HTTPS traffic through the proxy
2. **TLS Interception** - Decrypts, classifies, logs, and re-encrypts
3. **DNS Sinkhole** - Auto-discovers new AI provider domains

---

## [Web] Supported Providers

The following providers are **automatically detected** (this list grows automatically):

| Provider | Domains |
|----------|---------|
| OpenAI | api.openai.com |
| Anthropic | api.anthropic.com, api.claude.ai |
| Google | generativelanguage.googleapis.com |
| Qwen/Alibaba | dashscope.aliyuncs.com |
| Kimi/Moonshot | api.moonshot.cn |
| Ernie/Baidu | aip.baidubce.com |
| Zhipu/GLM | open.bigmodel.cn |
| DeepSeek | api.deepseek.com |
| 01.AI/Yi | api.yi.ai, api.lingyiwanwu.com |
| Cohere | api.cohere.ai |
| Mistral | api.mistral.ai |
| Groq | api.groq.com |
| Perplexity | api.perplexity.ai |
| ...and 20+ more | |

---

##  Support

- **GitHub Issues**: Report bugs and feature requests
- **Documentation**: Comprehensive guides in this docs folder
- **Community**: Join discussions and get help

---

## [File] License

MIT License - See LICENSE file for details

---

**Version:** 2.0.0  
**Last Updated:** March 2026
