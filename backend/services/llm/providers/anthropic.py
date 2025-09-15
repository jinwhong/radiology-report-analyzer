import json
import logging
from typing import Optional

from services.llm.base import LLMProviderBase, LLMConfig, LLMResponse

try:
    import anthropic
    ANTHROPIC_AVAILABLE = True
except ImportError:
    ANTHROPIC_AVAILABLE = False

try:
    from langfuse.decorators import observe, langfuse_context
    LANGFUSE_AVAILABLE = True
except ImportError:
    LANGFUSE_AVAILABLE = False


logger = logging.getLogger(__name__)


class AnthropicProvider(LLMProviderBase):
    """Anthropic LLM provider implementation"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        if ANTHROPIC_AVAILABLE:
            self.client = anthropic.AsyncAnthropic(api_key=config.api_key)
    
    def is_available(self) -> bool:
        """Check if Anthropic is available"""
        return ANTHROPIC_AVAILABLE and bool(self.config.api_key)
    
    async def _generate_impl(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate a response using Anthropic Claude"""
        
        if not self.is_available():
            raise RuntimeError("Anthropic provider is not available")
        
        try:
            # For Anthropic, system prompt is passed separately
            response = await self.client.messages.create(
                model=self.config.model,
                max_tokens=self.config.max_tokens,
                temperature=self.config.temperature,
                system=system_prompt or "",
                messages=[
                    {"role": "user", "content": prompt}
                ]
            )
            
            content = response.content[0].text
            
            # Update Langfuse observation if available
            if LANGFUSE_AVAILABLE:
                try:
                    langfuse_context.update_current_observation(
                        model=self.config.model,
                        input=[{"role": "user", "content": prompt}],
                        output=content,
                        usage={
                            "input": response.usage.input_tokens,
                            "output": response.usage.output_tokens,
                            "total": response.usage.input_tokens + response.usage.output_tokens
                        } if response.usage else None,
                        metadata={
                            "provider": "anthropic",
                            "temperature": self.config.temperature,
                            "max_tokens": self.config.max_tokens
                        }
                    )
                except Exception as e:
                    logger.debug(f"Failed to update Langfuse observation: {str(e)}")
            
            # Validate JSON
            try:
                json.loads(content)
            except json.JSONDecodeError:
                logger.warning("Anthropic response is not valid JSON, wrapping in JSON")
                content = json.dumps({"response": content})
            
            return LLMResponse(
                content=content,
                provider="anthropic",
                model=self.config.model,
                tokens_used=response.usage.input_tokens + response.usage.output_tokens if response.usage else None
            )
            
        except Exception as e:
            logger.error(f"Anthropic generation failed: {str(e)}")
            raise RuntimeError(f"Anthropic generation failed: {str(e)}")
    
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate method with optional Langfuse tracing"""
        if LANGFUSE_AVAILABLE:
            # Apply the decorator manually to preserve async functionality
            return await observe(as_type="generation")(self._generate_impl)(prompt, system_prompt)
        else:
            return await self._generate_impl(prompt, system_prompt)