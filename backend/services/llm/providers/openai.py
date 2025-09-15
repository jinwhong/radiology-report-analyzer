import json
import logging
from typing import Optional

from services.llm.base import LLMProviderBase, LLMConfig, LLMResponse

try:
    from langfuse.openai import openai
    OPENAI_AVAILABLE = True
except ImportError:
    OPENAI_AVAILABLE = False


logger = logging.getLogger(__name__)


class OpenAIProvider(LLMProviderBase):
    """OpenAI LLM provider implementation"""
    
    def __init__(self, config: LLMConfig):
        super().__init__(config)
        if OPENAI_AVAILABLE:
            openai.api_key = config.api_key
            self.client = openai.AsyncOpenAI(api_key=config.api_key)
    
    def is_available(self) -> bool:
        """Check if OpenAI is available"""
        return OPENAI_AVAILABLE and bool(self.config.api_key)
    
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate a response using OpenAI"""
        
        if not self.is_available():
            raise RuntimeError("OpenAI provider is not available")
        
        try:
            messages = []
            
            if system_prompt:
                messages.append({"role": "system", "content": system_prompt})
            
            messages.append({"role": "user", "content": prompt})
            
            response = await self.client.chat.completions.create(
                model=self.config.model,
                messages=messages,
                temperature=self.config.temperature,
                max_tokens=self.config.max_tokens,
                response_format={"type": "json_object"}  # Ensure JSON response
            )
            
            content = response.choices[0].message.content
            
            # Validate JSON
            try:
                json.loads(content)
            except json.JSONDecodeError:
                logger.warning("OpenAI response is not valid JSON, wrapping in JSON")
                content = json.dumps({"response": content})
            
            return LLMResponse(
                content=content,
                provider="openai",
                model=self.config.model,
                tokens_used=response.usage.total_tokens if response.usage else None
            )
            
        except Exception as e:
            logger.error(f"OpenAI generation failed: {str(e)}")
            raise RuntimeError(f"OpenAI generation failed: {str(e)}")