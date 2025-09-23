import logging
import time
from typing import Optional, Dict, Any

from app.config import settings
from services.llm.base import LLMConfig, LLMProvider, LLMProviderBase, LLMResponse
from services.llm.providers import OpenAIProvider, AnthropicProvider
from services.llm.cost_calculator import calculate_cost, format_cost_summary, estimate_prompt_tokens
from services.llm.rate_limiter import LLMRateLimiter
from core.exceptions import ConfigurationError, LLMServiceError

# Langfuse imports for span management at LLM call level
try:
    from langfuse import get_client
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False

logger = logging.getLogger(__name__)


class LLMService:
    """Service for managing LLM providers"""
    
    def __init__(self):
        self.providers: Dict[str, LLMProviderBase] = {}
        self._initialize_providers()

        self.rate_limiter = LLMRateLimiter(
            requests_per_minute=settings.llm_requests_per_minute,
            requests_per_day=settings.llm_requests_per_day,
            tokens_per_minute=settings.llm_tokens_per_minute,
        )

        # Initialize Langfuse client
        self.langfuse = None
        if LANGFUSE_AVAILABLE:
            try:
                self.langfuse = get_client()
            except Exception as e:
                logger.warning(f"Failed to initialize Langfuse client in LLM service: {e}")
    
    def _initialize_providers(self):
        """Initialize available LLM providers"""
        
        # Initialize OpenAI provider if configured
        if settings.openai_api_key:
            try:
                config = LLMConfig(
                    provider=LLMProvider.OPENAI,
                    api_key=settings.openai_api_key,
                    model=settings.openai_model,
                    temperature=settings.llm_temperature,
                    max_tokens=settings.llm_max_tokens,
                    timeout=settings.llm_timeout
                )
                self.providers["openai"] = OpenAIProvider(config)
                logger.info("OpenAI provider initialized")
            except Exception as e:
                logger.error(f"Failed to initialize OpenAI provider: {e}")
        
        # Initialize Anthropic provider if configured
        if settings.anthropic_api_key:
            try:
                config = LLMConfig(
                    provider=LLMProvider.ANTHROPIC,
                    api_key=settings.anthropic_api_key,
                    model=settings.anthropic_model,
                    temperature=settings.llm_temperature,
                    max_tokens=settings.llm_max_tokens,
                    timeout=settings.llm_timeout
                )
                self.providers["anthropic"] = AnthropicProvider(config)
                logger.info("Anthropic provider initialized")
            except Exception as e:
                logger.error(f"Failed to initialize Anthropic provider: {e}")
    
    def is_configured(self) -> bool:
        """Check if any LLM provider is configured"""
        return len(self.providers) > 0
    
    def get_available_providers(self) -> list[str]:
        """Get list of available provider names"""
        return [name for name, provider in self.providers.items() if provider.is_available()]
    
    def get_provider_status(self) -> Dict[str, bool]:
        """Get status of all providers"""
        return {name: provider.is_available() for name, provider in self.providers.items()}
    
    def get_provider(self, provider_name: Optional[str] = None) -> LLMProviderBase:
        """Get a specific provider or the default one"""
        
        if not self.is_configured():
            raise ConfigurationError("No LLM providers are configured")
        
        # If specific provider requested
        if provider_name:
            if provider_name not in self.providers:
                raise ConfigurationError(f"Provider '{provider_name}' not found")
            
            provider = self.providers[provider_name]
            if not provider.is_available():
                raise LLMServiceError(f"Provider '{provider_name}' is not available")
            
            return provider
        
        # Use default provider
        default_provider = settings.default_llm_provider
        if default_provider in self.providers and self.providers[default_provider].is_available():
            return self.providers[default_provider]
        
        # Fallback to any available provider
        for provider in self.providers.values():
            if provider.is_available():
                return provider
        
        raise LLMServiceError("No LLM providers are available")
    
    async def generate(
        self, 
        prompt: str, 
        system_prompt: Optional[str] = None,
        provider_name: Optional[str] = None
    ) -> LLMResponse:
        """Generate a response using the specified or default provider"""
        
        start_time = time.time()
        provider = self.get_provider(provider_name)
        
        # Log generation request details
        prompt_tokens = estimate_prompt_tokens(prompt)
        system_tokens = estimate_prompt_tokens(system_prompt) if system_prompt else 0
        total_estimated_tokens = prompt_tokens + system_tokens
        
        logger.info(
            f"LLM generation request: {provider.config.provider.value}/{provider.config.model}, "
            f"~{total_estimated_tokens:,} estimated input tokens "
            f"(prompt: {prompt_tokens:,}, system: {system_tokens:,})"
        )

        token_budget = total_estimated_tokens + (provider.config.max_tokens or 0)
        await self.rate_limiter.acquire(token_budget)

        try:
            # Add Langfuse span management around the actual LLM call
            if self.langfuse:
                with self.langfuse.start_as_current_span(name="llm-call") as llm_span:
                    llm_span.update_trace(
                        tags=["llm-call", f"provider-{provider.config.provider.value}", f"model-{provider.config.model}"],
                        input={
                            "prompt": prompt[:500] + "..." if len(prompt) > 500 else prompt,  # Truncate long prompts
                            "system_prompt": system_prompt[:200] + "..." if system_prompt and len(system_prompt) > 200 else system_prompt,
                            "estimated_tokens": total_estimated_tokens
                        }
                    )
                    response = await provider.generate(prompt, system_prompt)
            else:
                response = await provider.generate(prompt, system_prompt)
                
            duration = time.time() - start_time
            
            # Update Langfuse span with response details
            if self.langfuse:
                try:
                    cost_info = calculate_cost(
                        provider=response.provider,
                        model=response.model,
                        total_tokens=response.tokens_used
                    ) if response.tokens_used else None
                    
                    self.langfuse.update_current_span(
                        output={
                            "content": response.content[:1000] + "..." if len(response.content) > 1000 else response.content,
                            "tokens_used": response.tokens_used,
                            "provider": response.provider,
                            "model": response.model,
                            "duration_seconds": duration,
                            "cost_usd": cost_info.get("total_cost") if cost_info else None
                        }
                    )
                except Exception as e:
                    logger.debug(f"Failed to update Langfuse span with response details: {e}")
            
            # Log response details with cost information
            if response.tokens_used:
                cost_info = calculate_cost(
                    provider=response.provider,
                    model=response.model,
                    total_tokens=response.tokens_used
                )
                cost_summary = format_cost_summary(cost_info)
                logger.info(f"LLM generation completed in {duration:.2f}s: {cost_summary}")
            else:
                logger.info(
                    f"LLM generation completed in {duration:.2f}s using "
                    f"{response.provider}/{response.model} (no token count available)"
                )
            
            # Log response content length for debugging
            logger.debug(f"Response content length: {len(response.content)} characters")
            
            return response
            
        except Exception as e:
            duration = time.time() - start_time
            logger.error(f"LLM generation failed after {duration:.2f}s: {e}")
            raise LLMServiceError(f"LLM generation failed: {str(e)}")


# Global service instance
llm_service = LLMService()