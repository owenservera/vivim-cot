# Provider Detection Correction: Dynamic LiteLLM Integration

**Date:** March 27, 2026  
**Issue:** Documentation incorrectly stated provider list was hardcoded  
**Resolution:** Updated to reflect dynamic LiteLLM-powered provider detection

---

## Correction Summary

### ❌ Previous Documentation (Incorrect)

The documentation incorrectly implied that provider domains were **hardcoded** in the classifier:

```python
# INCORRECT: Documentation suggested static list
KNOWN_DOMAINS = {
    "api.openai.com": "OpenAI",
    "api.anthropic.com": "Anthropic",
    # ... fixed list
}
```

This gave the impression that:
- New providers required code changes
- Provider list was manually maintained
- System couldn't detect unknown providers

### ✅ Corrected Documentation

The provider list is **dynamically loaded** from [LiteLLM's maintained registry](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json):

```python
# CORRECT: Dynamic provider sync
from aitk.providers.litellm_sync import LiteLLMProviderSync

sync = LiteLLMProviderSync()
count = sync.update_classifier_domains(force_refresh=True)
print(f"Added {count} new providers")

# KNOWN_DOMAINS is populated at runtime from LiteLLM
# Supports 100+ providers automatically
```

---

## How It Actually Works

### Architecture

```
┌─────────────────────────────────────────────────────────────────┐
│              DYNAMIC PROVIDER DETECTION                         │
├─────────────────────────────────────────────────────────────────┤
│                                                                 │
│  LiteLLM Registry (GitHub)                                      │
│  • 100+ providers                                               │
│  • Community-maintained                                         │
│  • Updated regularly                                            │
│                                                                 │
│       ↓ (HTTP GET, cached 24h)                                  │
│                                                                 │
│  AITK LiteLLMProviderSync                                       │
│  • Fetches provider data                                        │
│  • Extracts API domains from base_url fields                    │
│  • Maps domains to provider labels                              │
│  • Caches locally (~/.aitk/data/)                               │
│                                                                 │
│       ↓ (runtime update)                                         │
│                                                                 │
│  AITrafficClassifier.KNOWN_DOMAINS                              │
│  • Populated at runtime                                         │
│  • Seed list as fallback                                        │
│  • Hot-swappable without restart                                │
│                                                                 │
│       ↓ (classification)                                         │
│                                                                 │
│  Classification Engine                                          │
│  • Checks requests against KNOWN_DOMAINS                        │
│  • Match → +15 points (high confidence)                         │
│  • No match → Structural analysis                               │
│                                                                 │
└─────────────────────────────────────────────────────────────────┘
```

### Sync Process

1. **Startup**: Check cache (~/.aitk/data/litellm_providers.json)
2. **If fresh (< 24h)**: Use cached data
3. **If stale (> 24h)**: Fetch from LiteLLM GitHub
4. **Parse**: Extract domains from 5000+ model entries
5. **Update**: Hot-update KNOWN_DOMAINS at runtime
6. **Cache**: Save to local data directory
7. **Log**: Report number of new domains added

---

## Key Benefits

### 1. Automatic New Provider Detection

```
New provider launches tomorrow?
→ LiteLLM adds it to registry
→ AITK fetches updated list (within 24h)
→ Your classifier detects it automatically
→ No code changes needed
```

### 2. Community-Maintained

```
LiteLLM community maintains provider definitions
→ 100+ providers supported
→ Regular updates
→ Accurate provider information
→ No manual maintenance required
```

### 3. Fallback Mechanisms

```
Network unavailable?
→ Use cached data (24h cache)

Cache missing?
→ Use seed list (core providers)

Seed list empty?
→ Fall back to structural analysis (still works!)
```

---

## Supported Providers

### Dynamic Loading from LiteLLM (100+)

**Western Providers:**
- OpenAI (GPT-4, GPT-3.5, etc.)
- Anthropic (Claude 3, etc.)
- Google (Gemini, PaLM)
- Azure OpenAI
- Cohere, Mistral AI, Groq
- Perplexity, Fireworks, Together AI
- Replicate, HuggingFace
- And 50+ more...

**Chinese Providers:**
- Qwen/Alibaba (DashScope)
- Kimi/Moonshot
- Ernie/Baidu
- Zhipu/GLM
- DeepSeek, MiniMax, 01.AI/Yi
- iFlytek Spark, Tencent Hunyuan
- And 20+ more...

**Inference Platforms:**
- NVIDIA, Databricks, Snowflake
- IBM Watsonx, AI21, Baseten
- vLLM, And 30+ more...

---

## Documentation Updates

### Files Updated

1. **docs/architecture/01-architecture-overview.md**
   - Added "Provider Detection: Dynamic (LiteLLM-Powered)" section
   - Clarified that domains are NOT hardcoded
   - Added sync command examples

2. **docs/data-acquisition/06-provider-detection-litellm.md** (NEW)
   - Comprehensive guide to dynamic provider detection
   - API reference for LiteLLMProviderSync
   - Cache management documentation
   - Migration guide from hardcoded approach

3. **docs/README.md**
   - Added reference to new provider detection document
   - Updated data acquisition pipeline index

4. **docs/DOCUMENTATION_COMPLETION_REPORT.md**
   - Noted correction in provider detection documentation

### Files to Update (If They Exist)

- Any documents showing hardcoded provider lists
- README files with outdated provider information
- Tutorial/guide documents with manual provider addition instructions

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
  ...
```

---

## Code Examples

### Basic Usage

```python
from aitk import AITrafficClassifier
from aitk.providers.litellm_sync import LiteLLMProviderSync

# Ensure providers are synced
sync = LiteLLMProviderSync()
sync.update_classifier_domains()

# Use classifier (now has 100+ providers)
classifier = AITrafficClassifier()

result = classifier.classify_request(
    url="https://api.new-provider.com/v1/chat",
    host="api.new-provider.com",
    method="POST",
    headers={"content-type": "application/json"},
    body=b'{"messages": [{"role": "user", "content": "Hello"}]}',
)

# If new-provider.com is in LiteLLM registry:
# - result.provider_hint will be set
# - +15 points for known domain
```

### Manual Sync

```python
from aitk.providers.litellm_sync import LiteLLMProviderSync

sync = LiteLLMProviderSync()

# Force refresh from LiteLLM
count = sync.update_classifier_domains(force_refresh=True)
print(f"Added {count} new provider domains")

# Get statistics
stats = sync.get_provider_stats()
print(f"Total known domains: {stats['total_domains']}")
print(f"Unique providers: {stats['unique_providers']}")
print(f"Last sync: {stats['last_sync']}")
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

## Migration Guide

### From Hardcoded List

**Old Approach (Deprecated):**
```python
# ❌ Don't: Manually maintain provider list
KNOWN_DOMAINS = {
    "api.openai.com": "OpenAI",
    "api.anthropic.com": "Anthropic",
    # ... manually add each provider
}
```

**New Approach (Recommended):**
```python
# ✅ Do: Use LiteLLM sync
from aitk.providers.litellm_sync import LiteLLMProviderSync

sync = LiteLLMProviderSync()
sync.update_classifier_domains()  # Auto-loads 100+ providers

# Add custom overrides only
CUSTOM_DOMAINS = {
    "api.mycompany.com": "MyCompany AI",  # Your custom provider
}
```

---

## References

- [Provider Detection Documentation](./data-acquisition/06-provider-detection-litellm.md)
- [LiteLLM Provider Registry](https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json)
- [Architecture Overview](./architecture/01-architecture-overview.md)
- [Request Classification](./data-acquisition/03-request-classification.md)

---

## Summary

✅ **Provider domains are dynamically loaded from LiteLLM**  
✅ **100+ providers supported automatically**  
✅ **No code changes needed for new providers**  
✅ **24-hour cache with fallback mechanisms**  
✅ **Documentation updated to reflect correct behavior**
