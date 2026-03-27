# Provider Detection: LiteLLM Integration

**Version:** 2.0.0  
**Last Updated:** March 2026  
**Status:** Production

---

## Overview

AITK **dynamically loads** AI provider domains from [LiteLLM's maintained registry](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json). This ensures:

- ✅ **Automatic detection** of new providers without code changes
- ✅ **Always up-to-date** provider list (100+ providers)
- ✅ **Community-maintained** provider definitions
- ✅ **Zero configuration** for users

### Key Point

> **Provider domains are NOT hardcoded.** The KNOWN_DOMAINS dictionary is populated at runtime from LiteLLM's comprehensive provider database.

---

## Architecture

### Provider Sync Flow

```
┌─────────────────────────────────────────────────────────────────────┐
│                    PROVIDER DETECTION ARCHITECTURE                  │
├─────────────────────────────────────────────────────────────────────┤
│                                                                     │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  LiteLLM Provider Registry                                    │ │
│  │  ─────────────────────────────                                │ │
│  │  GitHub: BerriAI/litellm                                      │ │
│  │  File: model_prices_and_context_window.json                   │ │
│  │  Updated: Community-maintained                                │ │
│  │  Providers: 100+                                              │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              │ HTTP GET (cached 24h)                │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  AITK LiteLLMProviderSync                                     │ │
│  │  ────────────────────────────                                 │ │
│  │  • Fetches provider data from LiteLLM                         │ │
│  │  • Extracts API domains from base_url fields                  │ │
│  │  • Maps domains to provider labels                            │ │
│  │  • Caches locally (~/.aitk/data/)                             │ │
│  │  • Auto-refreshes every 24 hours                              │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              │ Runtime update                       │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  AITrafficClassifier.KNOWN_DOMAINS                            │ │
│  │  ─────────────────────────────────────                        │ │
│  │  • Populated at runtime                                       │ │
│  │  • Seed list available as fallback                            │ │
│  │  • Hot-swappable without restart                              │ │
│  │  • Used for +15 point signal in classification                │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                              │                                      │
│                              ▼                                      │
│  ┌───────────────────────────────────────────────────────────────┐ │
│  │  Classification Engine                                        │ │
│  │  ─────────────────────                                        │ │
│  │  • Checks incoming requests against KNOWN_DOMAINS             │ │
│  │  • Match found → +15 points (high confidence)                 │ │
│  │  • No match → Continue with structural analysis               │ │
│  └───────────────────────────────────────────────────────────────┘ │
│                                                                     │
└─────────────────────────────────────────────────────────────────────┘
```

### Sync Process

```
┌──────────────────────────────────────────────────────────────────────┐
│                      PROVIDER SYNC SEQUENCE                          │
├──────────────────────────────────────────────────────────────────────┤
│                                                                      │
│  1. AITK Starts                                                     │
│         │                                                            │
│         ▼                                                            │
│  2. Check Cache (~/.aitk/data/litellm_providers.json)               │
│         │                                                            │
│         ├─ FRESH (< 24h) ──▶ Use cached data                        │
│         │                                                            │
│         └─ STALE (> 24h) ──▶ Fetch from LiteLLM GitHub              │
│                              │                                       │
│                              ▼                                       │
│  3. Fetch https://raw.githubusercontent.com/.../model_prices...     │
│         │                                                            │
│         ▼                                                            │
│  4. Parse JSON (5000+ model entries)                                │
│         │                                                            │
│         ▼                                                            │
│  5. Extract Domains from base_url fields                            │
│         │                                                            │
│         ▼                                                            │
│  6. Update AITrafficClassifier.KNOWN_DOMAINS                        │
│         │                                                            │
│         ▼                                                            │
│  7. Cache to ~/.aitk/data/                                          │
│         │                                                            │
│         ▼                                                            │
│  8. Log: "Added X new provider domains"                             │
│                                                                      │
└──────────────────────────────────────────────────────────────────────┘
```

---

## LiteLLMProviderSync Module

### API Reference

```python
from aitk.providers.litellm_sync import LiteLLMProviderSync

# Initialize
sync = LiteLLMProviderSync()

# Update classifier domains
count = sync.update_classifier_domains(force_refresh=False)
print(f"Added {count} new domains")

# Get statistics
stats = sync.get_provider_stats()
print(f"Total domains: {stats['total_domains']}")
print(f"Unique providers: {stats['unique_providers']}")
```

### Methods

#### `fetch_providers(use_cache=True, force_refresh=False)`

Fetch latest provider config from LiteLLM.

```python
# Use cache if fresh (< 24h)
providers = sync.fetch_providers()

# Force refresh from GitHub
providers = sync.fetch_providers(force_refresh=True)
```

#### `extract_provider_domains(providers)`

Extract domain → provider mappings from LiteLLM data.

```python
domains = sync.extract_provider_domains(providers)
# Returns: {"api.openai.com": "OpenAI", "api.anthropic.com": "Anthropic", ...}
```

#### `update_classifier_domains(force_refresh=False)`

Hot-update the classifier's KNOWN_DOMAINS at runtime.

```python
# Update if cache is stale
count = sync.update_classifier_domains()

# Force refresh
count = sync.update_classifier_domains(force_refresh=True)
```

#### `get_provider_stats()`

Get statistics about known providers.

```python
stats = sync.get_provider_stats()
# Returns:
# {
#   "total_domains": 150,
#   "unique_providers": 85,
#   "providers": {
#     "OpenAI": {"domain_count": 3, "domains": [...]},
#     ...
#   },
#   "cache_file": "...",
#   "last_sync": "2026-03-27T10:00:00"
# }
```

---

## Domain Mapping

### Seed Mappings (Fallback)

These are used if LiteLLM is unavailable:

```python
DOMAIN_KEYWORDS = {
    'openai': {'domains': ['api.openai.com'], 'label': 'OpenAI'},
    'anthropic': {'domains': ['api.anthropic.com'], 'label': 'Anthropic'},
    'google': {'domains': ['generativelanguage.googleapis.com'], 'label': 'Google'},
    'azure': {'domains': ['openai.azure.com'], 'label': 'Azure OpenAI'},
    'huggingface': {'domains': ['api-inference.huggingface.co'], 'label': 'HuggingFace'},
    'cohere': {'domains': ['api.cohere.ai'], 'label': 'Cohere'},
    'groq': {'domains': ['api.groq.com'], 'label': 'Groq'},
    'fireworks': {'domains': ['api.fireworks.ai'], 'label': 'Fireworks'},
    'mistral': {'domains': ['api.mistral.ai'], 'label': 'Mistral'},
    'deepseek': {'domains': ['api.deepseek.com'], 'label': 'DeepSeek'},
    'moonshot': {'domains': ['api.moonshot.cn'], 'label': 'Moonshot/Kimi'},
    'baidu': {'domains': ['aip.baidubce.com'], 'label': 'Ernie/Baidu'},
    'aliyun': {'domains': ['dashscope.aliyuncs.com'], 'label': 'Qwen/Alibaba'},
    'zhipu': {'domains': ['open.bigmodel.cn'], 'label': 'Zhipu/GLM'},
    'minimax': {'domains': ['api.minimax.chat'], 'label': 'MiniMax'},
    'yi': {'domains': ['api.yi.ai', 'api.lingyiwanwu.com'], 'label': '01.AI/Yi'},
    'perplexity': {'domains': ['api.perplexity.ai'], 'label': 'Perplexity'},
    'replicate': {'domains': ['api.replicate.com'], 'label': 'Replicate'},
    'sambanova': {'domains': ['api.sambanova.ai'], 'label': 'SambaNova'},
    'cerebras': {'domains': ['api.cerebras.ai'], 'label': 'Cerebras'},
    'xAI': {'domains': ['api.x.ai'], 'label': 'xAI/Grok'},
    # ... 80+ more
}
```

### Dynamic Mappings (from LiteLLM)

Extracted from LiteLLM's provider data:

```python
# Example extraction from LiteLLM data:
{
    "openai/gpt-4": {
        "base_url": "https://api.openai.com/v1",
        "litellm_provider": "openai"
    },
    "anthropic/claude-3": {
        "base_url": "https://api.anthropic.com",
        "litellm_provider": "anthropic"
    },
    # ... 5000+ model entries
}

# Extracted domains:
# - api.openai.com → OpenAI
# - api.anthropic.com → Anthropic
# - ... (all providers with base_url)
```

---

## CLI Usage

### Sync Providers

```bash
# Sync provider list (uses cache if fresh)
aitk providers --refresh

# Force refresh from LiteLLM
aitk providers --refresh --force

# Show provider statistics
aitk providers --stats
```

### Example Output

```bash
$ aitk providers --stats

============================================================
  AITK Provider Statistics
============================================================

Total domains: 150
Unique providers: 85
Cache file: C:\Users\...\AppData\Local\aitk\data\litellm_providers.json
Cache exists: True
Last sync: 2026-03-27T10:00:00

Top 10 providers by domain count:
  • OpenAI: 5 domains
  • Anthropic: 3 domains
  • Google: 4 domains
  • Azure OpenAI: 8 domains
  • HuggingFace: 6 domains
  • ...
```

---

## Cache Management

### Cache Location

```
Windows: %LOCALAPPDATA%\aitk\data\litellm_providers.json
Linux:   ~/.aitk/data/litellm_providers.json
macOS:   ~/.aitk/data/litellm_providers.json
```

### Cache Behavior

| Condition | Behavior |
|-----------|----------|
| Cache fresh (< 24h) | Use cached data |
| Cache stale (> 24h) | Fetch from LiteLLM |
| Network error | Use cached data (fallback) |
| No cache + network error | Use seed list |

### Manual Cache Clear

```bash
# Delete cache file
rm ~/.aitk/data/litellm_providers.json  # Linux/macOS
del %LOCALAPPDATA%\aitk\data\litellm_providers.json  # Windows

# Force refresh on next run
aitk providers --refresh --force
```

---

## Supported Providers (Sample)

From LiteLLM's registry (100+ total):

### Western Providers
- OpenAI (GPT-4, GPT-3.5, etc.)
- Anthropic (Claude 3, etc.)
- Google (Gemini, PaLM)
- Azure OpenAI
- Cohere
- Mistral AI
- Groq
- Perplexity
- Fireworks
- Together AI
- Replicate
- HuggingFace

### Chinese Providers
- Qwen/Alibaba (DashScope)
- Kimi/Moonshot
- Ernie/Baidu
- Zhipu/GLM
- DeepSeek
- MiniMax
- 01.AI/Yi
- iFlytek Spark
- Tencent Hunyuan

### Inference Platforms
- NVIDIA
- Databricks
- Snowflake
- IBM Watsonx
- AI21
- Baseten
- vLLM
- And 70+ more...

---

## Error Handling

### Network Unavailable

```python
# If LiteLLM fetch fails, use cached data
try:
    providers = sync.fetch_providers()
except httpx.HTTPError:
    providers = sync._load_cache()  # Fallback to cache

# If cache also missing, use seed list
if not providers:
    providers = SEED_DOMAINS  # Built-in fallback
```

### Invalid LiteLLM Data

```python
# Validate LiteLLM data structure
if not isinstance(data, dict):
    logger.error("Invalid LiteLLM data format")
    return {}

# Extract safely
for model_key, config in data.items():
    if not isinstance(config, dict):
        continue  # Skip invalid entries
    
    base_url = config.get('base_url', '')
    # ... process valid entries
```

---

## Best Practices

### For Users

1. **Run sync periodically**: `aitk providers --refresh` (once a week)
2. **Check stats**: `aitk providers --stats` to verify sync
3. **Force refresh** if detecting new providers: `--force` flag

### For Developers

1. **Import sync at startup**:
   ```python
   from aitk.providers.litellm_sync import sync_providers
   sync_providers()  # Ensure fresh provider list
   ```

2. **Handle network errors gracefully**:
   ```python
   try:
       count = sync.update_classifier_domains()
   except Exception as e:
       logger.warning(f"Provider sync failed: {e}, using cache")
   ```

3. **Log sync results**:
   ```python
   logger.info(f"Provider sync complete: {len(KNOWN_DOMAINS)} domains")
   ```

---

## Migration from Hardcoded List

### Old Approach (Deprecated)

```python
# ❌ DON'T: Hardcoded provider list
KNOWN_DOMAINS = {
    "api.openai.com": "OpenAI",
    "api.anthropic.com": "Anthropic",
    # ... static list
}
```

### New Approach (Recommended)

```python
# ✅ DO: Dynamic provider sync
from aitk.providers.litellm_sync import LiteLLMProviderSync

sync = LiteLLMProviderSync()
sync.update_classifier_domains()  # Load from LiteLLM

# KNOWN_DOMAINS now populated dynamically
```

---

## References

- [LiteLLM Provider Registry](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json)
- [Request Classification](./03-request-classification.md)
- [Identification & Tagging](../core-systems/01-identification-tagging.md)
