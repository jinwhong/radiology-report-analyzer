from abc import ABC, abstractmethod
from typing import Dict, List, Any, Optional
from dataclasses import dataclass
from enum import Enum


class LLMProvider(Enum):
    OPENAI = "openai"
    ANTHROPIC = "anthropic"


@dataclass
class LLMConfig:
    provider: LLMProvider
    api_key: str
    model: str
    temperature: float = 0.3
    top_p: float = 1.0
    max_tokens: int = 1000
    timeout: int = 30


@dataclass
class LLMResponse:
    content: str
    provider: str
    model: str
    confidence: Optional[float] = None
    tokens_used: Optional[int] = None


class LLMProviderBase(ABC):
    """Abstract base class for LLM providers"""
    
    def __init__(self, config: LLMConfig):
        self.config = config
    
    @abstractmethod
    async def generate(self, prompt: str, system_prompt: Optional[str] = None) -> LLMResponse:
        """Generate a response from the LLM"""
        pass
    
    @abstractmethod
    def is_available(self) -> bool:
        """Check if the provider is available"""
        pass
