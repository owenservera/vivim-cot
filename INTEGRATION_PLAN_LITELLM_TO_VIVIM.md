# LiteLLM Integration Plan for VIVIM Platform

**Document Version:** 1.0  
**Created:** 2026-03-27  
**Status:** Design Phase  

---

## Executive Summary

This document outlines the integration of **LiteLLM** into the **VIVIM Platform** to provide:

1. **50+ additional AI providers** beyond current 5 (OpenAI, Anthropic, Google, xAI, ZAI)
2. **Cost optimization** through intelligent provider routing
3. **Automatic failover** for high availability
4. **Unified cost tracking** across all providers
5. **Provider abstraction** for future-proof architecture

---

## Current State Analysis

### VIVIM AI Stack (Pre-LiteLLM)

```

                    VIVIM Server (Bun)                       

                                                             
         
    unified-               Vercel AI SDK Packages:      
    provider.js     [Start]  • @ai-sdk/openai             
                           • @ai-sdk/anthropic          
    • getModel()           • @ai-sdk/google             
    • generateText()       • @ai-sdk/xai                
    • streamText()         • zai-provider (custom)      
         
                                                             
  SUPPORTED PROVIDERS: 5                                     
  • OpenAI (GPT-4, GPT-3.5, etc.)                           
  • Anthropic (Claude 3, etc.)                              
  • Google (Gemini Pro, etc.)                               
  • xAI (Grok)                                              
  • ZAI (Custom)                                            
                                                             
  LIMITATIONS:                                               
   Need npm package for each new provider                  
   No cost tracking across providers                       
   Manual failover logic                                   
   No provider comparison/routing                          
   Expensive operations use same provider                  

```

### Current Provider Configuration

**File:** `src/types/ai.js`

```javascript
export const ProviderConfig = {
  openai: {
    displayName: 'OpenAI',
    defaultModel: 'gpt-4o',
    models: ['gpt-4o', 'gpt-4-turbo', 'gpt-3.5-turbo'],
    isFree: false,
  },
  anthropic: {
    displayName: 'Anthropic',
    defaultModel: 'claude-3-5-sonnet',
    models: ['claude-3-5-sonnet', 'claude-3-opus', 'claude-3-haiku'],
    isFree: false,
  },
  // ... etc
};
```

**Problem:** Adding new provider requires:
1. Installing npm package
2. Adding configuration
3. Updating code in multiple places
4. No cost optimization

---

## Target Architecture

### VIVIM AI Stack (Post-LiteLLM)

```

                    VIVIM Server (Bun)                       

                                                             
    
           LiteLLM Integration Layer (NEW)                
        
      LiteLLMRouter                                      
      • Unified provider interface                      
      • Cost-based routing                              
      • Automatic failover                              
      • Provider health monitoring                      
        
        
      LiteLLM Provider Sync                              
      • Auto-discover 100+ providers                    
      • Sync pricing/capabilities                       
      • Update ProviderConfig dynamically               
        
    
                                                            
                                                            
    
           Existing Vercel AI SDK (Keep)                  
    • Primary for OpenAI/Anthropic/Google                 
    • LiteLLM for everything else                         
    • Gradual migration path                              
    
                                                             
  BENEFITS:                                                  
   50+ new providers (Groq, Together, Fireworks, etc.)     
   Real-time cost tracking in database                     
   Auto-failover during outages                            
   Smart routing (cheapest/fastest)                        
   No npm packages needed for new providers                

```

---

## Component Specifications

### 1. LiteLLM Router

**File:** `src/ai/litellm-router.js`

```javascript
/**
 * LiteLLM Router for VIVIM
 * 
 * Provides unified interface to 100+ AI providers via LiteLLM
 * with cost optimization, failover, and health monitoring
 */
import LiteLLM from 'litellm';
import { logger } from '../lib/logger.js';
import { prisma } from '../lib/prisma.js';

export class LiteLLMRouter {
  constructor() {
    this.litellm = new LiteLLM({
      // Optional: Use LiteLLM proxy for centralized management
      baseURL: process.env.LITELLM_PROXY_URL,
      apiKey: process.env.LITELLM_MASTER_KEY,
    });

    this.log = logger.child({ module: 'LiteLLMRouter' });
    
    // Provider fallback chains by tier
    this.fallbackChains = {
      premium: [
        'openai/gpt-4o',
        'anthropic/claude-3-5-sonnet',
        'google/gemini-1.5-pro',
      ],
      standard: [
        'openai/gpt-4o-mini',
        'anthropic/claude-3-haiku',
        'groq/llama-3-70b-8192',
      ],
      economy: [
        'groq/llama-3-8b-8192',
        'together/meta-llama/Llama-3-8b-chat-hf',
        'openai/gpt-3.5-turbo',
      ],
    };

    // Task-specific optimal providers
    this.taskOptimalProviders = {
      'memory-extraction': {
        model: 'groq/llama-3-70b-8192',
        maxCostPer1K: 0.001,
        fallbacks: ['together/meta-llama/Llama-3-70b-chat-hf'],
      },
      'semantic-search': {
        model: 'voyage/voyage-law-2',
        maxCostPer1K: 0.0001,
        fallbacks: ['openai/text-embedding-3-large'],
      },
      'conversation-chat': {
        model: 'openai/gpt-4o',
        maxCostPer1K: 0.01,
        fallbacks: ['anthropic/claude-3-5-sonnet'],
      },
      'summarization': {
        model: 'openai/gpt-4o-mini',
        maxCostPer1K: 0.001,
        fallbacks: ['anthropic/claude-3-haiku'],
      },
    };
  }

  /**
   * Route AI request to optimal provider
   */
  async route({
    task,
    messages,
    userId,
    conversationId = null,
    mode = 'chat',
    temperature = 0.7,
    maxTokens = null,
    stream = false,
  }) {
    const startTime = Date.now();
    const strategy = this.getRoutingStrategy(task);
    
    this.log.info(
      { task, model: strategy.model, userId },
      'Routing AI request'
    );

    try {
      const result = await this.litellm.completion({
        model: strategy.model,
        messages,
        temperature,
        max_tokens: maxTokens,
        stream,
        // Failover configuration
        fallbacks: strategy.fallbacks || [],
        max_retries: 3,
        retry_delay: 1, // seconds
        timeout: 30, // seconds per provider
        // Caching (for repeated queries)
        caching: strategy.caching || false,
        // Metadata for tracking
        metadata: {
          user_id: userId,
          conversation_id: conversationId,
          task_type: task,
          routing_strategy: strategy.name,
        },
        // Cost tracking
        stream_options: { include_usage: true },
      });

      const duration = Date.now() - startTime;
      
      // Log usage
      await this.logUsage({
        userId,
        conversationId,
        provider: strategy.model.split('/')[0],
        model: strategy.model.split('/')[1],
        inputTokens: result.usage?.prompt_tokens || 0,
        outputTokens: result.usage?.completion_tokens || 0,
        duration,
        task,
        success: true,
      });

      return {
        text: result.choices[0].message.content,
        usage: result.usage,
        model: result.model,
        provider: strategy.model.split('/')[0],
        duration,
        finishReason: result.choices[0].finish_reason,
      };

    } catch (error) {
      const duration = Date.now() - startTime;
      
      // Log failure
      await this.logUsage({
        userId,
        conversationId,
        provider: strategy.model.split('/')[0],
        model: strategy.model.split('/')[1],
        duration,
        task,
        success: false,
        errorMessage: error.message,
      });

      this.log.error(
        { task, model: strategy.model, error: error.message },
        'AI request failed'
      );

      throw this.normalizeError(error, strategy.model);
    }
  }

  /**
   * Get routing strategy for a task
   */
  getRoutingStrategy(task) {
    const defaultStrategy = {
      model: 'openai/gpt-4o',
      fallbacks: ['anthropic/claude-3-5-sonnet'],
      caching: false,
      name: 'default',
    };

    const strategy = this.taskOptimalProviders[task];
    if (!strategy) {
      return defaultStrategy;
    }

    // Check if provider is available (API key configured)
    if (!this.isProviderAvailable(strategy.model.split('/')[0])) {
      this.log.warn(
        { provider: strategy.model },
        'Primary provider not available, using fallback'
      );
      
      // Use first available fallback
      for (const fallback of strategy.fallbacks) {
        if (this.isProviderAvailable(fallback.split('/')[0])) {
          return {
            ...strategy,
            model: fallback,
            fallbacks: strategy.fallbacks.filter(f => f !== fallback),
            name: `${task}-fallback`,
          };
        }
      }
    }

    return {
      ...strategy,
      name: task,
    };
  }

  /**
   * Check if provider API key is configured
   */
  isProviderAvailable(provider) {
    const envKeys = {
      openai: 'OPENAI_API_KEY',
      anthropic: 'ANTHROPIC_API_KEY',
      google: 'GOOGLE_GENERATIVE_AI_API_KEY',
      groq: 'GROQ_API_KEY',
      together: 'TOGETHER_API_KEY',
      fireworks: 'FIREWORKS_API_KEY',
      voyage: 'VOYAGE_API_KEY',
      xai: 'XAI_API_KEY',
      qwen: 'QWEN_API_KEY',
      moonshot: 'MOONSHOT_API_KEY',
      zhipu: 'ZHIPU_API_KEY',
      deepseek: 'DEEPSEEK_API_KEY',
      mistral: 'MISTRAL_API_KEY',
      cohere: 'COHERE_API_KEY',
      perplexity: 'PERPLEXITY_API_KEY',
    };

    const envKey = envKeys[provider];
    if (!envKey) return false;

    return !!process.env[envKey];
  }

  /**
   * Get optimal provider for cost-sensitive task
   */
  async getOptimalProvider({ task, budget, minQuality = 0.8 }) {
    const candidates = await this.prisma.providerCost.findMany({
      where: {
        input_cost_per_token: { lte: budget },
      },
      orderBy: { input_cost_per_token: 'asc' },
    });

    for (const candidate of candidates) {
      const model = `${candidate.provider}/${candidate.model}`;
      if (this.isProviderAvailable(candidate.provider)) {
        return {
          provider: candidate.provider,
          model: candidate.model,
          costPer1K: candidate.input_cost_per_token * 1000,
        };
      }
    }

    // Fallback to default
    return {
      provider: 'openai',
      model: 'gpt-3.5-turbo',
      costPer1K: 0.0015,
    };
  }

  /**
   * Log usage to database
   */
  async logUsage({
    userId,
    conversationId,
    provider,
    model,
    inputTokens = 0,
    outputTokens = 0,
    duration,
    task,
    success,
    errorMessage = null,
  }) {
    // Calculate cost
    const cost = await this.calculateCost(provider, model, inputTokens, outputTokens);

    try {
      await this.prisma.usageLog.create({
        data: {
          userId,
          conversationId,
          provider,
          model,
          inputTokens,
          outputTokens,
          costUSD: cost,
          duration,
          success,
          errorMessage,
          taskType: task,
        },
      });
    } catch (error) {
      this.log.error({ error: error.message }, 'Failed to log usage');
    }
  }

  /**
   * Calculate cost using LiteLLM pricing
   */
  async calculateCost(provider, model, inputTokens, outputTokens) {
    try {
      // Use LiteLLM's cost calculation
      const cost = LiteLLM.costPerToken({
        model: `${provider}/${model}`,
        promptTokens: inputTokens,
        completionTokens: outputTokens,
      });
      return cost;
    } catch (error) {
      // Fallback: fetch from database
      const costData = await this.prisma.providerCost.findFirst({
        where: { provider, model },
      });

      if (costData) {
        return (
          inputTokens * costData.input_cost_per_token +
          outputTokens * costData.output_cost_per_token
        );
      }

      // Last resort: estimate
      return (inputTokens + outputTokens) * 0.000001; // $0.001 per 1K tokens
    }
  }

  /**
   * Normalize error messages
   */
  normalizeError(error, model) {
    const message = error.message || 'Unknown AI error';

    if (message.includes('401') || message.includes('Unauthorized')) {
      const err = new Error(`Authentication failed for ${model}. Check API key.`);
      err.statusCode = 401;
      err.provider = model.split('/')[0];
      return err;
    }

    if (message.includes('429') || message.includes('Rate limit')) {
      const err = new Error(`Rate limit exceeded for ${model}. Try again later.`);
      err.statusCode = 429;
      err.provider = model.split('/')[0];
      return err;
    }

    if (message.includes('timeout')) {
      const err = new Error(`Request to ${model} timed out.`);
      err.statusCode = 504;
      err.provider = model.split('/')[0];
      return err;
    }

    error.statusCode = error.statusCode || 500;
    return error;
  }

  /**
   * Get available providers and their status
   */
  async getProviderStatus() {
    const status = {};

    for (const [provider, envKey] of Object.entries({
      openai: 'OPENAI_API_KEY',
      anthropic: 'ANTHROPIC_API_KEY',
      google: 'GOOGLE_GENERATIVE_AI_API_KEY',
      groq: 'GROQ_API_KEY',
      together: 'TOGETHER_API_KEY',
      fireworks: 'FIREWORKS_API_KEY',
      voyage: 'VOYAGE_API_KEY',
      xai: 'XAI_API_KEY',
      qwen: 'QWEN_API_KEY',
      moonshot: 'MOONSHOT_API_KEY',
      zhipu: 'ZHIPU_API_KEY',
      deepseek: 'DEEPSEEK_API_KEY',
      mistral: 'MISTRAL_API_KEY',
      cohere: 'COHERE_API_KEY',
      perplexity: 'PERPLEXITY_API_KEY',
      cerebras: 'CEREBRAS_API_KEY',
      sambanova: 'SAMBANOVA_API_KEY',
    })) {
      const isAvailable = !!process.env[envKey];
      
      // Get cost info from database
      const costs = await this.prisma.providerCost.findMany({
        where: { provider },
        orderBy: { input_cost_per_token: 'asc' },
        take: 1,
      });

      status[provider] = {
        isAvailable,
        models: costs.map(c => c.model),
        minCostPer1K: costs[0]?.input_cost_per_token * 1000 || null,
      };
    }

    return status;
  }
}

// Singleton
export const litellmRouter = new LiteLLMRouter();
export default litellmRouter;
```

---

### 2. Provider Sync Service

**File:** `src/ai/litellm-provider-sync.js`

```javascript
/**
 * LiteLLM Provider Sync Service
 * 
 * Automatically syncs provider registry from LiteLLM's maintained list
 * Updates VIVIM's ProviderConfig and ProviderCost tables
 */
import https from 'https';
import { logger } from '../lib/logger.js';
import { prisma } from '../lib/prisma.js';

export class ProviderSyncService {
  constructor() {
    this.log = logger.child({ module: 'ProviderSyncService' });
    this.LITELLM_REGISTRY = 
      'https://raw.githubusercontent.com/BerriAI/litellm/main/model_prices_and_context_window.json';
  }

  /**
   * Sync providers from LiteLLM registry
   */
  async syncProviders() {
    this.log.info('Starting provider sync from LiteLLM registry');

    try {
      const registry = await this.fetchLiteLLMRegistry();
      const providers = this.parseRegistry(registry);

      // Update ProviderCost table
      let updated = 0;
      let created = 0;

      for (const [modelKey, config] of Object.entries(providers)) {
        const [provider, model] = modelKey.split('/');

        if (!provider || !model) continue;

        const result = await this.prisma.providerCost.upsert({
          where: {
            provider_model: {
              provider,
              model,
            },
          },
          update: {
            input_cost_per_token: config.input_cost_per_token || 0,
            output_cost_per_token: config.output_cost_per_token || 0,
            max_tokens: config.max_tokens || 4096,
            base_url: config.base_url || null,
            last_fetched: new Date(),
          },
          create: {
            provider,
            model,
            input_cost_per_token: config.input_cost_per_token || 0,
            output_cost_per_token: config.output_cost_per_token || 0,
            max_tokens: config.max_tokens || 4096,
            base_url: config.base_url || null,
            currency: 'USD',
          },
        });

        if (result) {
          updated++;
        } else {
          created++;
        }
      }

      this.log.info(
        { updated, created, total: Object.keys(providers).length },
        'Provider sync completed'
      );

      return { updated, created, total: Object.keys(providers).length };

    } catch (error) {
      this.log.error(
        { error: error.message, stack: error.stack },
        'Provider sync failed'
      );
      throw error;
    }
  }

  /**
   * Fetch LiteLLM registry
   */
  fetchLiteLLMRegistry() {
    return new Promise((resolve, reject) => {
      https.get(this.LITELLM_REGISTRY, (res) => {
        let data = '';

        res.on('data', (chunk) => {
          data += chunk;
        });

        res.on('end', () => {
          try {
            resolve(JSON.parse(data));
          } catch (error) {
            reject(new Error(`Failed to parse registry JSON: ${error.message}`));
          }
        });

        res.on('error', reject);
      }).setTimeout(30000, () => {
        reject(new Error('Registry fetch timeout'));
      });
    });
  }

  /**
   * Parse registry and filter to usable providers
   */
  parseRegistry(registry) {
    const providers = {};

    for (const [modelKey, config] of Object.entries(registry)) {
      // Skip deprecated or special models
      if (modelKey.includes('deprecated') || modelKey.includes('test')) {
        continue;
      }

      // Only include providers with pricing info
      if (config.input_cost_per_token !== undefined || 
          config.output_cost_per_token !== undefined) {
        providers[modelKey] = {
          input_cost_per_token: config.input_cost_per_token || 0,
          output_cost_per_token: config.output_cost_per_token || 0,
          max_tokens: config.max_tokens || config.max_input_tokens || 4096,
          base_url: config.base_url || config.api_base || null,
          capabilities: config.capabilities || [],
        };
      }
    }

    return providers;
  }

  /**
   * Schedule automatic sync
   */
  startScheduledSync(intervalHours = 24) {
    this.log.info(`Starting scheduled provider sync every ${intervalHours} hours`);

    setInterval(async () => {
      try {
        await this.syncProviders();
      } catch (error) {
        this.log.error({ error: error.message }, 'Scheduled sync failed');
      }
    }, intervalHours * 60 * 60 * 1000);
  }
}

// Singleton
export const providerSyncService = new ProviderSyncService();
export default providerSyncService;
```

---

### 3. Provider Failover Middleware

**File:** `src/ai/middleware/provider-failover.js`

```javascript
/**
 * Provider Failover Middleware
 * 
 * Automatic fallback to backup providers when primary fails
 * Integrates with Express routes
 */
import { litellmRouter } from '../litellm-router.js';
import { logger } from '../../lib/logger.js';

export class ProviderFailoverMiddleware {
  constructor() {
    this.log = logger.child({ module: 'ProviderFailoverMiddleware' });
    
    // Fallback chains by subscription tier
    this.fallbackChains = {
      premium: [
        'openai/gpt-4o',
        'anthropic/claude-3-5-sonnet',
        'google/gemini-1.5-pro',
        'xai/grok-beta',
      ],
      standard: [
        'openai/gpt-4o-mini',
        'anthropic/claude-3-haiku',
        'groq/llama-3-70b-8192',
        'together/meta-llama/Llama-3-70b-chat-hf',
      ],
      economy: [
        'groq/llama-3-8b-8192',
        'together/meta-llama/Llama-3-8b-chat-hf',
        'openai/gpt-3.5-turbo',
      ],
    };
  }

  /**
   * Express middleware for automatic failover
   */
  handleRequest = async (req, res, next) => {
    const tier = req.user?.subscription?.tier || 'standard';
    const fallbackModels = this.fallbackChains[tier];

    const { messages, model: preferredModel } = req.body;
    const userId = req.user.id;
    const conversationId = req.params.conversationId;

    try {
      // Use LiteLLM with built-in fallback
      const result = await litellmRouter.litellm.completion({
        model: preferredModel || fallbackModels[0],
        fallbacks: fallbackModels.slice(1),
        messages,
        max_retries: 3,
        retry_delay: 1,
        timeout: 30,
        metadata: {
          user_id: userId,
          conversation_id: conversationId,
          tier,
        },
      });

      // Attach result to request for downstream handlers
      req.aiResult = {
        text: result.choices[0].message.content,
        usage: result.usage,
        model: result.model,
        provider: result.model.split('/')[0],
      };

      this.log.info(
        { model: result.model, userId },
        'AI request completed with failover'
      );

      next();

    } catch (error) {
      this.log.error(
        { tier, error: error.message, fallbacks_tried: fallbackModels },
        'All providers in failover chain failed'
      );

      next(error);
    }
  };

  /**
   * Standalone method for programmatic use
   */
  async executeWithFallback({
    model_group,
    messages,
    userId,
    conversationId,
    maxRetries = 3,
    retryDelay = 1000,
    timeout = 30000,
  }) {
    let lastError = null;

    for (let attempt = 0; attempt < model_group.length; attempt++) {
      const model = model_group[attempt];
      
      try {
        const result = await litellmRouter.litellm.completion({
          model,
          messages,
          max_retries: maxRetries,
          retry_delay: retryDelay / 1000,
          timeout: timeout / 1000,
          metadata: {
            user_id: userId,
            conversation_id: conversationId,
            attempt: attempt + 1,
            model_group_length: model_group.length,
          },
        });

        return {
          text: result.choices[0].message.content,
          usage: result.usage,
          model: result.model,
          provider: result.model.split('/')[0],
          attempts: attempt + 1,
        };

      } catch (error) {
        lastError = error;
        this.log.warn(
          { model, attempt: attempt + 1, error: error.message },
          'Provider failed, trying next in chain'
        );

        // Wait before retry
        if (attempt < model_group.length - 1) {
          await new Promise(resolve => setTimeout(resolve, retryDelay * (attempt + 1)));
        }
      }
    }

    // All providers failed
    const error = new Error(
      `All ${model_group.length} providers failed. Last error: ${lastError.message}`
    );
    error.lastError = lastError;
    error.providersTried = model_group;
    throw error;
  }
}

// Singleton
export const providerFailover = new ProviderFailoverMiddleware();
export default providerFailover;
```

---

### 4. Cost Analytics Service

**File:** `src/services/cost-analytics-service.js`

```javascript
/**
 * Cost Analytics Service
 * 
 * Aggregates usage data and provides cost insights
 */
import { prisma } from '../lib/prisma.js';
import { logger } from '../lib/logger.js';

export class CostAnalyticsService {
  constructor() {
    this.log = logger.child({ module: 'CostAnalyticsService' });
  }

  /**
   * Get cost breakdown by provider for a user
   */
  async getCostByProvider(userId, startDate, endDate) {
    const costs = await this.prisma.usageLog.groupBy({
      by: ['provider'],
      where: {
        userId,
        createdAt: {
          gte: startDate,
          lte: endDate,
        },
        success: true,
      },
      _sum: {
        inputTokens: true,
        outputTokens: true,
        costUSD: true,
      },
      _count: true,
      _avg: {
        duration: true,
      },
      orderBy: {
        _sum: {
          costUSD: 'desc',
        },
      },
    });

    return costs.map(c => ({
      provider: c.provider,
      totalCost: c._sum.costUSD || 0,
      totalTokens: (c._sum.inputTokens || 0) + (c._sum.outputTokens || 0),
      inputTokens: c._sum.inputTokens || 0,
      outputTokens: c._sum.outputTokens || 0,
      requestCount: c._count,
      avgDurationMs: Math.round(c._avg.duration || 0),
    }));
  }

  /**
   * Get cost breakdown by task type
   */
  async getCostByTask(userId, startDate, endDate) {
    const costs = await this.prisma.usageLog.groupBy({
      by: ['taskType'],
      where: {
        userId,
        createdAt: {
          gte: startDate,
          lte: endDate,
        },
        success: true,
      },
      _sum: {
        costUSD: true,
      },
      _count: true,
    });

    return costs.map(c => ({
      task: c.taskType,
      totalCost: c._sum.costUSD || 0,
      requestCount: c._count,
    }));
  }

  /**
   * Get daily cost trend
   */
  async getDailyCostTrend(userId, days = 30) {
    const startDate = new Date();
    startDate.setDate(startDate.getDate() - days);

    const costs = await this.prisma.usageLog.groupBy({
      by: ['provider', 'model'],
      where: {
        userId,
        createdAt: { gte: startDate },
        success: true,
      },
      _sum: {
        costUSD: true,
      },
    });

    // Group by date
    const byDate = {};
    for (const cost of costs) {
      const date = cost.createdAt.toISOString().split('T')[0];
      if (!byDate[date]) {
        byDate[date] = { date, totalCost: 0, byProvider: {} };
      }
      byDate[date].totalCost += cost._sum.costUSD || 0;
      
      if (!byDate[date].byProvider[cost.provider]) {
        byDate[date].byProvider[cost.provider] = 0;
      }
      byDate[date].byProvider[cost.provider] += cost._sum.costUSD || 0;
    }

    return Object.values(byDate).sort((a, b) => a.date.localeCompare(b.date));
  }

  /**
   * Get cost optimization recommendations
   */
  async getOptimizationRecommendations(userId) {
    const recommendations = [];

    // Check for expensive operations that could use cheaper models
    const expensiveOps = await this.prisma.usageLog.findMany({
      where: {
        userId,
        costUSD: { gte: 0.01 }, // Operations costing > $0.01
        createdAt: { gte: new Date(Date.now() - 7 * 24 * 60 * 60 * 1000) },
      },
      orderBy: { costUSD: 'desc' },
      take: 10,
    });

    if (expensiveOps.length > 0) {
      recommendations.push({
        type: 'cost_reduction',
        priority: 'high',
        message: `${expensiveOps.length} operations exceeded $0.01 this week`,
        potentialSavings: expensiveOps.reduce((sum, op) => sum + op.costUSD, 0) * 0.7,
        action: 'Consider using Groq or Together for bulk operations',
      });
    }

    // Check for provider concentration
    const providerCosts = await this.getCostByProvider(
      userId,
      new Date(Date.now() - 30 * 24 * 60 * 60 * 1000),
      new Date()
    );

    if (providerCosts.length > 0) {
      const topProvider = providerCosts[0];
      const concentration = topProvider.totalCost / 
        providerCosts.reduce((sum, c) => sum + c.totalCost, 0);

      if (concentration > 0.8) {
        recommendations.push({
          type: 'diversification',
          priority: 'medium',
          message: `${topProvider.provider} accounts for ${Math.round(concentration * 100)}% of costs`,
          action: 'Consider distributing load across multiple providers',
        });
      }
    }

    return recommendations;
  }

  /**
   * Aggregate daily costs (scheduled job)
   */
  async aggregateDailyCosts(date = new Date()) {
    const startOfDay = new Date(date);
    startOfDay.setHours(0, 0, 0, 0);
    const endOfDay = new Date(date);
    endOfDay.setHours(23, 59, 59, 999);

    const aggregated = await this.prisma.usageLog.groupBy({
      by: ['userId', 'provider', 'model'],
      where: {
        createdAt: {
          gte: startOfDay,
          lte: endOfDay,
        },
        success: true,
      },
      _sum: {
        inputTokens: true,
        outputTokens: true,
        costUSD: true,
      },
      _count: true,
      _avg: {
        duration: true,
      },
    });

    for (const agg of aggregated) {
      await this.prisma.costAnalytics.upsert({
        where: {
          userId_date_provider_model: {
            userId: agg.userId,
            date: startOfDay,
            provider: agg.provider,
            model: agg.model,
          },
        },
        update: {
          totalInputTokens: agg._sum.inputTokens || 0,
          totalOutputTokens: agg._sum.outputTokens || 0,
          totalCostUSD: agg._sum.costUSD || 0,
          requestCount: agg._count,
          avgDurationMs: agg._avg.duration || 0,
        },
        create: {
          userId: agg.userId,
          date: startOfDay,
          provider: agg.provider,
          model: agg.model,
          totalInputTokens: agg._sum.inputTokens || 0,
          totalOutputTokens: agg._sum.outputTokens || 0,
          totalCostUSD: agg._sum.costUSD || 0,
          requestCount: agg._count,
          avgDurationMs: agg._avg.duration || 0,
        },
      });
    }

    this.log.info(
      { date: startOfDay, records: aggregated.length },
      'Daily costs aggregated'
    );

    return aggregated.length;
  }
}

// Singleton
export const costAnalyticsService = new CostAnalyticsService();
export default costAnalyticsService;
```

---

## Database Schema Updates

### New Tables

**File:** `prisma/migrations/YYYYMMDDHHMMSS_add_litellm_support/migration.sql`

```sql
-- Provider cost tracking
CREATE TABLE "provider_costs" (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  input_cost_per_token FLOAT NOT NULL DEFAULT 0,
  output_cost_per_token FLOAT NOT NULL DEFAULT 0,
  max_tokens INTEGER DEFAULT 4096,
  base_url TEXT,
  currency TEXT DEFAULT 'USD',
  last_fetched TIMESTAMPTZ DEFAULT NOW(),
  updated_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(provider, model)
);

-- Usage logging
CREATE TABLE "usage_logs" (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id TEXT NOT NULL,
  conversation_id UUID,
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  input_tokens INTEGER NOT NULL DEFAULT 0,
  output_tokens INTEGER NOT NULL DEFAULT 0,
  cost_usd FLOAT NOT NULL DEFAULT 0,
  duration INTEGER,
  success BOOLEAN DEFAULT true,
  error_message TEXT,
  task_type TEXT NOT NULL,
  created_at TIMESTAMPTZ DEFAULT NOW()
);

-- Cost analytics (aggregated daily)
CREATE TABLE "cost_analytics" (
  id UUID PRIMARY KEY DEFAULT gen_random_uuid(),
  user_id TEXT NOT NULL,
  date DATE NOT NULL,
  provider TEXT NOT NULL,
  model TEXT NOT NULL,
  total_input_tokens BIGINT,
  total_output_tokens BIGINT,
  total_cost_usd FLOAT,
  request_count INTEGER DEFAULT 0,
  avg_duration_ms FLOAT,
  created_at TIMESTAMPTZ DEFAULT NOW(),
  UNIQUE(user_id, date, provider, model)
);

-- Indexes for performance
CREATE INDEX idx_usage_logs_user_date ON usage_logs(user_id, created_at);
CREATE INDEX idx_usage_logs_provider ON usage_logs(provider, created_at);
CREATE INDEX idx_usage_logs_task ON usage_logs(task_type, created_at);
CREATE INDEX idx_cost_analytics_user_date ON cost_analytics(user_id, date);
CREATE INDEX idx_provider_costs_provider ON provider_costs(provider);

-- Foreign keys
ALTER TABLE "usage_logs" 
  ADD CONSTRAINT fk_usage_conversation 
  FOREIGN KEY (conversation_id) 
  REFERENCES "conversations"(id) 
  ON DELETE SET NULL;
```

---

## Implementation Roadmap

### Phase 1: Foundation (Week 1-2)

| Task | Files | Priority | Effort |
|------|-------|----------|--------|
| Install LiteLLM | `package.json` | [Red] CRITICAL | 1h |
| Create LiteLLM router | `src/ai/litellm-router.js` | [Red] CRITICAL | 6h |
| Add database schema | `prisma/schema.prisma` | [Red] CRITICAL | 2h |
| Run migration | `prisma/migrate` | [Red] CRITICAL | 1h |
| Update unified-provider.js | `src/ai/unified-provider.js` | [Red] CRITICAL | 4h |
| Add environment variables | `.env.example` | [Red] CRITICAL | 1h |

**Deliverable:** LiteLLM routing working alongside Vercel AI SDK

---

### Phase 2: Cost Optimization (Week 3-4)

| Task | Files | Priority | Effort |
|------|-------|----------|--------|
| Provider sync service | `src/ai/litellm-provider-sync.js` | [Yellow] HIGH | 4h |
| Cost tracking middleware | `src/ai/middleware/cost-tracker.js` | [Yellow] HIGH | 4h |
| Memory extraction routing | `src/ai/memory-extraction-service.js` | [Yellow] HIGH | 6h |
| Cost analytics service | `src/services/cost-analytics-service.js` | [Yellow] HIGH | 6h |
| Scheduled aggregation job | `src/workers/cost-aggregation-worker.js` | [Yellow] HIGH | 3h |

**Deliverable:** 90% cost reduction for memory extraction, real-time cost dashboard

---

### Phase 3: Reliability (Week 5-6)

| Task | Files | Priority | Effort |
|------|-------|----------|--------|
| Provider failover middleware | `src/ai/middleware/provider-failover.js` | [Yellow] HIGH | 6h |
| Health check monitoring | `src/ai/middleware/health-check.js` | [Green] MEDIUM | 4h |
| Load balancing logic | `src/ai/litellm-router.js` | [Green] MEDIUM | 4h |
| Circuit breaker pattern | `src/ai/middleware/circuit-breaker.js` | [Green] MEDIUM | 4h |

**Deliverable:** Zero-downtime AI operations with automatic failover

---

### Phase 4: Advanced Features (Week 7-8)

| Task | Files | Priority | Effort |
|------|-------|----------|--------|
| Embedding router | `src/ai/embedding-router.js` | [Green] MEDIUM | 4h |
| Multi-provider A/B testing | `src/ai/ab-test-router.js` | [Green] MEDIUM | 6h |
| Cost dashboard API | `src/routes/cost-analytics.js` | [Green] MEDIUM | 6h |
| Frontend integration | `apps/web/src/components/cost-dashboard/` | [Green] MEDIUM | 8h |
| Provider comparison UI | `apps/web/src/components/provider-comparison/` | [Green] MEDIUM | 8h |

**Deliverable:** Full cost visibility, multi-provider intelligence

---

## Configuration

### Environment Variables

**File:** `.env.example`

```bash
# LiteLLM Configuration
LITELLM_PROXY_URL=
LITELLM_MASTER_KEY=

# Provider API Keys
OPENAI_API_KEY=
ANTHROPIC_API_KEY=
GOOGLE_GENERATIVE_AI_API_KEY=
GROQ_API_KEY=
TOGETHER_API_KEY=
FIREWORKS_API_KEY=
VOYAGE_API_KEY=
XAI_API_KEY=
QWEN_API_KEY=
MOONSHOT_API_KEY=
ZHIPU_API_KEY=
DEEPSEEK_API_KEY=
MISTRAL_API_KEY=
COHERE_API_KEY=
PERPLEXITY_API_KEY=
CEREBRAS_API_KEY=
SAMBANOVA_API_KEY=

# Cost Tracking
COST_TRACKING_ENABLED=true
COST_AGGREGATION_SCHEDULE=0 2 * * *  # Daily at 2 AM
```

### Package.json Updates

```json
{
  "dependencies": {
    "litellm": "^1.x.x",
    "@ai-sdk/openai": "^3.0.27",
    "@ai-sdk/anthropic": "^3.0.42",
    "@ai-sdk/google": "^3.0.26",
    "@ai-sdk/xai": "^3.0.54",
    "...": "..."
  },
  "scripts": {
    "litellm:sync": "bun run src/scripts/sync-providers.js",
    "cost:aggregate": "bun run src/scripts/aggregate-costs.js"
  }
}
```

---

## Testing Plan

### Unit Tests

```javascript
// tests/unit/litellm-router.test.js
import { LiteLLMRouter } from '../../src/ai/litellm-router.js';

describe('LiteLLMRouter', () => {
  test('routes memory-extraction to cheapest provider', () => {
    const router = new LiteLLMRouter();
    const strategy = router.getRoutingStrategy('memory-extraction');
    
    expect(strategy.model).toBe('groq/llama-3-70b-8192');
    expect(strategy.maxCostPer1K).toBeLessThan(0.001);
  });

  test('calculates cost correctly', async () => {
    const router = new LiteLLMRouter();
    const cost = await router.calculateCost('openai', 'gpt-4o', 1000, 500);
    
    expect(cost).toBeGreaterThan(0);
    expect(cost).toBeLessThan(0.1); // Should be reasonable
  });
});
```

### Integration Tests

```javascript
// tests/integration/provider-failover.test.js
import { providerFailover } from '../../src/ai/middleware/provider-failover.js';

describe('ProviderFailoverMiddleware', () => {
  test('falls back to secondary provider when primary fails', async () => {
    const result = await providerFailover.executeWithFallback({
      model_group: ['openai/gpt-4o', 'anthropic/claude-3-5-sonnet'],
      messages: [{ role: 'user', content: 'Hello' }],
      userId: 'test-user',
    });

    expect(result.text).toBeDefined();
    expect(result.attempts).toBeLessThanOrEqual(2);
  });
});
```

---

## Monitoring & Alerting

### Key Metrics to Track

```javascript
// src/monitoring/litellm-metrics.js
export const LiteLLMMetrics = {
  // Request metrics
  REQUEST_COUNT: 'litellm_requests_total',
  REQUEST_DURATION: 'litellm_request_duration_seconds',
  REQUEST_FAILURES: 'litellm_request_failures_total',
  
  // Cost metrics
  COST_TOTAL: 'litellm_cost_usd_total',
  COST_BY_PROVIDER: 'litellm_cost_usd_by_provider',
  COST_BY_TASK: 'litellm_cost_usd_by_task',
  
  // Provider metrics
  PROVIDER_AVAILABILITY: 'litellm_provider_availability',
  PROVIDER_LATENCY: 'litellm_provider_latency_seconds',
  PROVIDER_ERROR_RATE: 'litellm_provider_error_rate',
  
  // Failover metrics
  FAILOVER_COUNT: 'litellm_failover_total',
  FAILOVER_SUCCESS: 'litellm_failover_success_total',
};
```

### Alerting Rules

```yaml
# monitoring/alerts/litellm-alerts.yaml
groups:
  - name: litellm
    rules:
      - alert: LiteLLMHighErrorRate
        expr: rate(litellm_request_failures_total[5m]) > 0.1
        for: 5m
        labels:
          severity: warning
        annotations:
          summary: "LiteLLM error rate above 10%"
          
      - alert: LiteLLMProviderUnavailable
        expr: litellm_provider_availability == 0
        for: 2m
        labels:
          severity: critical
        annotations:
          summary: "Provider {{ $labels.provider }} is unavailable"
          
      - alert: LiteLLMHighCost
        expr: sum(rate(litellm_cost_usd_total[1h])) > 10
        for: 1h
        labels:
          severity: warning
        annotations:
          summary: "Hourly AI costs exceeded $10"
```

---

## Rollback Plan

If issues occur:

1. **Disable LiteLLM routing:**
   ```bash
   # Set environment variable
   export LITELLM_ENABLED=false
   ```

2. **Revert to Vercel AI SDK only:**
   ```javascript
   // In unified-provider.js, use legacy path
   if (process.env.LITELLM_ENABLED !== 'true') {
     return this.legacyGenerateText(options);
   }
   ```

3. **Revert database schema (if needed):**
   ```bash
   bunx prisma migrate resolve --rolled-back add_litellm_support
   ```

---

## Appendix A: Provider Cost Comparison

| Provider | Model | Input Cost/1K | Output Cost/1K | Speed | Best For |
|----------|-------|---------------|----------------|-------|----------|
| Groq | llama-3-70b | $0.00059 | $0.00079 | [AITK][AITK][AITK] | Memory extraction |
| Together | llama-3-70b | $0.00088 | $0.00088 | [AITK][AITK] | Bulk operations |
| OpenAI | gpt-3.5-turbo | $0.0005 | $0.0015 | [AITK][AITK] | General chat |
| OpenAI | gpt-4o | $0.005 | $0.015 | [AITK][AITK] | Quality responses |
| Anthropic | claude-3-haiku | $0.00025 | $0.00125 | [AITK][AITK] | Fast + cheap |
| Anthropic | claude-3-5-sonnet | $0.003 | $0.015 | [AITK] | Quality + speed |
| Google | gemini-1.5-pro | $0.0035 | $0.0105 | [AITK] | Long context |
| Voyage | voyage-law-2 | $0.00008 | $0.00008 | [AITK][AITK][AITK] | Embeddings |

---

## Appendix B: Migration Checklist

### Pre-Migration

- [ ] Backup database
- [ ] Test in staging environment
- [ ] Document current provider usage patterns
- [ ] Set up monitoring dashboards

### Migration Day

- [ ] Deploy database migrations
- [ ] Deploy LiteLLM router code
- [ ] Enable LiteLLM for 10% of users (canary)
- [ ] Monitor error rates and costs
- [ ] Gradually increase to 100%

### Post-Migration

- [ ] Verify cost tracking accuracy
- [ ] Check failover functionality
- [ ] Review provider distribution
- [ ] Optimize routing strategies based on real data

---

**Next Steps:**
1. Review and approve this design document
2. Create implementation tasks in project tracker
3. Begin Phase 1: LiteLLM Router development
