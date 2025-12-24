"""Intent Analyzer Agent - Analyzes lead behavior and buying signals."""
import json
from typing import Any, Dict, List

from agents.base_agent import BaseAgent
from prompts.intent_prompts import INTENT_SYSTEM_PROMPT


class IntentAgent(BaseAgent):
    """Agent responsible for analyzing lead intent from conversation."""
    
    @property
    def system_prompt(self) -> str:
        return INTENT_SYSTEM_PROMPT
    
    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        """
        Build intent analysis prompt.
        
        Expected context keys:
            - parsed_messages: List of message dicts with sender/content
            - days_since_response: Days since lead last responded
            - platform: The communication platform
        """
        messages = context.get("parsed_messages", [])
        days_since = context.get("days_since_response", "unknown")
        platform = context.get("platform", "unknown")
        
        # Format messages for analysis
        formatted_messages = self._format_messages(messages)
        
        return f"""Analyze this sales conversation for lead intent:

---CONVERSATION---
{formatted_messages}
---END OF CONVERSATION---

Platform: {platform}
Days since lead last responded: {days_since}

Determine the lead's intent level, identify buying signals and objections, and detect any ghosting patterns."""
    
    def _format_messages(self, messages: List[Dict]) -> str:
        """Format messages for prompt."""
        if not messages:
            return "(No messages provided)"
        
        lines = []
        for msg in messages:
            sender = msg.get("sender", "unknown").upper()
            content = msg.get("content", "")
            timestamp = msg.get("timestamp", "")
            
            if timestamp:
                lines.append(f"[{timestamp}] [{sender}]: {content}")
            else:
                lines.append(f"[{sender}]: {content}")
        
        return "\n".join(lines)
    
    def post_process(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post-process intent analysis results.
        
        Args:
            result: Raw result from LLM
            
        Returns:
            Cleaned and validated result
        """
        # Ensure arrays exist
        for key in ["buying_signals", "objections", "key_interests"]:
            if key not in result or not isinstance(result[key], list):
                result[key] = []
        
        # Ensure required fields
        defaults = {
            "intent": "unknown",
            "intent_confidence": 0.5,
            "ghosting_detected": False,
            "ghosting_trigger": None,
            "emotional_tone": "neutral",
            "reasoning": ""
        }
        
        for key, default in defaults.items():
            if key not in result:
                result[key] = default
        
        # Validate intent value
        valid_intents = ["interested", "unsure", "cold", "rejected", "unknown"]
        if result["intent"] not in valid_intents:
            result["intent"] = "unknown"
        
        # Ensure confidence is a float between 0 and 1
        try:
            result["intent_confidence"] = max(0.0, min(1.0, float(result["intent_confidence"])))
        except (ValueError, TypeError):
            result["intent_confidence"] = 0.5
        
        return result
    
    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute intent analysis and post-process results."""
        result = await super().run(context)
        
        if result.get("_success"):
            result = self.post_process(result)
        
        return result

