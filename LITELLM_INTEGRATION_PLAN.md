# LiteLLM Integration Plan for AITK (Python)

## Executive Summary

Your AITK captures AI traffic via MITM proxy. LiteLLM can enhance it by:

1. **Auto-discovering 100+ providers** via LiteLLM's maintained registry
2. **Unified API normalization** for captured traffic analysis
3. **Local AI backend** for conversation summarization/search enhancement
4. **Provider failover routing** for the chat agent's AI backend

---

## Core Integration Opportunities

### 1. Dynamic Provider Discovery Engine [Star] HIGH PRIORITY

**Current State:** `classifier.py` has hardcoded `KNOWN_DOMAINS` dict (~25 providers).

**LiteLLM Enhancement:**

```python
# NEW: src/aitk/providers/litellm_sync.py

import httpx
import json
from pathlib import Path
from typing import Dict, List


class LiteLLMProviderSync:
    """
    Syncs provider list from LiteLLM's maintained registry.
    Updates classifier's KNOWN_DOMAINS dynamically.
    """

    LITELLM_PROVIDERS_URL = (
        "https://raw.githubusercontent.com/BerriAI/litellm/main/"
        "model_prices_and_context_window.json"
    )

    def __init__(self, cache_file: Path = None):
        self.cache_file = cache_file or (
            Path(__file__).parent.parent / "data" / "litellm_providers.json"
        )
        self.cache_file.parent.mkdir(parents=True, exist_ok=True)

    def fetch_providers(self, use_cache: bool = True) -> Dict[str, Dict]:
        """Fetch latest provider config from LiteLLM."""
        # Try cache first
        if use_cache and self.cache_file.exists():
            try:
                return json.loads(self.cache_file.read_text())
            except:
                pass

        # Fetch from GitHub
        try:
            resp = httpx.get(self.LITELLM_PROVIDERS_URL, timeout=10)
            resp.raise_for_status()
            data = resp.json()

            # Cache it
            self.cache_file.write_text(json.dumps(data, indent=2))
            return data
        except Exception as e:
            print(f"Warning: Could not fetch LiteLLM registry: {e}")
            return {}

    def extract_base_urls(self, providers: Dict) -> Dict[str, str]:
        """
        Extract base_url mappings.
        Returns: {"api.openai.com": "OpenAI", ...}
        """
        url_map = {}
        domain_keywords = {
            'openai': 'api.openai.com',
            'anthropic': 'api.anthropic.com',
            'google': 'generativelanguage.googleapis.com',
            'azure': '.openai.azure.com',
            'huggingface': 'api-inference.huggingface.co',
            'cohere': 'api.cohere.ai',
            'together': 'api.together.ai',
            'groq': 'api.groq.com',
            'fireworks': 'api.fireworks.ai',
            'mistral': 'api.mistral.ai',
            'deepseek': 'api.deepseek.com',
            'moonshot': 'api.moonshot.cn',
            'baidu': 'aip.baidubce.com',
            'aliyun': 'dashscope.aliyuncs.com',
        }

        for model_key, config in providers.items():
            if 'base_url' in config:
                provider = model_key.split('/')[0]
                base_url = config['base_url']

                # Map to domain
                for kw, domain in domain_keywords.items():
                    if kw in provider.lower() or kw in base_url.lower():
                        url_map[domain] = provider.title()
                        break

        return url_map

    def update_classifier_domains(self) -> int:
        """
        Hot-update the classifier's KNOWN_DOMAINS at runtime.
        Returns number of new domains added.
        """
        from aitk.classifier import AITrafficClassifier

        providers = self.fetch_providers()
        url_map = self.extract_base_urls(providers)

        # Count new domains
        existing = set(AITrafficClassifier.KNOWN_DOMAINS.keys())
        new_count = 0

        for domain, provider in url_map.items():
            if domain not in existing:
                AITrafficClassifier.KNOWN_DOMAINS[domain] = provider
                new_count += 1

        return new_count


# Usage in classifier initialization
def refresh_provider_list():
    """Call this to update provider list."""
    sync = LiteLLMProviderSync()
    count = sync.update_classifier_domains()
    print(f"Added {count} new provider domains")
```

**Benefits:**
- Auto-discover new providers without code changes
- Support 100+ providers instead of hardcoded ~25
- Cached locally for offline use

---

### 2. Enhanced Chat Agent with LiteLLM [Star] HIGH PRIORITY

**Current State:** `chat_agent_old.py` has `GenericHTTPBackend` that calls single AI endpoint.

**LiteLLM Enhancement:**

```python
# NEW: src/aitk/ai/litellm_backend.py

from typing import Optional, List, Dict
import os


class LiteLLMBackend:
    """
    AI backend using LiteLLM for multi-provider support.
    Replaces GenericHTTPBackend in chat_agent.py
    """

    def __init__(
        self,
        model: str = "gpt-4o-mini",
        api_key: str = None,
        fallback_models: List[str] = None,
    ):
        try:
            import litellm
            self.litellm = litellm
        except ImportError:
            raise ImportError(
                "LiteLLM not installed. Run: pip install litellm"
            )

        self.model = model
        self.api_key = api_key or os.environ.get("LITELLM_API_KEY")
        self.fallback_models = fallback_models or [
            "gpt-4o-mini",
            "claude-3-haiku-20240307",
            "gemini/gemini-1.5-flash",
        ]

        # Set API keys from environment
        self._setup_api_keys()

    def _setup_api_keys(self):
        """Configure API keys for all providers."""
        # OpenAI
        if os.environ.get("OPENAI_API_KEY"):
            self.litellm.openai_key = os.environ["OPENAI_API_KEY"]

        # Anthropic
        if os.environ.get("ANTHROPIC_API_KEY"):
            self.litellm.anthropic_key = os.environ["ANTHROPIC_API_KEY"]

        # Google
        if os.environ.get("GOOGLE_API_KEY"):
            self.litellm.google_key = os.environ["GOOGLE_API_KEY"]

        # Add more as needed...

    def chat(
        self,
        messages: List[Dict],
        max_tokens: int = 500,
        temperature: float = 0.1,
    ) -> Dict:
        """
        Send chat request with automatic failover.

        Args:
            messages: [{"role": "user", "content": "..."}]
            max_tokens: Max response length
            temperature: Sampling temperature

        Returns:
            {
                "text": "...",
                "model": "gpt-4o-mini",
                "provider": "openai",
                "usage": {"prompt": 10, "completion": 50},
                "cost": 0.000123  # USD
            }
        """
        try:
            # Try primary model
            response = self.litellm.completion(
                model=self.model,
                messages=messages,
                max_tokens=max_tokens,
                temperature=temperature,
            )
        except Exception as e:
            # Fallback chain
            print(f"Primary model failed: {e}")
            print("Trying fallback models...")

            for fallback in self.fallback_models:
                try:
                    response = self.litellm.completion(
                        model=fallback,
                        messages=messages,
                        max_tokens=max_tokens,
                        temperature=temperature,
                    )
                    break
                except Exception as fallback_error:
                    print(f"  {fallback} failed: {fallback_error}")
                    continue
            else:
                raise RuntimeError("All models failed")

        # Extract response
        return {
            "text": response.choices[0].message.content,
            "model": response.model,
            "provider": response.model.split("/")[0] if "/" in response.model else "unknown",
            "usage": {
                "prompt": response.usage.prompt_tokens,
                "completion": response.usage.completion_tokens,
                "total": response.usage.total_tokens,
            },
            "cost": self.litellm.cost_calculator.completion_cost(response),
        }

    def summarize_text(self, text: str, max_length: int = 200) -> str:
        """Summarize captured conversation."""
        messages = [
            {
                "role": "system",
                "content": "Summarize concisely in 1-2 sentences.",
            },
            {
                "role": "user",
                "content": f"Summarize: {text[:2000]}",  # Truncate long text
            },
        ]

        result = self.chat(messages, max_tokens=max_length)
        return result["text"]

    def extract_keywords(self, text: str, n_keywords: int = 5) -> List[str]:
        """Extract keywords from conversation."""
        messages = [
            {
                "role": "system",
                "content": f"Extract {n_keywords} keywords as comma-separated list.",
            },
            {
                "role": "user",
                "content": f"Keywords for: {text[:1000]}",
            },
        ]

        result = self.chat(messages, max_tokens=50)
        keywords = result["text"].split(",")
        return [k.strip() for k in keywords if k.strip()]
```

**Usage in Chat Agent:**

```python
# Modified chat_agent.py excerpt

from aitk.ai.litellm_backend import LiteLLMBackend

class ChatAgent:
    def __init__(self):
        # ... existing init ...

        # Use LiteLLM backend if available
        if os.environ.get("LITELLM_API_KEY") or os.environ.get("OPENAI_API_KEY"):
            self.ai_backend = LiteLLMBackend(
                model=os.environ.get("AI_MODEL", "gpt-4o-mini"),
                fallback_models=[
                    "gpt-4o-mini",
                    "claude-3-haiku-20240307",
                    "gemini/gemini-1.5-flash",
                ]
            )
        else:
            self.ai_backend = OfflineBackend()  # Fallback to pattern matching
```

---

### 3. Cost Tracking & Analytics [Yellow] MEDIUM PRIORITY

**New Feature:** Track estimated costs for captured API calls.

```python
# NEW: src/aitk/analytics/cost_tracker.py

from typing import Dict
from ..providers.litellm_sync import LiteLLMProviderSync


class CostTracker:
    """
    Estimates costs for captured AI traffic.
    Uses LiteLLM's pricing database.
    """

    def __init__(self):
        try:
            import litellm
            self.litellm = litellm
        except ImportError:
            self.litellm = None

    def estimate_cost(
        self,
        model: str,
        prompt_tokens: int,
        completion_tokens: int,
    ) -> float:
        """
        Estimate USD cost for API call.

        Args:
            model: Model name (e.g., "gpt-4", "claude-3-sonnet")
            prompt_tokens: Input token count
            completion_tokens: Output token count

        Returns:
            Estimated cost in USD
        """
        if not self.litellm:
            return 0.0

        try:
            cost = self.litellm.cost_calculator.completion_cost(
                model=model,
                prompt_tokens=prompt_tokens,
                completion_tokens=completion_tokens,
            )
            return cost
        except Exception:
            # Unknown model - estimate based on avg pricing
            return (prompt_tokens + completion_tokens) * 0.00002  # Avg: $0.02/1K tokens

    def get_vault_cost_summary(self, vault) -> Dict:
        """
        Calculate total estimated cost for all captured conversations.

        Args:
            vault: Vault instance

        Returns:
            {
                "total_cost_usd": 1.23,
                "by_provider": {"OpenAI": 0.80, "Anthropic": 0.43},
                "by_model": {"gpt-4": 0.50, "claude-3": 0.43},
                "conversation_count": 150
            }
        """
        conversations = vault.conn.execute("""
            SELECT provider, model, prompt_chars, response_chars
            FROM conversations
        """).fetchall()

        total_cost = 0.0
        by_provider = {}
        by_model = {}

        for conv in conversations:
            # Rough token estimation (4 chars ≈ 1 token)
            prompt_tokens = conv["prompt_chars"] // 4
            completion_tokens = conv["response_chars"] // 4

            cost = self.estimate_cost(
                conv["model"],
                prompt_tokens,
                completion_tokens,
            )

            total_cost += cost
            by_provider[conv["provider"]] = by_provider.get(conv["provider"], 0) + cost
            by_model[conv["model"]] = by_model.get(conv["model"], 0) + cost

        return {
            "total_cost_usd": round(total_cost, 2),
            "by_provider": {k: round(v, 2) for k, v in by_provider.items()},
            "by_model": {k: round(v, 2) for k, v in by_model.items()},
            "conversation_count": len(conversations),
        }


# Add to CLI
@app.command()
def costs():
    """Show estimated API costs for captured traffic."""
    from aitk.analytics.cost_tracker import CostTracker
    from aitk import Vault

    vault = Vault()
    tracker = CostTracker()
    summary = tracker.get_vault_cost_summary(vault)

    rprint(f"\n[bold]Estimated API Costs:[/bold]")
    rprint(f"  Total: ${summary['total_cost_usd']:.2f}")
    rprint(f"  Conversations: {summary['conversation_count']}")
    rprint(f"\n[bold]By Provider:[/bold]")
    for provider, cost in summary['by_provider'].items():
        rprint(f"  {provider}: ${cost:.2f}")
```

---

### 4. Enhanced Search with AI Embeddings [Green] OPTIONAL

**Future Enhancement:** Use LiteLLM embeddings for semantic search.

```python
# FUTURE: src/aitk/search/embedding_search.py

from typing import List
import numpy as np


class EmbeddingSearch:
    """
    Semantic search using AI embeddings.
    Requires LiteLLM with embedding support.
    """

    def __init__(self, vault, embedding_model="text-embedding-3-small"):
        self.vault = vault
        self.embedding_model = embedding_model

        try:
            import litellm
            self.litellm = litellm
        except ImportError:
            raise ImportError("LiteLLM required for embeddings")

    def create_embedding(self, text: str) -> np.ndarray:
        """Generate embedding for text."""
        response = self.litellm.embedding(
            model=self.embedding_model,
            input=text,
        )
        return np.array(response.data[0]["embedding"])

    def semantic_search(
        self,
        query: str,
        limit: int = 10,
        threshold: float = 0.7,
    ) -> List[Dict]:
        """
        Search conversations by semantic similarity.

        Args:
            query: Search query
            limit: Max results
            threshold: Minimum similarity score

        Returns:
            List of conversations with similarity scores
        """
        query_embedding = self.create_embedding(query)

        # Get all conversations (optimize with caching in production)
        conversations = self.vault.conn.execute("""
            SELECT id, prompt_text, response_text
            FROM conversations
            ORDER BY timestamp DESC
            LIMIT 100
        """).fetchall()

        results = []
        for conv in conversations:
            # Embed prompt + response
            text = f"{conv['prompt_text']} {conv['response_text']}"
            conv_embedding = self.create_embedding(text)

            # Cosine similarity
            similarity = np.dot(query_embedding, conv_embedding) / (
                np.linalg.norm(query_embedding) * np.linalg.norm(conv_embedding)
            )

            if similarity >= threshold:
                results.append({
                    **dict(conv),
                    "similarity": float(similarity),
                })

        # Sort by similarity
        results.sort(key=lambda x: x["similarity"], reverse=True)
        return results[:limit]
```

---

## Implementation Roadmap

### Phase 1: Foundation (Week 1)

| Task | Files | Priority | Est. Effort |
|------|-------|----------|-------------|
| Install LiteLLM | `requirements.txt` | [Red] CRITICAL | 0.5h |
| Provider sync module | `src/aitk/providers/litellm_sync.py` | [Yellow] HIGH | 2h |
| Update classifier | `src/aitk/classifier.py` | [Yellow] HIGH | 1h |
| Test provider discovery | `src/aitk/test_capture.py` | [Green] MEDIUM | 1h |

### Phase 2: AI Backend (Week 2)

| Task | Files | Priority | Est. Effort |
|------|-------|----------|-------------|
| LiteLLM backend | `src/aitk/ai/litellm_backend.py` | [Yellow] HIGH | 3h |
| Update chat agent | `src/aitk/chat_agent.py` | [Yellow] HIGH | 2h |
| Add failover logic | `src/aitk/ai/litellm_backend.py` | [Green] MEDIUM | 2h |
| Test chat commands | Manual testing | [Green] MEDIUM | 1h |

### Phase 3: Analytics (Week 3)

| Task | Files | Priority | Est. Effort |
|------|-------|----------|-------------|
| Cost tracker | `src/aitk/analytics/cost_tracker.py` | [Green] MEDIUM | 2h |
| CLI cost command | `src/aitk/cli/main.py` | [Green] MEDIUM | 1h |
| Usage dashboard | Web UI (future) |  LOW | 4h |

### Phase 4: Advanced Features (Optional)

| Task | Files | Priority | Est. Effort |
|------|-------|----------|-------------|
| Embedding search | `src/aitk/search/embedding_search.py` |  LOW | 4h |
| Auto-summarization | `src/aitk/ai/litellm_backend.py` |  LOW | 2h |
| Provider analytics | Web dashboard |  LOW | 8h |

---

## Installation

```bash
# Add to requirements.txt
echo "litellm>=1.40.0" >> requirements.txt
echo "httpx>=0.27.0" >> requirements.txt
echo "numpy>=1.26.0" >> requirements.txt  # For embeddings

# Install
pip install -r requirements.txt
```

---

## Configuration

```bash
# .env file (optional)
LITELLM_API_KEY=your-api-key-here
OPENAI_API_KEY=sk-...
ANTHROPIC_API_KEY=sk-ant-...
GOOGLE_API_KEY=...
AI_MODEL=gpt-4o-mini
```

---

## Testing

```bash
# Test provider sync
py -c "
from aitk.providers.litellm_sync import LiteLLMProviderSync
sync = LiteLLMProviderSync()
count = sync.update_classifier_domains()
print(f'Added {count} new providers')
"

# Test LiteLLM backend
py -c "
from aitk.ai.litellm_backend import LiteLLMBackend
backend = LiteLLMBackend()
result = backend.chat([{'role': 'user', 'content': 'Hello!'}])
print(f'Response: {result[\"text\"]}')
print(f'Cost: \${result[\"cost\"]:.4f}')
"

# Test cost tracking
py -m src.aitk.cli.main costs
```

---

## Benefits Summary

| Feature | Before | After LiteLLM |
|---------|--------|---------------|
| Provider Support | ~25 hardcoded | 100+ auto-discovered |
| Chat Agent | Single provider | Multi-provider failover |
| Cost Tracking | None | Estimated USD costs |
| Search | Keyword only | Semantic (embeddings) |
| Maintenance | Manual updates | Auto-sync from LiteLLM |

---

*Generated: 2026-03-27*
