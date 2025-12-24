"""Follow-Up Decision Agent - Determines optimal next action for leads."""
import json
from datetime import datetime, timedelta
from typing import Any, Dict, List

from agents.base_agent import BaseAgent
from prompts.decision_prompts import DECISION_SYSTEM_PROMPT
from config import MAX_FOLLOWUP_ATTEMPTS


class DecisionAgent(BaseAgent):
    """Agent responsible for deciding whether and how to follow up."""
    
    @property
    def system_prompt(self) -> str:
        return DECISION_SYSTEM_PROMPT
    
    def build_user_prompt(self, context: Dict[str, Any]) -> str:
        """
        Build decision prompt.
        
        Expected context keys:
            - intent_analysis: Result from IntentAgent
            - platform: Communication platform
            - days_since_response: Days since lead responded
            - message_count: Total messages exchanged
            - previous_followups: List of previous follow-up attempts
            - attempt_number: Current attempt number
        """
        intent_analysis = context.get("intent_analysis", {})
        platform = context.get("platform", "unknown")
        days_since = context.get("days_since_response", 0)
        message_count = context.get("message_count", 0)
        previous_followups = context.get("previous_followups", [])
        attempt_number = context.get("attempt_number", 1)
        current_date = context.get("current_date", datetime.now().strftime("%Y-%m-%d"))
        
        # Format previous follow-ups
        followup_history = self._format_followup_history(previous_followups)
        
        return f"""Make a follow-up decision for this lead:

## LEAD INTENT ANALYSIS
{json.dumps(intent_analysis, indent=2)}

## CONVERSATION CONTEXT
- Platform: {platform}
- Days since last response: {days_since}
- Total messages exchanged: {message_count}

## PREVIOUS FOLLOW-UP HISTORY
{followup_history}

## CURRENT STATE
- Current attempt number: {attempt_number}
- Maximum attempts allowed: {MAX_FOLLOWUP_ATTEMPTS}
- Today's date: {current_date}

Based on all this information, decide whether to follow up, when, and with what goal."""
    
    def _format_followup_history(self, followups: List[Dict]) -> str:
        """Format follow-up history for prompt."""
        if not followups:
            return "No previous follow-ups sent."
        
        lines = []
        for i, fu in enumerate(followups, 1):
            date = fu.get("date", "Unknown date")
            strategy = fu.get("strategy", "unknown")
            goal = fu.get("goal", "unknown")
            message = fu.get("message", "")[:100]  # Truncate long messages
            
            lines.append(f"Attempt {i} ({date}):")
            lines.append(f"  - Goal: {goal}")
            lines.append(f"  - Strategy: {strategy}")
            lines.append(f"  - Message: \"{message}...\"")
        
        return "\n".join(lines)
    
    def post_process(self, result: Dict[str, Any], context: Dict[str, Any]) -> Dict[str, Any]:
        """
        Post-process decision results.
        
        Args:
            result: Raw result from LLM
            context: Original context for additional validation
            
        Returns:
            Cleaned and validated result
        """
        # Ensure required fields
        defaults = {
            "lead_status": "unknown",
            "recommended_goal": "stop",
            "follow_up_recommended": False,
            "recommended_date": None,
            "urgency": "none",
            "strategy_reasoning": "",
            "angle_suggestion": "",
            "warnings": []
        }
        
        for key, default in defaults.items():
            if key not in result:
                result[key] = default
        
        # Validate lead_status
        valid_statuses = ["active", "warm_stalled", "cold_stalled", "dead", "unknown"]
        if result["lead_status"] not in valid_statuses:
            result["lead_status"] = "unknown"
        
        # Validate goal
        valid_goals = ["re_engage", "provide_value", "close", "stop"]
        if result["recommended_goal"] not in valid_goals:
            result["recommended_goal"] = "stop"
        
        # If dead, force stop
        if result["lead_status"] == "dead":
            result["recommended_goal"] = "stop"
            result["follow_up_recommended"] = False
        
        # Check max attempts
        attempt_number = context.get("attempt_number", 1)
        if attempt_number > MAX_FOLLOWUP_ATTEMPTS:
            result["follow_up_recommended"] = False
            result["recommended_goal"] = "stop"
            result["warnings"].append(f"Max follow-up attempts ({MAX_FOLLOWUP_ATTEMPTS}) reached")
        
        # Ensure warnings is a list
        if not isinstance(result.get("warnings"), list):
            result["warnings"] = []
        
        return result
    
    async def run(self, context: Dict[str, Any]) -> Dict[str, Any]:
        """Execute decision making and post-process results."""
        result = await super().run(context)
        
        if result.get("_success"):
            result = self.post_process(result, context)
        
        return result

