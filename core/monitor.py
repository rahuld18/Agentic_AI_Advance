import logging
from typing import Dict, Optional
from pydantic import BaseModel, Field

logger = logging.getLogger("Sentinel.Monitor")

# Pricing per 1M tokens (Approximate values for Gemini 1.5)
# Note: Free tier is $0, but tracking is essential for production parity.
MODEL_PRICING = {
    "gemini-1.5-flash": {
        "input": 0.075,  # $0.075 per 1M tokens
        "output": 0.30,  # $0.30 per 1M tokens
    },
    "gemini-1.5-pro": {
        "input": 3.50,
        "output": 10.50,
    }
}

class TokenUsage(BaseModel):
    prompt_tokens: int = 0
    completion_tokens: int = 0
    total_tokens: int = 0
    estimated_cost: float = 0.0

class CostMonitor:
    """
    Topic 8: Cost Optimization.
    Tracks token usage and calculates costs dynamically across different models.
    """
    def __init__(self):
        self.cumulative_usage: Dict[str, TokenUsage] = {}

    def update_usage(self, model_name: str, prompt_tokens: int, completion_tokens: int):
        """Records token usage for a specific model call."""
        if model_name not in self.cumulative_usage:
            self.cumulative_usage[model_name] = TokenUsage()

        usage = self.cumulative_usage[model_name]
        usage.prompt_tokens += prompt_tokens
        usage.completion_tokens += completion_tokens
        usage.total_tokens += (prompt_tokens + completion_tokens)
        
        # Calculate cost
        pricing = MODEL_PRICING.get(model_name, MODEL_PRICING["gemini-1.5-flash"])
        cost = (prompt_tokens / 1_000_000 * pricing["input"]) + \
               (completion_tokens / 1_000_000 * pricing["output"])
        
        usage.estimated_cost += cost
        
        logger.info(f"Usage Updated for {model_name}: +{prompt_tokens + completion_tokens} tokens. Total Cost: ${usage.estimated_cost:.6f}")

    def get_total_cost(self) -> float:
        """Returns the total cost across all models used."""
        return sum(usage.estimated_cost for usage in self.cumulative_usage.values())

    def get_report(self) -> Dict:
        """Generates a detailed cost report."""
        return {
            model: usage.model_dump() 
            for model, usage in self.cumulative_usage.items()
        }

    def reset_usage(self):
        """Clears usage data (usually at start of a new benchamrk)."""
        self.cumulative_usage = {}

# Global monitor instance
monitor = CostMonitor()

def track_tokens(model_name: str):
    """
    A utility to help with routing: Topic 8: Cost-Aware Agent.
    Chooses cheaper models dynamically based on input token size or complexity.
    """
    # Placeholder for routing logic
    # e.g., if token_count > 100k, use Pro, else context-compressed Flash.
    pass
