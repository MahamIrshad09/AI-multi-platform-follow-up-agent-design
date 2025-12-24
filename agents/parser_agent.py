"""Conversation Parser Agent - Extracts structured data from raw chat input."""
import json
from datetime import datetime
from typing import Any, Dict

from agents.base_agent import BaseAgent
from prompts.parser_prompts import PARSER_SYSTEM_PROMPT


class ParserAgent(BaseAgent):
    """Agent responsible for parsing raw conversation data into structured format."""
    
    @property
    def system_prompt(self) -> str:
        return PARSER_SYSTEM_PROMPT
    
    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        """
        Build parser prompt from raw chat data.
        
        Expected context keys:
            - raw_chat: The pasted conversation text
            - platform_hint: Optional platform hint (linkedin, whatsapp, etc.)
            - current_date: Optional current date for day calculations
        """
        raw_chat = context.get("raw_chat", "")
        platform_hint = context.get("platform_hint", "auto-detect")
        current_date = context.get("current_date", datetime.now().strftime("%Y-%m-%d"))
        
        return f"""Parse the following conversation:

---RAW CHAT DATA---
{raw_chat}
---END OF CHAT DATA---

Platform hint (if known): {platform_hint}
Current date for day calculations: {current_date}

Extract all messages, identify the platform, and calculate days since the lead last responded.
Remember: "me" is the sales rep, "lead" is the prospect."""
    
    def post_process(self, result: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post-process the parsed result to ensure data quality.
        
        Args:
            result: Raw parsed result from LLM
            
        Returns:
            Cleaned and validated result
        """
        # Ensure messages is a list
        if "messages" not in result:
            result["messages"] = []
        
        # Ensure required fields have defaults
        defaults = {
            "platform_detected": "unknown",
            "lead_name": "Unknown Lead",
            "days_since_lead_response": 0,
            "parsing_confidence": 0.5,
            "last_lead_response_date": None
        }
        
        for key, default in defaults.items():
            if key not in result:
                result[key] = default
        
        # Clean message content
        for msg in result.get("messages", []):
            if "content" in msg:
                msg["content"] = msg["content"].strip()
        
        return result
    
    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute parser and post-process results."""
        result = await super().run(context)
        
        if result.get("_success"):
            result = self.post_process(result)
        
        return result

