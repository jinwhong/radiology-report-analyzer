"""
Cost calculation utilities for LLM services.
Provides cost estimation based on token usage and provider pricing.
"""

import logging
from typing import Optional, Dict, Any
from enum import Enum

logger = logging.getLogger(__name__)


class ModelPricing:
    """Pricing information for LLM models"""
    
    def __init__(self, input_cost_per_1k: float, output_cost_per_1k: float):
        self.input_cost_per_1k = input_cost_per_1k
        self.output_cost_per_1k = output_cost_per_1k


# Current pricing as of 2024 (prices per 1K tokens in USD)
OPENAI_PRICING = {
    "gpt-5-mini": ModelPricing(0.00025, 0.002),
    "gpt-5-nano": ModelPricing(0.00005, 0.0004),
    "gpt-4-turbo-preview": ModelPricing(0.01, 0.03),
    "gpt-4-turbo": ModelPricing(0.01, 0.03),
    "gpt-4": ModelPricing(0.03, 0.06),
    "gpt-4o-mini": ModelPricing(0.00015, 0.0006),  # Much cheaper model
    "gpt-3.5-turbo": ModelPricing(0.0005, 0.0015),
    "gpt-3.5-turbo-0125": ModelPricing(0.0005, 0.0015),
}

ANTHROPIC_PRICING = {
    "claude-3-sonnet-20240229": ModelPricing(0.003, 0.015),
    "claude-3-haiku-20240307": ModelPricing(0.00025, 0.00125),
    "claude-3-opus-20240229": ModelPricing(0.015, 0.075),
    "claude-3-5-sonnet-20241022": ModelPricing(0.003, 0.015),
}


def calculate_cost(
    provider: str,
    model: str,
    input_tokens: Optional[int] = None,
    output_tokens: Optional[int] = None,
    total_tokens: Optional[int] = None
) -> Dict[str, Any]:
    """
    Calculate cost based on token usage and model pricing.
    
    Args:
        provider: Provider name ("openai" or "anthropic")
        model: Model name
        input_tokens: Number of input tokens (if available)
        output_tokens: Number of output tokens (if available)
        total_tokens: Total tokens (if input/output breakdown not available)
    
    Returns:
        Dictionary with cost breakdown and estimates
    """
    
    # Get pricing information
    pricing_table = OPENAI_PRICING if provider.lower() == "openai" else ANTHROPIC_PRICING
    
    if model not in pricing_table:
        logger.warning(f"Unknown model {model} for provider {provider}, cost estimation unavailable")
        return {
            "estimated_cost": None,
            "input_cost": None,
            "output_cost": None,
            "total_tokens": total_tokens,
            "pricing_available": False,
            "error": f"Pricing not available for model {model}"
        }
    
    pricing = pricing_table[model]
    
    # Calculate costs
    input_cost = 0.0
    output_cost = 0.0
    
    if input_tokens is not None and output_tokens is not None:
        # We have breakdown
        input_cost = (input_tokens / 1000) * pricing.input_cost_per_1k
        output_cost = (output_tokens / 1000) * pricing.output_cost_per_1k
        total_cost = input_cost + output_cost
        used_tokens = input_tokens + output_tokens
    elif total_tokens is not None:
        # Estimate using total tokens (assume 70% input, 30% output as rough estimate)
        estimated_input = int(total_tokens * 0.7)
        estimated_output = int(total_tokens * 0.3)
        input_cost = (estimated_input / 1000) * pricing.input_cost_per_1k
        output_cost = (estimated_output / 1000) * pricing.output_cost_per_1k
        total_cost = input_cost + output_cost
        used_tokens = total_tokens
    else:
        return {
            "estimated_cost": None,
            "input_cost": None,
            "output_cost": None,
            "total_tokens": 0,
            "pricing_available": True,
            "error": "No token usage provided"
        }
    
    return {
        "estimated_cost": round(total_cost, 6),
        "input_cost": round(input_cost, 6),
        "output_cost": round(output_cost, 6),
        "total_tokens": used_tokens,
        "input_tokens": input_tokens,
        "output_tokens": output_tokens,
        "pricing_available": True,
        "model": model,
        "provider": provider
    }


def format_cost_summary(cost_info: Dict[str, Any]) -> str:
    """
    Format cost information for logging.
    
    Args:
        cost_info: Cost information from calculate_cost()
    
    Returns:
        Formatted string for logging
    """
    
    if not cost_info.get("pricing_available", False):
        return f"Cost estimation unavailable: {cost_info.get('error', 'Unknown error')}"
    
    if cost_info["estimated_cost"] is None:
        return f"No cost calculated: {cost_info.get('error', 'No token usage')}"
    
    cost = cost_info["estimated_cost"]
    tokens = cost_info["total_tokens"]
    model = cost_info.get("model", "unknown")
    
    # Format cost based on magnitude
    if cost >= 0.01:
        cost_str = f"${cost:.4f}"
    elif cost >= 0.001:
        cost_str = f"${cost:.5f}"
    else:
        cost_str = f"${cost:.6f}"
    
    summary = f"{tokens:,} tokens, ~{cost_str} ({model})"
    
    # Add breakdown if available
    if cost_info.get("input_tokens") and cost_info.get("output_tokens"):
        input_tokens = cost_info["input_tokens"]
        output_tokens = cost_info["output_tokens"]
        summary += f" [in:{input_tokens:,}, out:{output_tokens:,}]"
    
    return summary


def estimate_prompt_tokens(text: str) -> int:
    """
    Rough estimation of token count for a text string.
    Uses simple heuristic: ~4 characters per token on average.
    
    Args:
        text: Input text
    
    Returns:
        Estimated token count
    """
    return max(1, len(text) // 4)


def get_model_pricing_info(provider: str, model: str) -> Optional[Dict[str, float]]:
    """
    Get pricing information for a specific model.
    
    Args:
        provider: Provider name
        model: Model name
    
    Returns:
        Pricing information or None if not available
    """
    pricing_table = OPENAI_PRICING if provider.lower() == "openai" else ANTHROPIC_PRICING
    
    if model not in pricing_table:
        return None
    
    pricing = pricing_table[model]
    return {
        "input_cost_per_1k": pricing.input_cost_per_1k,
        "output_cost_per_1k": pricing.output_cost_per_1k
    }