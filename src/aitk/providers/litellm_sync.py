"""
LiteLLM Provider Sync Module

Dynamically syncs AI provider list from LiteLLM's maintained registry.
Updates classifier's KNOWN_DOMAINS at runtime.

Usage:
    py -m src.aitk.providers.litellm_sync
"""

import json
import logging
import sys
from datetime import datetime, timedelta
from pathlib import Path

import httpx

# Ensure src is in path
src_path = Path(__file__).parent.parent
if str(src_path) not in sys.path:
    sys.path.insert(0, str(src_path))

logger = logging.getLogger("aitk.providers")

# Create data directory for cache
DATA_DIR = Path(__file__).parent.parent / "data"
DATA_DIR.mkdir(parents=True, exist_ok=True)
CACHE_FILE = DATA_DIR / "litellm_providers.json"


class LiteLLMProviderSync:
    """
    Syncs provider list from LiteLLM's maintained registry.
    Updates classifier's KNOWN_DOMAINS dynamically.

    LiteLLM maintains a comprehensive list of AI providers at:
    https://github.com/BerriAI/litellm/blob/main/model_prices_and_context_window.json

    This class fetches that list, extracts provider domains, and updates
    the AITK classifier to recognize new providers automatically.
    """

    LITELLM_PROVIDERS_URL = (
        "https://raw.githubusercontent.com/BerriAI/litellm/main/"
        "model_prices_and_context_window.json"
    )

    # Domain keyword mappings for provider detection
    DOMAIN_KEYWORDS = {
        'openai': {'domains': ['api.openai.com', 'openai.com'], 'label': 'OpenAI'},
        'anthropic': {'domains': ['api.anthropic.com', 'anthropic.com'], 'label': 'Anthropic'},
        'google': {'domains': ['generativelanguage.googleapis.com', 'googleapis.com'], 'label': 'Google'},
        'azure': {'domains': ['openai.azure.com', 'azure.com'], 'label': 'Azure OpenAI'},
        'huggingface': {'domains': ['api-inference.huggingface.co', 'huggingface.co'], 'label': 'HuggingFace'},
        'cohere': {'domains': ['api.cohere.ai', 'cohere.ai'], 'label': 'Cohere'},
        'together': {'domains': ['api.together.ai', 'together.ai'], 'label': 'Together'},
        'groq': {'domains': ['api.groq.com', 'groq.com'], 'label': 'Groq'},
        'fireworks': {'domains': ['api.fireworks.ai', 'fireworks.ai'], 'label': 'Fireworks'},
        'mistral': {'domains': ['api.mistral.ai', 'mistral.ai'], 'label': 'Mistral'},
        'deepseek': {'domains': ['api.deepseek.com', 'deepseek.com'], 'label': 'DeepSeek'},
        'moonshot': {'domains': ['api.moonshot.cn', 'moonshot.cn'], 'label': 'Moonshot/Kimi'},
        'baidu': {'domains': ['aip.baidubce.com', 'baidubce.com'], 'label': 'Ernie/Baidu'},
        'aliyun': {'domains': ['dashscope.aliyuncs.com', 'aliyuncs.com'], 'label': 'Qwen/Alibaba'},
        'zhipu': {'domains': ['open.bigmodel.cn', 'bigmodel.cn'], 'label': 'Zhipu/GLM'},
        'minimax': {'domains': ['api.minimax.chat', 'minimax.chat'], 'label': 'MiniMax'},
        'yi': {'domains': ['api.yi.ai', 'yi.ai', 'api.lingyiwanwu.com'], 'label': '01.AI/Yi'},
        'perplexity': {'domains': ['api.perplexity.ai', 'perplexity.ai'], 'label': 'Perplexity'},
        'replicate': {'domains': ['api.replicate.com', 'replicate.com'], 'label': 'Replicate'},
        'sambanova': {'domains': ['api.sambanova.ai', 'sambanova.ai'], 'label': 'SambaNova'},
        'cerebras': {'domains': ['api.cerebras.ai', 'cerebras.ai'], 'label': 'Cerebras'},
        'xAI': {'domains': ['api.x.ai', 'x.ai'], 'label': 'xAI/Grok'},
        'voyage': {'domains': ['api.voyageai.com', 'voyageai.com'], 'label': 'Voyage AI'},
        'databricks': {'domains': ['dbc-', 'databricks.com'], 'label': 'Databricks'},
        'friendliai': {'domains': ['friend.li', 'friendliai.com'], 'label': 'FriendliAI'},
        'novita': {'domains': ['novita.ai', 'novita.ai'], 'label': 'Novita AI'},
        'nvidia': {'domains': ['api.nvcf.nvidia.com', 'nvidia.com'], 'label': 'NVIDIA'},
        'snowflake': {'domains': ['snowflakecomputing.com', 'snowflake.com'], 'label': 'Snowflake'},
        'watsonx': {'domains': ['watsonx.ai', 'ibm.com'], 'label': 'IBM Watsonx'},
        'ai21': {'domains': ['api.ai21.com', 'ai21.com'], 'label': 'AI21'},
        'baseten': {'domains': ['app.baseten.co', 'baseten.co'], 'label': 'Baseten'},
        'vllm': {'domains': ['vllm.ai', 'vllm'], 'label': 'vLLM'},
    }

    def __init__(self, cache_file: Path | None = None):
        """
        Initialize provider sync.

        Args:
            cache_file: Path to cache file (default: data/litellm_providers.json)
        """
        self.cache_file = cache_file or CACHE_FILE
        self.last_sync_file = DATA_DIR / "last_sync.txt"

    def fetch_providers(self, use_cache: bool = True, force_refresh: bool = False) -> dict[str, dict]:
        """
        Fetch latest provider config from LiteLLM.

        Args:
            use_cache: Use cached data if available
            force_refresh: Force refresh even if cache is recent (< 24h)

        Returns:
            Dict of provider configs
        """
        # Check if we should use cache
        if use_cache and self.cache_file.exists() and not force_refresh:
            # Check if cache is recent (< 24 hours)
            if self._is_cache_fresh():
                logger.info("Using cached provider list (fresh)")
                try:
                    return json.loads(self.cache_file.read_text(encoding='utf-8'))
                except Exception as e:
                    logger.warning(f"Cache read failed: {e}")

        # Fetch from GitHub
        logger.info("Fetching provider list from LiteLLM...")
        try:
            response = httpx.get(self.LITELLM_PROVIDERS_URL, timeout=30)
            response.raise_for_status()
            data = response.json()

            # Cache it
            self.cache_file.write_text(json.dumps(data, indent=2, ensure_ascii=False), encoding='utf-8')
            self._update_sync_time()

            logger.info(f"Fetched {len(data)} provider entries")
            return data

        except httpx.HTTPError as e:
            logger.error(f"HTTP error fetching providers: {e}")
            # Return cached data if available
            if self.cache_file.exists():
                logger.info("Returning cached data as fallback")
                return json.loads(self.cache_file.read_text(encoding='utf-8'))
            return {}

        except Exception as e:
            logger.error(f"Error fetching providers: {e}")
            return {}

    def _is_cache_fresh(self) -> bool:
        """Check if cache is less than 24 hours old."""
        if not self.last_sync_file.exists():
            return False

        try:
            last_sync = datetime.fromisoformat(self.last_sync_file.read_text().strip())
            return datetime.now() - last_sync < timedelta(hours=24)
        except Exception:
            return False

    def _update_sync_time(self):
        """Update last sync timestamp."""
        self.last_sync_file.write_text(datetime.now().isoformat())

    def extract_provider_domains(self, providers: dict[str, dict]) -> dict[str, str]:
        """
        Extract domain -> provider mappings from LiteLLM data.

        Args:
            providers: Raw provider data from LiteLLM

        Returns:
            Dict mapping domain -> provider label
        """
        domain_map = {}

        # First, add our known domains
        for _provider_key, info in self.DOMAIN_KEYWORDS.items():
            for domain in info['domains']:
                domain_map[domain] = info['label']

        # Then extract additional domains from LiteLLM data
        for model_key, config in providers.items():
            if not isinstance(config, dict):
                continue

            # Extract provider from model key (e.g., "openai/gpt-4" -> "openai")
            parts = model_key.split('/')
            if len(parts) >= 2:
                provider = parts[0]

                # Check if we have base_url in config
                base_url = config.get('base_url', '')
                if base_url:
                    # Extract domain from URL
                    try:
                        from urllib.parse import urlparse
                        parsed = urlparse(base_url)
                        domain = parsed.netloc
                        if domain:
                            # Use provider name as label if not already mapped
                            if domain not in domain_map:
                                domain_map[domain] = provider.title()
                    except Exception:
                        pass

                # Also check for litellm_provider in config
                litellm_provider = config.get('litellm_provider', '')
                if litellm_provider and provider not in domain_map:
                    domain_map[provider] = litellm_provider.title()

        return domain_map

    def update_classifier_domains(self, force_refresh: bool = False) -> int:
        """
        Hot-update the classifier's KNOWN_DOMAINS at runtime.

        Args:
            force_refresh: Force refresh from LiteLLM

        Returns:
            Number of new domains added
        """
        from aitk.classifier import AITrafficClassifier

        # Fetch providers
        providers = self.fetch_providers(use_cache=True, force_refresh=force_refresh)
        if not providers:
            logger.warning("No provider data available")
            return 0

        # Extract domains
        new_domains = self.extract_provider_domains(providers)

        # Count and add new domains
        existing = set(AITrafficClassifier.KNOWN_DOMAINS.keys())
        added_count = 0

        for domain, provider in new_domains.items():
            if domain not in existing:
                AITrafficClassifier.KNOWN_DOMAINS[domain] = provider
                added_count += 1
                logger.info(f"Added provider: {domain} -> {provider}")

        logger.info(f"Added {added_count} new provider domains")
        logger.info(f"Total known domains: {len(AITrafficClassifier.KNOWN_DOMAINS)}")

        return added_count

    def get_provider_stats(self) -> dict:
        """
        Get statistics about known providers.

        Returns:
            Dict with provider statistics
        """
        # Import locally to avoid circular imports
        import sys
        from pathlib import Path
        src_path = Path(__file__).parent.parent
        if str(src_path) not in sys.path:
            sys.path.insert(0, str(src_path))

        from aitk.classifier import AITrafficClassifier

        providers = {}
        for domain, provider in AITrafficClassifier.KNOWN_DOMAINS.items():
            if provider not in providers:
                providers[provider] = []
            providers[provider].append(domain)

        return {
            "total_domains": len(AITrafficClassifier.KNOWN_DOMAINS),
            "unique_providers": len(providers),
            "providers": {
                provider: {
                    "domain_count": len(domains),
                    "domains": domains
                }
                for provider, domains in providers.items()
            },
            "cache_file": str(self.cache_file),
            "cache_exists": self.cache_file.exists(),
            "last_sync": self.last_sync_file.read_text() if self.last_sync_file.exists() else None
        }


def sync_providers(force: bool = False) -> int:
    """
    Convenience function to sync providers.

    Args:
        force: Force refresh from LiteLLM

    Returns:
        Number of new domains added
    """
    sync = LiteLLMProviderSync()
    return sync.update_classifier_domains(force_refresh=force)


def main():
    """CLI entry point for provider sync."""
    import argparse

    parser = argparse.ArgumentParser(description="Sync AI provider list from LiteLLM")
    parser.add_argument(
        "--force",
        action="store_true",
        help="Force refresh from LiteLLM (ignore cache)"
    )
    parser.add_argument(
        "--stats",
        action="store_true",
        help="Show provider statistics"
    )
    args = parser.parse_args()

    print("=" * 60)
    print("  AITK Provider Sync - LiteLLM Integration")
    print("=" * 60)
    print()

    if args.stats:
        # Show statistics
        sync = LiteLLMProviderSync()
        stats = sync.get_provider_stats()

        print("BarChart Provider Statistics")
        print(f"   Total domains: {stats['total_domains']}")
        print(f"   Unique providers: {stats['unique_providers']}")
        print(f"   Cache file: {stats['cache_file']}")
        print(f"   Cache exists: {stats['cache_exists']}")
        print(f"   Last sync: {stats['last_sync'] or 'Never'}")
        print()

        print("   Top 10 providers by domain count:")
        sorted_providers = sorted(
            stats['providers'].items(),
            key=lambda x: x[1]['domain_count'],
            reverse=True
        )[:10]

        for provider, info in sorted_providers:
            print(f"     • {provider}: {info['domain_count']} domains")
            if info['domain_count'] <= 3:
                domains_str = ", ".join(info['domains'])
                print(f"       → {domains_str}")

    else:
        # Sync providers
        print("[Reset] Fetching provider list from LiteLLM...")
        count = sync_providers(force=args.force)

        print()
        if count > 0:
            print(f"[OK] Added {count} new provider domains")
        else:
            print("[OK] Provider list up to date (no new domains)")

        # Show stats
        print()
        sync = LiteLLMProviderSync()
        stats = sync.get_provider_stats()
        print(f"BarChart Total known domains: {stats['total_domains']}")
        print(f"BarChart Unique providers: {stats['unique_providers']}")

    print()
    print("=" * 60)


if __name__ == "__main__":
    main()
